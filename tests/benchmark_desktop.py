"""Sample the four running X11 overlays on Linux. Output CSV, no UI actions."""
import argparse
import csv
import math
import os
from pathlib import Path
import sys
import time


APPS = ('window-bubble', 'wheel-launcher', 'dynamic-island', 'radial-menu')
TICKS = os.sysconf('SC_CLK_TCK')


def processes():
    for path in Path('/proc').glob('[0-9]*'):
        try:
            if path.stat().st_uid != os.getuid():
                continue
            args = (path / 'cmdline').read_bytes().split(b'\0')
            if b'--daemon' in args:
                for arg in args[:4]:
                    name = os.path.basename(os.fsdecode(arg))
                    if name in APPS:
                        yield name, path
                        break
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue


def sample(proc):
    # /proc/PID/stat has a parenthesized command that can contain spaces.
    stat = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
    peak = next(line for line in (proc / 'status').read_text().splitlines() if line.startswith('VmHWM:'))
    mem = {}
    for line in (proc / 'smaps_rollup').read_text().splitlines()[1:]:
        key, value = line.split(':', 1)
        if key in ('Pss', 'Private_Clean', 'Private_Dirty', 'Rss'):
            mem[key] = int(value.split()[0])
    kib = mem['Pss'], mem['Private_Clean'] + mem['Private_Dirty'], mem['Rss'], int(peak.split()[1])
    return stat[19], (int(stat[11]) + int(stat[12])) / TICKS, [round(n / 1024, 2) for n in kib], int(stat[17])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=1)
    parser.add_argument('--interval', type=float, default=5)
    args = parser.parse_args()
    if args.samples < 1 or not math.isfinite(args.interval) or args.interval <= 0:
        parser.error('samples and interval must be positive')
    targets = sorted(processes())
    if not targets:
        parser.error('no running overlay daemons found')
    writer = csv.writer(sys.stdout)
    writer.writerow(('elapsed_s', 'app', 'pid', 'pss_mib', 'uss_mib', 'rss_mib', 'peak_rss_mib', 'threads', 'cpu_pct'))
    previous = {}
    start = time.monotonic()
    for i in range(args.samples):
        if i:
            time.sleep(max(0, start + i * args.interval - time.monotonic()))
        now = time.monotonic()
        for name, proc in targets:
            try:
                born, cpu, memory, threads = sample(proc)
            except (OSError, StopIteration, KeyError, IndexError):
                sys.exit(f'Cannot sample {name} PID {proc.name}. Check permissions or restart the benchmark.')
            pct = ''
            if proc in previous:
                identity, then, old = previous[proc]
                if born != identity:
                    sys.exit(f'PID {proc.name} was reused. Restart the benchmark.')
                pct = round(100 * (cpu - old) / (now - then), 2)
            previous[proc] = born, now, cpu
            writer.writerow((round(now - start, 3), name, proc.name, *memory, threads, pct))
        sys.stdout.flush()


if __name__ == '__main__':
    main()
