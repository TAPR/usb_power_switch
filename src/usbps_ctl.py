#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 John Ackermann N8UR
#
# Developed with the assistance of Claude (Anthropic); reviewed, tested,
# and edited by the author.

"""
usbps_ctl.py
For the TAPR USB Power Switch -- pulse KILL_H via a CP2104 by 
briefly mismatching RTS and DTR.

The board's XOR gate output goes high only when RTS and DTR differ, and the
RC filter ahead of U5 ignores mismatches shorter than roughly 190 ms. This
script asserts both lines (match, KILL_H idle), drops one of them for the
requested time (mismatch, KILL_H active), then restores it.

Exit codes:
  0  pulse completed
  1  could not open the port
  2  bad arguments
  3  pulse was delivered but the port misbehaved afterward (e.g. the device
     dropped off the bus because KILL_H cut its power); check dmesg
"""

import argparse
import signal
import sys
import time

import serial

MIN_PULSE = 0.5   # seconds; well above the ~190 ms filter threshold
SETTLE = 0.25     # seconds both lines are held matched before the pulse


def parse_args():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("port", help="serial device, e.g. /dev/ttyUSB0")
    p.add_argument("duration", nargs="?", type=float, default=2.0,
                   help="pulse length in seconds (default: 2.0)")
    p.add_argument("--line", choices=("dtr", "rts"), default="dtr",
                   help="which line to drop (default: dtr)")
    p.add_argument("--force", action="store_true",
                   help=f"allow durations below {MIN_PULSE} s (testing only)")
    args = p.parse_args()
    if args.duration < MIN_PULSE and not args.force:
        p.error(f"duration under {MIN_PULSE} s is too close to the filter "
                f"threshold; use --force to override")
    return args


def main():
    args = parse_args()

    # Make SIGTERM unwind through the finally block like Ctrl-C does.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))

    try:
        # exclusive=True refuses to open if another program has the port
        port = serial.Serial(args.port, exclusive=True)
    except (serial.SerialException, OSError) as e:
        print(f"Cannot open {args.port}: {e}", file=sys.stderr)
        return 1

    pulsed = False
    trouble = False
    try:
        port.rts = True
        port.dtr = True            # both asserted: lines match, KILL_H idle
        time.sleep(SETTLE)
        setattr(port, args.line, False)   # mismatch: KILL_H active
        pulsed = True
        print(f"KILL_H pulse started ({args.line.upper()} low "
              f"for {args.duration:g} s)")
        time.sleep(args.duration)
    finally:
        # Always put the line back, even on Ctrl-C or SIGTERM.
        try:
            if port.is_open:
                setattr(port, args.line, True)
        except (serial.SerialException, OSError) as e:
            trouble = pulsed
            print(f"Warning: could not restore {args.line.upper()}: {e}",
                  file=sys.stderr)
        try:
            port.close()
        except (serial.SerialException, OSError) as e:
            trouble = trouble or pulsed
            print(f"Warning: error closing port: {e}", file=sys.stderr)

    if trouble:
        print("Pulse was sent, but the device may have dropped off the bus.",
              file=sys.stderr)
        return 3
    print("Pulse complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
