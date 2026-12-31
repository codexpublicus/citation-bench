"""The machine a run was timed on, for the run's metadata.

A speed means nothing without the hardware under it, so bench/run.py --save records the
CPU model, core counts and memory beside the platform. Anything the platform doesn't say
is null, never a guess.
"""

import os
import platform
import re
import subprocess
from pathlib import Path

CPUINFO = Path("/proc/cpuinfo")
MEMINFO = Path("/proc/meminfo")


def read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def sysctl(name):
    """One sysctl value, on systems with no /proc (macOS)."""
    try:
        return subprocess.run(
            ["sysctl", "-n", name], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def cpu_model(cpuinfo):
    m = re.search(r"^model name\s*:\s*(.+)$", cpuinfo, re.MULTILINE)
    return " ".join(m.group(1).split()) if m else None


def physical_cores(cpuinfo):
    """Distinct (socket, core) pairs, or None when cpuinfo doesn't name them."""
    cores = set()
    for block in cpuinfo.split("\n\n"):
        fields = dict(
            re.findall(r"^(physical id|core id)\s*:\s*(\d+)$", block, re.MULTILINE)
        )
        if len(fields) == 2:
            cores.add((fields["physical id"], fields["core id"]))
    return len(cores) or None


def memory_bytes(meminfo):
    m = re.search(r"^MemTotal:\s*(\d+) kB$", meminfo, re.MULTILINE)
    return int(m.group(1)) * 1024 if m else None


def usable_cpus():
    """The logical CPUs this process may run on, which a container can cut down."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return os.cpu_count()


def load_average():
    try:
        return round(os.getloadavg()[0], 2)
    except (AttributeError, OSError):
        return None


def host():
    cpuinfo, meminfo = read(CPUINFO), read(MEMINFO)
    memory = memory_bytes(meminfo) or int(sysctl("hw.memsize") or 0)
    cores = physical_cores(cpuinfo) or int(sysctl("hw.physicalcpu") or 0)
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu": cpu_model(cpuinfo) or sysctl("machdep.cpu.brand_string") or None,
        "cores": cores or None,
        "logical_cpus": os.cpu_count(),
        "usable_cpus": usable_cpus(),
        "memory_gb": round(memory / 1024**3, 1) if memory else None,
        "load_1m": load_average(),
    }
