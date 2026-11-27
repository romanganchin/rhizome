#!/usr/bin/env python3
"""Show live raw readings from MCP3008 channels, side by side.

Use it to test sensors in bulk and capture calibration values:
  - hold a sensor in the air      -> its "dry" value
  - stand it in a glass of water  -> its "wet" value (don't submerge past the line)

    python calibrate.py                 # channel 0
    python calibrate.py --channels 0-7  # all eight at once
    python calibrate.py --channels 0,2,5

Ctrl-C prints the min and max seen on each channel. An unconnected channel
floats and shows random numbers, so that's normal.
"""

import argparse
import statistics
import sys
import time


def parse_channels(text):
    """'0-7' -> [0..7], '0,2,5' -> [0, 2, 5], '3' -> [3]."""
    channels = set()
    for part in text.split(","):
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-"))
            channels.update(range(lo, hi + 1))
        else:
            channels.add(int(part))
    if not channels or not all(0 <= c <= 7 for c in channels):
        raise argparse.ArgumentTypeError("channels must be in 0-7, e.g. 0-7 or 0,2,5")
    return sorted(channels)


def main():
    p = argparse.ArgumentParser(description="Live raw MCP3008 readings for calibration.")
    p.add_argument("--channels", type=parse_channels, default=[0],
                   help="channels to read: 0-7, 0,2,5 or 3 (default: 0)")
    p.add_argument("--interval", type=float, default=1.0,
                   help="seconds between rows (default: 1.0)")
    p.add_argument("--samples", type=int, default=5,
                   help="readings per value; the median is shown (default: 5)")
    args = p.parse_args()

    from gpiozero import MCP3008  # imported late so --help works off the Pi

    adcs = {ch: MCP3008(channel=ch) for ch in args.channels}
    lows = {ch: None for ch in adcs}
    highs = {ch: None for ch in adcs}

    header = "  ".join(f"CH{ch:<4}" for ch in adcs)
    print(f"Raw 0-1023, higher = drier. Ctrl-C to stop.\n{header}")
    try:
        while True:
            row = []
            for ch, adc in adcs.items():
                value = int(statistics.median(adc.raw_value for _ in range(args.samples)))
                lows[ch] = value if lows[ch] is None else min(lows[ch], value)
                highs[ch] = value if highs[ch] is None else max(highs[ch], value)
                row.append(f"{value:<6}")
            print("  ".join(row), flush=True)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nchannel   min   max   (in water ~ min, in air ~ max)")
        for ch in adcs:
            print(f"CH{ch:<7} {lows[ch]!s:<5} {highs[ch]!s:<5}")
    finally:
        for adc in adcs.values():
            adc.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
