"""Tests for everything that does not need the hardware: python3 -m unittest"""

import unittest

from tftstats import screens
from tftstats.__main__ import page_at, parse_args, pin_orders
from tftstats.canvas import HEIGHT, WHITE, WIDTH, Canvas, text_width
from tftstats.font import glyph
from tftstats.pihole import PiHoleStats
from tftstats.st7735 import Pins
from tftstats.stats import Snapshot, cpu_times, memory


def pixel(canvas, x, y):
    i = (y * WIDTH + x) * 2
    return int.from_bytes(canvas.buf[i:i + 2], "big")


class CanvasTests(unittest.TestCase):
    def test_every_printable_character_has_five_columns(self):
        for code in range(32, 127):
            self.assertEqual(len(glyph(chr(code))), 5, chr(code))
        self.assertEqual(glyph("~"), bytes.fromhex("0804081008"))

    def test_unknown_character_becomes_question_mark(self):
        self.assertEqual(glyph("é"), glyph("?"))

    def test_drawing_off_screen_is_clipped(self):
        c = Canvas()
        c.rect(-5, -5, WIDTH + 20, HEIGHT + 20, WHITE)
        c.rect(WIDTH + 1, 0, 5, 5, WHITE)
        c.text(WIDTH - 3, HEIGHT - 3, "AB", WHITE, 3)
        self.assertEqual(len(c.buf), WIDTH * HEIGHT * 2)
        self.assertEqual(pixel(c, WIDTH - 1, HEIGHT - 1), WHITE)

    def test_text_width_has_no_trailing_gap(self):
        self.assertEqual(text_width("AB", 2), 22)
        self.assertEqual(text_width(""), 0)


class StatsTests(unittest.TestCase):
    def test_cpu_times_count_iowait_as_idle(self):
        self.assertEqual(cpu_times("cpu  10 0 20 60 10 0 0 0 5 0\ncpu0 1 2 3 4\n"), (30, 100))

    def test_memory_uses_available_not_free(self):
        meminfo = "MemTotal: 1000 kB\nMemFree: 100 kB\nMemAvailable: 750 kB\n"
        self.assertEqual(memory(meminfo), (250 * 1024, 1000 * 1024))

    def test_uptime_format(self):
        self.assertEqual(screens.format_uptime(90061), "1d 01:01")


class ScreenTests(unittest.TestCase):
    def test_screens_render_a_full_frame(self):
        snapshot = Snapshot("a-very-long-host-name-indeed", "192.0.2.10", 250.0, 99.0,
                            1, 2, 1, 2, 0)
        hole = PiHoleStats(10 ** 9, 10 ** 9, 100.0, 10 ** 9, 10 ** 6, False)
        for canvas in (screens.system(snapshot), screens.pihole(hole),
                       screens.pihole_error("not reachable"), screens.hello(Pins(), attempt=6)):
            self.assertEqual(len(canvas.buf), WIDTH * HEIGHT * 2)

    def test_counts_fit_in_five_characters(self):
        cases = {0: "0", 99_999: "99999", 100_000: "100K", 999_499: "999K",
                 999_500: "1.0M", 1_250_000: "1.2M"}
        for number, text in cases.items():
            self.assertEqual(screens.compact(number), text)

    def test_pages_take_turns(self):
        pages = ("system", "pihole")
        self.assertEqual([page_at(t, pages, 8) for t in (0, 7.9, 8, 16)],
                         ["system", "system", "pihole", "system"])

    def test_scan_tries_all_six_orders(self):
        orders = pin_orders(Pins(1, 2, 3))
        self.assertEqual(len(set(orders)), 6)
        self.assertEqual(orders[0], Pins(1, 2, 3))


class CliTests(unittest.TestCase):
    def test_defaults_to_the_stats_page_on_the_confirmed_pins(self):
        args = parse_args([])
        self.assertEqual(args.mode, "stats")
        self.assertEqual((args.a0, args.reset, args.cs), (25, 8, 7))


if __name__ == "__main__":
    unittest.main()
