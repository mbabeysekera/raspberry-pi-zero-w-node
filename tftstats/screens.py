"""What gets drawn: the hello test card and the system stats page."""

from .canvas import (BLACK, BLUE, CYAN, GREEN, GREY, HEIGHT, NAVY, RED, WHITE, WIDTH,
                     YELLOW, Canvas)

MIB, GIB = 1024 ** 2, 1024 ** 3
TEMP_LIMIT_C = 85  # full scale of the temperature bar


def hello(pins, attempt=None):
    """Test card that shows the pins in use, colour order and panel edges."""
    c = Canvas()
    # A 1 px border: if an edge is missing or shows noise, adjust --xoff/--yoff.
    c.rect(0, 0, WIDTH, HEIGHT, WHITE)
    c.rect(1, 1, WIDTH - 2, HEIGHT - 2, BLACK)
    if attempt:
        c.centred(6, f"TRY {attempt}", YELLOW, 2)
    c.centred(28, "HELLO", WHITE, 3)
    c.centred(54, "WORLD", WHITE, 3)
    # If the bar labelled RED looks blue, run again with --rgb.
    for y, name, colour in ((82, "RED", RED), (98, "GREEN", GREEN), (114, "BLUE", BLUE)):
        c.rect(14, y, 100, 13, colour)
        c.centred(y + 3, name, BLACK if name == "GREEN" else WHITE)
    c.centred(132, f"A0 {pins.a0}  RST {pins.reset}", YELLOW)
    c.centred(145, f"CS {pins.cs}", YELLOW)
    return c


def load_colour(fraction):
    if fraction >= 0.85:
        return RED
    return YELLOW if fraction >= 0.7 else GREEN


def format_uptime(seconds):
    minutes = int(seconds) // 60
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    return f"{days}d {hours:02}:{minutes:02}"


def _gauge(c, y, label, value, fraction):
    c.text(4, y, label, CYAN)
    c.right(WIDTH - 4, y, value, WHITE)
    c.rect(4, y + 10, WIDTH - 8, 8, GREY)
    filled = round((WIDTH - 8) * min(max(fraction, 0.0), 1.0))
    c.rect(4, y + 10, filled, 8, load_colour(fraction))


def stats(s):
    """The stats page for a stats.Snapshot."""
    c = Canvas()
    c.rect(0, 0, WIDTH, 15, NAVY)
    c.centred(4, s.hostname[:21], WHITE)
    c.centred(20, s.ip, YELLOW)
    _gauge(c, 34, "CPU", f"{s.cpu_percent:.0f}%", s.cpu_percent / 100)
    _gauge(c, 60, "TEMP", f"{s.temp_c:.1f}C", s.temp_c / TEMP_LIMIT_C)
    _gauge(c, 86, "RAM", f"{s.mem_used / MIB:.0f}/{s.mem_total / MIB:.0f}M",
           s.mem_used / s.mem_total)
    _gauge(c, 112, "DISK", f"{s.disk_used / GIB:.1f}/{s.disk_total / GIB:.0f}G",
           s.disk_used / s.disk_total)
    c.text(4, 145, "UP", CYAN)
    c.right(WIDTH - 4, 145, format_uptime(s.uptime_s), WHITE)
    return c
