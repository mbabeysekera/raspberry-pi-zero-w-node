"""Minimal ST7735 driver using spidev for data and lgpio for the control pins."""

import time
from dataclasses import dataclass

from .canvas import HEIGHT, WIDTH


@dataclass(frozen=True)
class Pins:
    """BCM numbers. MOSI (GPIO10) and SCK (GPIO11) are fixed by SPI0."""

    a0: int = 25
    reset: int = 8
    cs: int = 7


class ST7735:
    def __init__(self, pins=Pins(), *, bgr_order=False, xoff=0, yoff=0, speed_hz=8_000_000):
        # Imported here so that drawing and tests work without the hardware libraries.
        import lgpio
        import spidev

        self._lgpio = lgpio
        self.pins = pins
        self._xoff, self._yoff = xoff, yoff
        # Landscape, rotated 90 degrees counter-clockwise from the panel's portrait.
        self._madctl = 0x68 if bgr_order else 0x60

        self._spi = spidev.SpiDev()
        self._spi.open(0, 0)
        self._spi.mode = 0
        self._spi.max_speed_hz = speed_hz
        self._spi.no_cs = True  # CS is driven by hand

        self._gpio = lgpio.gpiochip_open(0)
        for pin in (pins.a0, pins.reset, pins.cs):
            lgpio.gpio_claim_output(self._gpio, pin, 1)

    def __enter__(self):
        self.init()
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        """Release the pins. The panel keeps showing its last picture."""
        for pin in (self.pins.a0, self.pins.reset, self.pins.cs):
            self._lgpio.gpio_free(self._gpio, pin)
        self._lgpio.gpiochip_close(self._gpio)
        self._spi.close()

    def _set(self, pin, level):
        self._lgpio.gpio_write(self._gpio, pin, level)

    def _command(self, cmd, data=b"", delay=0.0):
        self._set(self.pins.cs, 0)
        self._set(self.pins.a0, 0)  # A0 low = command
        self._spi.writebytes2(bytes([cmd]))
        if data:
            self._set(self.pins.a0, 1)  # A0 high = data
            self._spi.writebytes2(data)
        self._set(self.pins.cs, 1)
        time.sleep(delay)

    def init(self):
        for level, wait in ((1, 0.05), (0, 0.05), (1, 0.15)):
            self._set(self.pins.reset, level)
            time.sleep(wait)
        hx = bytes.fromhex
        self._command(0x01, delay=0.15)                 # software reset
        self._command(0x11, delay=0.5)                  # leave sleep
        self._command(0xB1, hx("012C2D"))               # frame rate
        self._command(0xB2, hx("012C2D"))
        self._command(0xB3, hx("012C2D012C2D"))
        self._command(0xB4, hx("07"))                   # inversion control
        self._command(0xC0, hx("A20284"))               # power
        self._command(0xC1, hx("C5"))
        self._command(0xC2, hx("0A00"))
        self._command(0xC3, hx("8A2A"))
        self._command(0xC4, hx("8AEE"))
        self._command(0xC5, hx("0E"))                   # VCOM
        self._command(0x20)                             # inversion off
        self._command(0x36, bytes([self._madctl]))      # orientation, colour order
        self._command(0x3A, hx("05"))                   # 16-bit colour
        self._command(0xE0, hx("021C0712373229 2D29252B3900010310"))  # gamma
        self._command(0xE1, hx("031D07062E2C292D2E2E373F00000210"))
        self._command(0x13, delay=0.01)                 # normal mode
        self._command(0x29, delay=0.1)                  # display on

    def show(self, canvas):
        x, y = self._xoff, self._yoff
        self._command(0x2A, bytes([0, x, 0, x + WIDTH - 1]))
        self._command(0x2B, bytes([0, y, 0, y + HEIGHT - 1]))
        self._command(0x2C, canvas.buf)
