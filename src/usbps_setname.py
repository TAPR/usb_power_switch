#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 John Ackermann N8UR
#
# Developed with the assistance of Claude (Anthropic); reviewed, tested,
# and edited by the author.

"""
usbps_setname.py
Give a TAPR USB Power Switch its permanent name.

The switch's USB-C control port contains a Silicon Labs CP2104 USB-to-serial
chip.  This program stores the name "TAPR USB Power Switch" in that chip, so
that programs (and you) can recognise the switch among other serial ports.
The new name also appears in the port's /dev/serial/by-id/ path.

THE CHANGE IS PERMANENT.  The name is stored in one-time-programmable memory
and can never be changed again.  It only needs to be done once per switch.
The serial number and everything else in the chip are left alone.

The program lists the matching USB devices it finds, shows their names and
serial numbers, asks which one is the switch (if more than one could be
named), and asks for your confirmation before changing anything.

Usage (run as root, with the switch's USB-C control cable plugged in):

    sudo python3 usbps_setname.py --dry-run     (rehearsal: changes nothing)
    sudo python3 usbps_setname.py

--dry-run does everything except the final write: it finds and checks the
devices, shows the list, and asks the same questions, then stops and reports
what it would have done.  Try it first.

Requires pyusb:  sudo apt install python3-usb

Exit codes:
  0  name is set and verified (or every device was already named, or a
     dry run completed)
  1  refused or could not run (nothing was changed)
  3  the write itself failed
  4  cancelled at a prompt (nothing was changed)
"""

import argparse
import errno
import sys

try:
    import usb.core
    import usb.util
except ImportError:
    sys.exit("This program needs the pyusb library.\n"
             "On Debian, Ubuntu and Mint:  sudo apt install python3-usb\n"
             "Or with pip:                 pip install pyusb")

VID, PID = 0x10C4, 0xEA60
NEW_NAME = "TAPR USB Power Switch"
FACTORY_NAME = "CP2104 USB to UART Bridge Controller"

REQ_IN = 0xC0
REQ_OUT = 0x40
CP210X_CONFIG = 0xFF
WVAL_SET_PRODUCT = 0x3703
WVAL_LOCK = 0x370A
WVAL_PART_NUMBER = 0x370B
PART_CP2104 = 0x04
UNLOCKED = 0xFF
WRITE_TIMEOUT_MS = 10000

READY, DONE, NO = "ready", "done", "no"

WARNING = """\
WARNING: THIS CHANGE IS PERMANENT

  This stores the name "{new}" in the USB-serial
  chip of the device you chose.  It can NEVER be undone or 
  changed again.

  * Be sure the device you chose really is your USB Power Switch.  
    If you are not sure, press Ctrl-C now, unplug the switch's USB-C 
    control cable and run this program again: its entry should be gone 
    from the list.  
  * Do not unplug the control cable or turn off the computer while this 
    program is running.
  * Only the name is changed.  The serial number is not touched.
"""


class NoPermission(Exception):
    pass


def usb_string(dev, index):
    """Read a string descriptor from the device itself (None if absent)."""
    try:
        return usb.util.get_string(dev, index)
    except usb.core.USBError as e:
        if e.errno == errno.EACCES:
            raise NoPermission() from e
        return None
    except ValueError:
        return None


def read_byte(dev, wvalue):
    return dev.ctrl_transfer(REQ_IN, CP210X_CONFIG, wvalue, 0, 1)[0]


def find_devices():
    return list(usb.core.find(find_all=True, idVendor=VID, idProduct=PID))


def build_descriptor(text):
    """USB string descriptor: [length, 0x03] + UTF-16LE."""
    body = text.encode("utf-16-le")
    return bytes([len(body) + 2, 0x03]) + body


def check_access(dev):
    """Raise NoPermission if we are not allowed to open this device.

    pyusb hides a permission failure when reading strings (it reports the
    string as missing), so test with a harmless read-only request first.
    """
    try:
        read_byte(dev, WVAL_PART_NUMBER)
    except usb.core.USBError as e:
        if e.errno == errno.EACCES:
            raise NoPermission() from e


class Candidate:
    def __init__(self, dev):
        self.dev = dev
        check_access(dev)
        self.serial = usb_string(dev, dev.iSerialNumber)
        self.name = usb_string(dev, dev.iProduct)
        self.kind, self.note = self._classify()

    def _classify(self):
        if self.name == NEW_NAME:
            return DONE, "already named - nothing to do"
        try:
            part = read_byte(self.dev, WVAL_PART_NUMBER)
            lock = read_byte(self.dev, WVAL_LOCK)
        except usb.core.USBError:
            return NO, "cannot be changed (could not be queried)"
        if part != PART_CP2104:
            return NO, "cannot be changed (not a CP2104 chip)"
        if lock != UNLOCKED:
            return NO, "cannot be changed (chip memory is locked)"
        if self.name != FACTORY_NAME:
            return NO, "cannot be changed (already has a custom name)"
        if not self.serial:
            return NO, "cannot be changed (no serial number)"
        return READY, f'can be named "{NEW_NAME}"'


def parse_args(argv):
    p = argparse.ArgumentParser(
        description=f'Permanently store the name "{NEW_NAME}" in the USB '
                    'control port of a TAPR USB Power Switch.  Run it with '
                    'the switch\'s USB-C control cable plugged in; it shows '
                    'what it finds and asks before changing anything.')
    p.add_argument("--dry-run", action="store_true",
                   help="rehearse the whole procedure, including the "
                        "questions, but do not write anything to the device")
    return p.parse_args(argv)


