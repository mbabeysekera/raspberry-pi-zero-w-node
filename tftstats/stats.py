"""Read system statistics from Linux, using only the standard library."""

import shutil
import socket
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Snapshot:
    hostname: str
    ip: str
    cpu_percent: float
    temp_c: float
    mem_used: int
    mem_total: int
    disk_used: int
    disk_total: int
    uptime_s: float


def cpu_times(proc_stat):
    """Return (busy, total) jiffies from the text of /proc/stat."""
    # user nice system idle iowait irq softirq steal; guest time is already in user.
    values = [int(v) for v in proc_stat.split("\n", 1)[0].split()[1:9]]
    total = sum(values)
    return total - values[3] - values[4], total


def memory(meminfo):
    """Return (used, total) bytes from the text of /proc/meminfo."""
    kib = {line.split(":")[0]: int(line.split()[1]) for line in meminfo.splitlines() if line}
    total = kib["MemTotal"]
    return (total - kib["MemAvailable"]) * 1024, total * 1024


def ip_address():
    """The address used to reach the network. Connecting a UDP socket sends nothing."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "no network"


class Sampler:
    """Takes snapshots. CPU load is measured between one call and the next."""

    def __init__(self):
        self._previous = self._cpu()

    @staticmethod
    def _cpu():
        return cpu_times(Path("/proc/stat").read_text())

    def read(self):
        busy, total = self._cpu()
        old_busy, old_total = self._previous
        self._previous = busy, total
        elapsed = total - old_total
        mem_used, mem_total = memory(Path("/proc/meminfo").read_text())
        disk = shutil.disk_usage("/")
        return Snapshot(
            hostname=socket.gethostname(),
            ip=ip_address(),
            cpu_percent=100 * (busy - old_busy) / elapsed if elapsed > 0 else 0.0,
            temp_c=int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000,
            mem_used=mem_used,
            mem_total=mem_total,
            disk_used=disk.used,
            disk_total=disk.total,
            uptime_s=float(Path("/proc/uptime").read_text().split()[0]),
        )
