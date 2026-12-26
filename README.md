# TAPR USB Power Switch

The USB Power Switch (USBPS) is a circuit board that allows an external
control signal to interrupt power to the load on a USB 3 connection.  Its
purpose is to allow resetting the USB device without pulling the cable or
power cycling the host computer.  A common application is to reset an
RX888 SDR without phyically removing the USB cable or cycling the host
computer power.

Usage instructions and a description of the circuit are in the USB Power
Switch User Manual found in this repository..

## Control software

Two small Linux programs for the TAPR USB Power Switch, a USB power switch
controlled through a Silicon Labs CP2104 USB-to-serial chip on its USB-C
control port.

| Program | Purpose |
|---|---|
| `usbps_setname.py` | One-time setup: permanently stores the name "TAPR USB Power Switch" in the switch's CP2104 so software can recognize it. |
| `usbps_ctl.py` | Day-to-day control: briefly interrupts the switched power (a power cycle) by pulsing the control lines. |

The scripts are in the `src/` directory; run the commands below from there.
Both programs are Python 3 and Linux only.

## How the switch is triggered

The switch is controlled by the serial port's **RTS** and **DTR** lines. The
board's logic output goes active only when the two lines **differ**, and a
filter on the board ignores mismatches shorter than roughly 190 ms. This is
what keeps ordinary serial-port activity from cutting power:

* opening or closing the port raises or drops both lines together, so they
  never mismatch
* plugging and unplugging the control cable does not trigger a cycle
* only a deliberate mismatch that lasts long enough does

`usbps_ctl.py` asserts both lines, then drops one of them for the time you
request, then restores it. Pulses shorter than 0.5 s are refused by default
because they are too close to the filter threshold.

## Requirements

On Debian, Ubuntu and Linux Mint:

```bash
sudo apt install python3-serial python3-usb
```

* `usbps_ctl.py` needs **pyserial** (`python3-serial`).
* `usbps_setname.py` needs **pyusb** (`python3-usb`) and the libusb library,
  which is normally already installed (`libusb-1.0-0`).

If you prefer pip, use a virtual environment; current Debian-based releases
do not allow system-wide `pip install`.

## Setting the name: `usbps_setname.py`

Run this once for each switch, with the switch's USB-C control cable plugged
into the computer.

> **The change is permanent.** The name is stored in the chip's
> one-time-programmable memory and can never be changed again. Only the
> name is written; the serial number and everything else in the chip are
> left alone.

Try the rehearsal first. It does everything except the final write:

```bash
sudo python3 usbps_setname.py --dry-run
```

Then do it for real:

```bash
sudo python3 usbps_setname.py
```

The program finds every attached USB device with ID `10c4:ea60`, shows each
one's current name and serial number, and tells you whether it can be named.
It then displays a warning and asks you to type `yes` before it writes
anything. If more than one device could be named, it asks which one is your
switch. If you are not sure, press Ctrl-C, unplug the switch's control cable,
and run it again: the switch's entry should disappear from the list.

It refuses to change devices that are not a CP2104, whose memory is locked,
that already have a custom name, or that report the same serial number as
another attached device.

### After the write

The CP2104 keeps reporting its old name until it is power cycled, so
immediately after the write you will normally see the old name still shown.
This is expected:

1. Unplug the switch's USB-C control cable and plug it back in.
2. Run `usbps_setname.py` again. It should list the switch as "already
   named", which confirms the change.

The new name also appears in the port's persistent device path:

```bash
ls /dev/serial/by-id/
```

```
usb-Silicon_Labs_TAPR_USB_Power_Switch_<serial>-if00-port0
```

Because the serial number is unique to each chip, this path identifies one
particular switch even when several are attached, and it does not change if
the port is renumbered (`/dev/ttyUSB0`, `/dev/ttyUSB1`, ...).

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Name set (or already set, or a dry run completed) |
| 1 | Refused or could not run; nothing was changed |
| 3 | The write itself failed; replug the cable and run again to see the current state |
| 4 | Cancelled at a prompt, or no interactive terminal; nothing was changed |

## Power-cycling the switch: `usbps_ctl.py`

```bash
./usbps_ctl.py PORT [DURATION] [--line dtr|rts] [--force]
```

| Argument | Meaning |
|---|---|
| `PORT` | The switch's serial device, for example `/dev/ttyUSB0` or a `/dev/serial/by-id/...` path |
| `DURATION` | Pulse length in seconds (default 2.0, minimum 0.5) |
| `--line` | Which line to drop, `dtr` (default) or `rts` |
| `--force` | Allow durations under 0.5 s (testing only) |

Example, cycling the power for 3 seconds using the switch's stable name:

```bash
./usbps_ctl.py /dev/serial/by-id/usb-Silicon_Labs_TAPR_USB_Power_Switch_<serial>-if00-port0 3
```

The program refuses to open the port if another program is already using it.
It always restores the line before exiting, even if interrupted with Ctrl-C.

### Permissions

Serial ports on Debian-based systems belong to the `dialout` group. To run
`usbps_ctl.py` without `sudo`, add yourself to that group, then log out and
back in:

```bash
sudo usermod -aG dialout "$USER"
```

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Pulse completed |
| 1 | Could not open the port |
| 2 | Bad arguments |
| 3 | The pulse was delivered, but the port misbehaved afterward, for example because the switched power also feeds the device and cutting it made the port disappear; check `dmesg` |

### Using it from your own code

The core of the control program is only a few lines of pyserial:

```python
import time
import serial

port = serial.Serial("/dev/ttyUSB0")
port.rts = True
port.dtr = True        # lines match: switch idle
time.sleep(0.25)
port.dtr = False       # lines differ: power is cut
time.sleep(2.0)
port.dtr = True        # lines match again: power restored
port.close()
```

## License and AI assistance

Released under the MIT License; see [LICENSE.txt](LICENSE.txt).

Much of this code was drafted with Claude (Anthropic) under the author's
direction, then reviewed, tested on hardware and edited by the author.
Copyright is claimed to the extent it exists, and the MIT License applies to
whatever rights exist.