def ask(prompt):
    """input() that treats end-of-input as an empty answer."""
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def show_list(cands):
    print(f"USB devices found (Silicon Labs, ID {VID:04x}:{PID:04x}):\n")
    for i, c in enumerate(cands, 1):
        print(f"  [{i}] Name:   {c.name!r}")
        print(f"      Serial: {c.serial}   (bus {c.dev.bus:03d}, "
              f"address {c.dev.address:03d})")
        print(f"      Status: {c.note}\n")


def choose(ready, cands):
    """Return the candidate to program, or None if the user cancels."""
    if len(ready) == 1:
        c = ready[0]
        print(f"The device to be named is [{cands.index(c) + 1}], "
              f"serial {c.serial}.\n")
        return c
    numbers = {str(cands.index(c) + 1): c for c in ready}
    print("More than one device could be named.  Only ONE of them is your "
          "USB Power Switch.")
    answer = ask("Enter the number of the switch (or just press Enter to "
                 "cancel): ")
    if answer not in numbers:
        print("No valid device chosen.  Nothing was changed.")
        return None
    c = numbers[answer]
    print(f"\nYou chose [{answer}], serial {c.serial}.\n")
    return c


def run(args):
    if args.dry_run:
        print("*** DRY RUN: nothing will be written to any device. ***\n")
    cands = [Candidate(d) for d in find_devices()]
    if not cands:
        print("No USB Power Switch control port found.\n"
              "Check that the switch's USB-C control cable is plugged into "
              "this computer.", file=sys.stderr)
        return 1

    show_list(cands)
    ready = [c for c in cands if c.kind == READY]
    if not ready:
        if any(c.kind == DONE for c in cands):
            print("Nothing to do.")
            return 0
        print("None of these devices can be named by this program.  "
              "Nothing was changed.", file=sys.stderr)
        return 1

    if not sys.stdin.isatty():
        print("Refusing: this program needs an interactive terminal.",
              file=sys.stderr)
        return 4

    chosen = choose(ready, cands)
    if chosen is None:
        return 4
    if sum(1 for c in cands if c.serial == chosen.serial) > 1:
        print("Refusing: two attached devices report the same serial "
              "number, so they cannot be told apart safely.  Unplug the "
              "other one and try again.", file=sys.stderr)
        return 1

    dev, serial, before = chosen.dev, chosen.serial, chosen.name
    print(WARNING.format(new=NEW_NAME))
    if args.dry_run:
        prompt = ("DRY RUN: type the word yes to continue the rehearsal "
                  "(anything else cancels): ")
    else:
        prompt = ("Type the word yes to make the change permanent "
                  "(anything else cancels): ")
    answer = ask(prompt)
    if answer.lower() != "yes":
        print("Cancelled.  Nothing was changed.")
        return 4

    descriptor = build_descriptor(NEW_NAME)
    if args.dry_run:
        print(f"\nDRY RUN: stopping here.  Nothing was written.\n"
              f"A real run would now send {len(descriptor)} bytes (the name "
              f"'{NEW_NAME}')\nto the device with serial {serial}, then "
              f"read the name back to verify it.")
        return 0
    print("\nWriting...")
    try:
        n = dev.ctrl_transfer(REQ_OUT, CP210X_CONFIG, WVAL_SET_PRODUCT, 0,
                              descriptor, WRITE_TIMEOUT_MS)
    except usb.core.USBError as e:
        print(f"WRITE FAILED: {e}\nThe chip may or may not have been "
              f"changed.  Unplug and replug the control cable, then run "
              f"this program again to see the current state.",
              file=sys.stderr)
        return 3
    if n != len(descriptor):
        print(f"WRITE FAILED: only {n} of {len(descriptor)} bytes were "
              f"accepted.  Unplug and replug the control cable, then run "
              f"this program again.", file=sys.stderr)
        return 3
    print("Write accepted.  Verifying...")

    # The CP2104 normally keeps reporting its old name until it is power
    # cycled (a USB reset does not help), so a quick re-read is all we try.
    after = usb_string_safe(dev)

    print(f"  Name before : {before!r}")
    print(f"  Name after  : {after!r}")
    if after == NEW_NAME:
        print(f"\nDone.  The switch is now named '{NEW_NAME}'.")
        return 0
    print("\nThe new name has been stored.  The chip keeps showing its old "
          "name until it\nrestarts, which is normal.  To finish:\n\n"
          "  1. Unplug the switch's USB-C control cable and plug it in "
          "again.\n"
          "  2. Run this program once more.  It should report that the "
          "switch is\n     already named, which confirms the change.")
    return 0


def usb_string_safe(dev):
    """Read the live name; None if the device has gone away or errors."""
    try:
        return usb_string(dev, dev.iProduct)
    except (usb.core.USBError, NoPermission):
        return None


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        return run(args)
    except NoPermission:
        print("Permission denied while talking to the USB device.\n"
              "Run this program with sudo, for example:\n"
              "    sudo python3 usbps_setname.py", file=sys.stderr)
        return 1
    except usb.core.NoBackendError:
        print("The libusb library was not found.\n"
              "On Debian, Ubuntu and Mint:  sudo apt install libusb-1.0-0",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
