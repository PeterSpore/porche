"""
Lightweight auto-clicker: presses '4' when red colors appear on screen.

Requirements:
    pip install pillow pynput mss

Usage:
    python auto_clicker.py [--threshold 200] [--region x,y,w,h] [--interval 0.1]

Keys:
    F6  = Start/Stop
    F7  = Quit
"""

import argparse
import sys
import threading
import time

try:
    import mss
    from PIL import Image
    from pynput import keyboard
    from pynput.keyboard import Controller, Key
except ImportError:
    print("Missing dependencies. Install with:")
    print("  pip install pillow pynput mss")
    sys.exit(1)

# ── state ───────────────────────────────────────────────────────────────
active = False
running = True
kb = Controller()


def is_red(r: int, g: int, b: int, threshold: int) -> bool:
    """Return True if the pixel is 'red enough'."""
    return r >= threshold and g < 100 and b < 100


def scan_region(sct: mss.mss, monitor: dict, threshold: int, sample_step: int) -> bool:
    """Grab the region and check for red pixels by sampling."""
    img = sct.grab(monitor)
    pixels = img.raw  # BGRA byte buffer

    width, height = img.width, img.height
    for y in range(0, height, sample_step):
        offset = y * width * 4
        for x in range(0, width, sample_step):
            idx = offset + x * 4
            b, g, r = pixels[idx], pixels[idx + 1], pixels[idx + 2]
            if is_red(r, g, b, threshold):
                return True
    return False


def loop(region: tuple | None, threshold: int, interval: float, sample_step: int) -> None:
    global active, running

    with mss.mss() as sct:
        if region:
            monitor = {
                "left": region[0],
                "top": region[1],
                "width": region[2],
                "height": region[3],
            }
        else:
            monitor = sct.monitors[1]  # primary display

        while running:
            if active and scan_region(sct, monitor, threshold, sample_step):
                kb.press("4")
                kb.release("4")
            time.sleep(interval)


def on_press(key: keyboard.Key) -> None:
    global active, running
    if key == Key.f6:
        active = not active
        state = "ON" if active else "OFF"
        print(f"[auto-clicker] {state}")
    elif key == Key.f7:
        running = False
        active = False
        print("[auto-clicker] Quitting...")


def main() -> None:
    parser = argparse.ArgumentParser(description="Press '4' when red appears on screen.")
    parser.add_argument(
        "--threshold",
        type=int,
        default=200,
        help="Minimum red channel value to count as 'red' (default: 200)",
    )
    parser.add_argument(
        "--region",
        type=str,
        default=None,
        help="Screen region as x,y,w,h (default: full primary monitor)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.05,
        help="Seconds between scans (default: 0.05)",
    )
    parser.add_argument(
        "--sample-step",
        type=int,
        default=4,
        help="Check every Nth pixel for speed (default: 4)",
    )
    args = parser.parse_args()

    region = None
    if args.region:
        region = tuple(int(v) for v in args.region.split(","))
        if len(region) != 4:
            parser.error("--region must be x,y,w,h")

    print("Auto-clicker ready.  F6 = toggle | F7 = quit")
    print(f"  threshold={args.threshold}  interval={args.interval}s  sample_step={args.sample_step}")
    if region:
        print(f"  region=({region[0]}, {region[1]}, {region[2]}x{region[3]})")

    worker = threading.Thread(
        target=loop,
        args=(region, args.threshold, args.interval, args.sample_step),
        daemon=True,
    )
    worker.start()

    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()


if __name__ == "__main__":
    main()
