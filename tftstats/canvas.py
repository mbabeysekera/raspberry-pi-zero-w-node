"""An in-memory RGB565 frame buffer with just enough drawing for this project."""

from .font import glyph

WIDTH, HEIGHT = 160, 128  # landscape


def rgb(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


BLACK, WHITE = rgb(0, 0, 0), rgb(255, 255, 255)
RED, GREEN, BLUE = rgb(255, 0, 0), rgb(0, 255, 0), rgb(0, 0, 255)
YELLOW, CYAN = rgb(255, 255, 0), rgb(0, 255, 255)
GREY, NAVY = rgb(64, 64, 64), rgb(0, 0, 128)
PANEL = rgb(24, 32, 48)


def text_width(message, scale=1):
    return max(len(message) * 6 - 1, 0) * scale


class Canvas:
    def __init__(self):
        self.buf = bytearray(WIDTH * HEIGHT * 2)

    def rect(self, x, y, w, h, colour):
        """Fill a rectangle; anything outside the screen is clipped."""
        x0, x1 = max(x, 0), min(x + w, WIDTH)
        if x1 <= x0:
            return
        row_bytes = colour.to_bytes(2, "big") * (x1 - x0)
        for row in range(max(y, 0), min(y + h, HEIGHT)):
            start = (row * WIDTH + x0) * 2
            self.buf[start:start + len(row_bytes)] = row_bytes

    def island(self, x, y, w, h, colour):
        """A filled panel with rounded corners."""
        for row, inset in ((0, 3), (1, 1), (2, 1)):
            self.rect(x + inset, y + row, w - 2 * inset, 1, colour)
            self.rect(x + inset, y + h - 1 - row, w - 2 * inset, 1, colour)
        self.rect(x, y + 3, w, h - 6, colour)

    def text(self, x, y, message, colour, scale=1):
        for char in message:
            for col, bits in enumerate(glyph(char)):
                for row in range(7):
                    if bits & (1 << row):
                        self.rect(x + col * scale, y + row * scale, scale, scale, colour)
            x += 6 * scale

    def centred(self, y, message, colour, scale=1):
        self.text((WIDTH - text_width(message, scale)) // 2, y, message, colour, scale)

    def right(self, x, y, message, colour, scale=1):
        """Draw text that ends just before column x."""
        self.text(x - text_width(message, scale), y, message, colour, scale)
