# raspberry-pi-zero-w-node

Raspberry Pi Zero 2 W SPI TFT display controller for system and Pi-hole stats.

A 1.8" ST7735 display, mounted in landscape (160x128), takes turns between two
pages of tiles:

- **System:** host name, IP address, CPU load, temperature, memory, disk use and uptime.
- **Pi-hole:** queries, blocked queries and percentage, blocklist size, active
  clients and whether blocking is on.

## Wiring

| Display pin | Raspberry Pi GPIO (BCM) | Header pin |
|---|---|---|
| SDA | 10 (MOSI) | 19 |
| SCK | 11 (SCLK) | 23 |
| A0 | 25 | 22 |
| RESET | 8 | 24 |
| CS | 7 | 26 |

Connect power and backlight as your display module requires. The Pi's GPIO pins
take 3.3 V only.

## Setup

These steps are for Raspberry Pi OS (Debian 13, "trixie"). The program needs
Python 3 with `spidev` and `lgpio`, and no `pip` packages:

```bash
sudo apt-get install -y python3-spidev python3-lgpio
```

Enable SPI **without its chip select pins**. By default the SPI driver keeps
GPIO 8 and GPIO 7 for itself, and this wiring uses them for RESET and CS.

```bash
sudo raspi-config nonint do_spi 0
printf '\n[all]\ndtoverlay=spi0-0cs\n' | sudo tee -a /boot/firmware/config.txt
sudo reboot
```

### Pi-hole access

The Pi-hole page uses the Pi-hole v6 API on the same machine. It logs in with
the local CLI password in `/etc/pihole/cli_pw`, so your web password is not
needed. Let your user read it by joining the `pihole` group, then log in again:

```bash
sudo usermod -aG pihole "$USER"
```

This also lets that user read Pi-hole's other group-readable files, including
the DNS query history. To avoid that, create an app password in the Pi-hole web
settings, save it to a file only you can read, and pass
`--pihole-password-file`.

Without Pi-hole, use `--page system`.

## Run

From the project folder:

```bash
python3 -m tftstats                  # both pages in turn, Ctrl+C to stop
python3 -m tftstats --page pihole     # one page only: system or pihole
python3 -m tftstats --rotate 15      # seconds per page (default 8)
python3 -m tftstats hello            # test card
python3 -m tftstats scan --hold 20   # try every order of A0, RESET and CS
```

`python3 hello.py` and `python3 hello.py --scan` are shortcuts for the last two.

## Start at boot

With the project in `~/raspberry-pi-zero-w-node`:

```bash
sudo cp deploy/tftstats@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now "tftstats@$USER"
```

Stop it with `sudo systemctl stop "tftstats@$USER"` before running the program
by hand, because only one copy can use the pins. Logs:
`journalctl -u "tftstats@$USER"`.

## Troubleshooting

| What you see | What to try |
|---|---|
| Noise, but no text | The A0, RESET or CS pin is wrong: run `scan`, then pass `--a0`, `--reset` and `--cs` |
| The bar labelled RED looks blue | `--bgr` |
| Border cut off, or noise along an edge | `--xoff 1 --yoff 2` |
| Pi-hole page says `no permission` | Join the `pihole` group, then log in again or restart the service |
| Dark screen, no backlight | Check power and the backlight connection |
| `a pin is in use` | Check for `dtoverlay=spi0-0cs`, and for another running copy |

## Tests

The drawing and parsing code is tested without hardware:

```bash
python3 -m unittest
```
