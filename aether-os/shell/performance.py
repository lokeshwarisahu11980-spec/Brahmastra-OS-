"""Hardware policy. Pure decisions separated from GTK for regression tests."""
import os
from pathlib import Path
from functools import lru_cache

PROFILES = [('Automatic', 'auto'), ('Ultra-Light', 'light'),
            ('Balanced', 'balanced'), ('Maximum Quality', 'quality')]


def select(request, cores, memory_mib, gpu):
    if request in ('light', 'balanced', 'quality'):
        return request
    if cores <= 2 or memory_mib <= 4096:
        return 'light'
    if gpu and cores >= 6 and memory_mib >= 8192:
        return 'quality'
    return 'balanced'


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ''


@lru_cache(maxsize=1)
def hardware():
    try:
        cores = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        cores = os.cpu_count() or 1
    memory = 4096
    for line in read('/proc/meminfo').splitlines():
        if line.startswith('MemTotal:'):
            memory = int(line.split()[1]) // 1024
    # Account for cgroup v2 limits when exposed to the desktop.
    limit = read('/sys/fs/cgroup/memory.max')
    if limit.isdecimal():
        memory = min(memory, int(limit) // 1048576)
    quota = read('/sys/fs/cgroup/cpu.max').split()
    if len(quota) == 2 and quota[0].isdecimal() and quota[1].isdecimal():
        cores = min(cores, int(quota[0]) / max(1, int(quota[1])))
    gpu = os.getenv('AETHER_CLOUD') != '1' and any(
        os.access(node, os.R_OK | os.W_OK) for node in Path('/dev/dri').glob('renderD*'))
    return cores, memory, gpu
