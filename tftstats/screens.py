"""What gets drawn: the test card and the two stats pages."""

from .canvas import (ACCENT, BACKGROUND, BAD, BLACK, BLUE, GOOD, GREEN, HEIGHT, LABEL,
                     PANEL, RED, TEXT, WARN, WHITE, WIDTH, YELLOW, Canvas, text_width)

MIB, GIB = 1024 ** 2, 1024 ** 3
TEMP_LIMIT_C = 85  # full scale of the temperature bar

# Islands sit in two columns with a 2 px gap between them and at the edges.
TILE_W = 77
LEFT, RIGHT = 2, 81


def hello(pins, attempt=None):
    """Test card that shows the pins in use, colour order and panel edges."""
    c = Canvas()
    # A 1 px border: if an edge is missing or shows noise, adjust --xoff/--yoff.
    c.rect(0, 0, WIDTH, HEIGHT, WHITE)
    c.rect(1, 1, WIDTH - 2, HEIGHT - 2, BLACK)
    if attempt:
        c.centred(4, f"TRY {attempt}", YELLOW, 2)
    c.centred(24, "HELLO WORLD", WHITE, 2)
    # If the bar labelled RED looks blue, run again with --bgr.
    for y, name, colour in ((46, "RED", RED), (62, "GREEN", GREEN), (78, "BLUE", BLUE)):
        c.rect(14, y, WIDTH - 28, 13, colour)
        c.centred(y + 3, name, BLACK if name == "GREEN" else WHITE)
    c.centred(104, f"A0 {pins.a0}  RST {pins.reset}  CS {pins.cs}", YELLOW)
    return c


def load_colour(fraction):
    if fraction >= 0.85:
        return BAD
    return WARN if fraction >= 0.7 else GOOD


def format_uptime(seconds):
    minutes = int(seconds) // 60
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    return f"{days}d {hours:02}:{minutes:02}"


def compact(number):
    """A count in at most five characters: 1234, 123K, 1.2M."""
    if number < 100_000:
        return str(number)
    if number < 999_500:
        return f"{number / 1000:.0f}K"
    return f"{number / 1_000_000:.1f}M"


def _header(c, title):
    c.rect(0, 0, WIDTH, 14, ACCENT)
    c.centred(3, title[:26], BACKGROUND)


def _centre_in(c, x, w, y, message, colour, scale=1):
    c.text(x + (w - text_width(message, scale)) // 2, y, message, colour, scale)


def _tile(c, x, y, label, value, colour=TEXT, fraction=None):
    """One island: a label, a large value and optionally a bar."""
    c.island(x, y, TILE_W, 35, PANEL)
    _centre_in(c, x, TILE_W, y + 4, label, LABEL)
    _centre_in(c, x, TILE_W, y + 15, value, colour, 2)
    if fraction is not None:
        c.rect(x + 5, y + 30, TILE_W - 10, 3, BACKGROUND)
        filled = round((TILE_W - 10) * min(max(fraction, 0.0), 1.0))
        c.rect(x + 5, y + 30, filled, 3, load_colour(fraction))


def system(s):
    """The system page for a stats.Snapshot."""
    c = Canvas()
    _header(c, s.hostname)
    c.island(LEFT, 16, WIDTH - 4, 15, PANEL)
    c.centred(20, s.ip, WARN)
    _tile(c, LEFT, 33, "CPU", f"{s.cpu_percent:.0f}%", fraction=s.cpu_percent / 100)
    _tile(c, RIGHT, 33, "TEMP", f"{s.temp_c:.1f}C", fraction=s.temp_c / TEMP_LIMIT_C)
    _tile(c, LEFT, 70, f"RAM /{s.mem_total / MIB:.0f}M", f"{s.mem_used / MIB:.0f}M",
          fraction=s.mem_used / s.mem_total)
    _tile(c, RIGHT, 70, f"DISK /{s.disk_total / GIB:.0f}G", f"{s.disk_used / GIB:.1f}G",
          fraction=s.disk_used / s.disk_total)
    c.island(LEFT, 107, WIDTH - 4, 19, PANEL)
    c.centred(113, f"UP {format_uptime(s.uptime_s)}", TEXT)
    return c


def pihole(s):
    """The Pi-hole page for a pihole.PiHoleStats."""
    c = Canvas()
    _header(c, "PI-HOLE")
    _tile(c, LEFT, 16, "QUERIES", compact(s.queries))
    _tile(c, RIGHT, 16, "BLOCKED", compact(s.blocked), BAD)
    _tile(c, LEFT, 53, "BLOCKED %", f"{s.percent_blocked:.1f}", WARN)
    _tile(c, RIGHT, 53, "BLOCKLIST", compact(s.domains))
    _tile(c, LEFT, 90, "CLIENTS", compact(s.clients))
    _tile(c, RIGHT, 90, "BLOCKING", "ON" if s.blocking else "OFF",
          GOOD if s.blocking else BAD)
    return c


def pihole_error(reason):
    c = Canvas()
    _header(c, "PI-HOLE")
    c.island(LEFT, 40, WIDTH - 4, 48, PANEL)
    c.centred(51, "unavailable", BAD, 2)
    c.centred(73, reason[:24], TEXT)
    return c
