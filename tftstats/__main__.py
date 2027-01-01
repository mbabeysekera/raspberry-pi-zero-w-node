"""Command line: python3 -m tftstats [stats|hello|scan]"""

import argparse
import itertools
import signal
import sys
import time

from . import pihole, screens
from .st7735 import ST7735, Pins
from .stats import Sampler

PAGES = {"both": ("system", "pihole"), "system": ("system",), "pihole": ("pihole",)}


def parse_args(argv=None):
    defaults = Pins()
    p = argparse.ArgumentParser(prog="tftstats",
                                description="System and Pi-hole stats on an ST7735 display.")
    p.add_argument("mode", nargs="?", default="stats", choices=("stats", "hello", "scan"),
                   help="stats: live pages (default); hello: test card; "
                        "scan: try every order of the A0/RESET/CS pins")
    p.add_argument("--page", default="both", choices=tuple(PAGES),
                   help="which stats to show (default: both, taking turns)")
    p.add_argument("--rotate", type=float, default=8.0, help="seconds each page stays up")
    p.add_argument("--interval", type=float, default=2.0, help="seconds between stats updates")
    p.add_argument("--pihole-url", default=pihole.URL)
    p.add_argument("--pihole-password-file", default=pihole.PASSWORD_FILE)
    p.add_argument("--a0", type=int, default=defaults.a0)
    p.add_argument("--reset", type=int, default=defaults.reset)
    p.add_argument("--cs", type=int, default=defaults.cs)
    p.add_argument("--hold", type=float, default=6.0, help="seconds per attempt in scan mode")
    p.add_argument("--rgb", action="store_true", help="use if red and blue are swapped")
    p.add_argument("--xoff", type=int, default=0, help="often 1 on 'green tab' panels")
    p.add_argument("--yoff", type=int, default=0, help="often 2 on 'green tab' panels")
    p.add_argument("--speed", type=int, default=8_000_000, help="SPI clock in Hz")
    return p.parse_args(argv)


def pin_orders(pins):
    """All six ways to assign the three pin numbers to A0, RESET and CS."""
    return [Pins(*order) for order in itertools.permutations((pins.a0, pins.reset, pins.cs))]


def page_at(elapsed, pages, rotate):
    return pages[int(elapsed // rotate) % len(pages)]


def show_stats(display, args):
    pages = PAGES[args.page]
    sampler = Sampler()
    hole = pihole.PiHole(args.pihole_url, args.pihole_password_file)
    problem = None  # the last Pi-hole error, so that each one is logged once
    start = time.monotonic()
    try:
        while True:
            time.sleep(args.interval)
            snapshot = sampler.read()  # every time, so CPU load covers one interval
            if page_at(time.monotonic() - start, pages, args.rotate) == "system":
                display.show(screens.system(snapshot))
                continue
            try:
                canvas = screens.pihole(hole.read())
                problem = None
            except pihole.PiHoleError as err:
                if str(err) != problem:
                    problem = str(err)
                    print(f"Pi-hole: {problem}", file=sys.stderr, flush=True)
                canvas = screens.pihole_error(problem)
            display.show(canvas)
    finally:
        hole.close()


def run(args):
    pins = Pins(args.a0, args.reset, args.cs)
    options = {"rgb_order": args.rgb, "xoff": args.xoff, "yoff": args.yoff,
               "speed_hz": args.speed}

    if args.mode == "hello":
        with ST7735(pins, **options) as display:
            display.show(screens.hello(pins))
        print(f"Sent with A0={pins.a0} RESET={pins.reset} CS={pins.cs}. Check the screen.")
    elif args.mode == "scan":
        orders = pin_orders(pins)
        for n, order in enumerate(orders, 1):
            print(f"TRY {n}/{len(orders)}: A0={order.a0} RESET={order.reset} CS={order.cs}",
                  flush=True)
            with ST7735(order, **options) as display:
                display.show(screens.hello(order, attempt=n))
            time.sleep(args.hold)
        print("Done. Which TRY number appeared on the screen?")
    else:
        with ST7735(pins, **options) as display:
            show_stats(display, args)


def main(argv=None):
    args = parse_args(argv)
    # Let "systemctl stop" and "timeout" end the program as cleanly as Ctrl+C.
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        run(args)
    except KeyboardInterrupt:
        pass
    except FileNotFoundError as err:
        if "/dev/spidev" in str(err) or not err.filename:
            sys.exit("SPI is not available: enable it as described in the README.")
        raise
    except Exception as err:
        if "busy" in str(err).lower():
            sys.exit(f"{err}: a pin is in use. Is dtoverlay=spi0-0cs set, "
                     "and no other copy running?")
        raise


if __name__ == "__main__":
    main()
