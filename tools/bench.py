#!/usr/bin/env python3
"""Times Plus42 on the PX-42F and shows where core 1 spent the time.

    tools/bench.py [--elf build/PX-42F-Plus.elf] [--top 30] [--callers N] [--runs 1]

Sends !BENCH on the console (free42_app.cc: a 10000-loop program, 1 + DSE
GTO, as demos/TST.raw, with core 1 sampled 3000 times a second by
profile.c), waits for BENCH END, and names the sampled addresses from the
ELF's symbol table: the share of each function, and of flash (XIP) and RAM;
--callers N: for the top N, who called them (LR at the sample: right in a
leaf or before a function's first call, a guess after it).
The ELF has to be the one flashed. Fails if a terminal app has the port."""
import argparse, bisect, collections, glob, os, re, select, subprocess, sys, termios, time, tty

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def nm_path():
    found = sorted(glob.glob(os.path.expanduser('~/.pico-sdk/toolchain/*/bin/arm-none-eabi-nm')))
    return found[-1] if found else 'arm-none-eabi-nm'


def symbols(elf):
    out = subprocess.run([nm_path(), '-C', '-n', '-S', '--defined-only', elf],
                         capture_output=True, text=True, check=True).stdout
    syms = []
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4 and parts[2].lower() in 'tw':
            syms.append((int(parts[0], 16) & ~1, int(parts[1], 16), parts[3]))
    syms.sort()
    return syms


def name_of(syms, starts, pc):
    i = bisect.bisect_right(starts, pc) - 1
    if i >= 0:
        start, size, name = syms[i]
        if pc < start + max(size, 1):
            return name
    return '?%08x' % pc


def run_bench(port):
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        tty.setraw(fd)
        attrs = termios.tcgetattr(fd)
        attrs[2] |= termios.CLOCAL | termios.CREAD
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        quiet = time.time()
        while time.time() - quiet < 0.4:  # the !HELP greeting
            if select.select([fd], [], [], 0.05)[0]:
                try:
                    if os.read(fd, 4096):
                        quiet = time.time()
                except BlockingIOError:
                    pass
        os.write(fd, b'!BENCH\r')
        out, end = b'', time.time() + 120
        while time.time() < end and b'BENCH END' not in out:
            if select.select([fd], [], [], 0.1)[0]:
                try:
                    out += os.read(fd, 65536)
                except BlockingIOError:
                    pass
        return out.decode(errors='replace')
    finally:
        os.close(fd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--elf', default=os.path.join(ROOT, 'build/PX-42F-Plus.elf'))
    ap.add_argument('--top', type=int, default=30)
    ap.add_argument('--callers', type=int, default=0)
    ap.add_argument('--runs', type=int, default=1)
    args = ap.parse_args()
    ports = sorted(glob.glob('/dev/cu.usbmodem*'))
    if not ports:
        sys.exit('No PX-42F port: is it plugged in and on?')
    syms = symbols(args.elf)
    starts = [s[0] for s in syms]
    for run in range(args.runs):
        text = None
        for port in ports:
            try:
                reply = run_bench(port)
            except OSError as e:
                print(f'{port}: {e.strerror}', file=sys.stderr)
                continue
            if 'BENCH' in reply:
                text = reply
                break
        if text is None:
            sys.exit('No reply to !BENCH')
        by_fn = collections.Counter()
        callers = collections.defaultdict(collections.Counter)
        total = 0
        for line in text.splitlines():
            line = line.strip()
            if line.startswith('BENCH ') and 'us,' in line or line.startswith(('samples', 'xip')) or line.startswith('BENCH:'):
                print(line)
            m = re.fullmatch(r'([0-9a-f]{8}) ([0-9a-f]{8}) (\d+)', line)
            if m:
                n = int(m.group(3))
                fn = name_of(syms, starts, int(m.group(1), 16))
                by_fn[fn] += n
                callers[fn][name_of(syms, starts, int(m.group(2), 16) & ~1)] += n
                total += n
        if run == args.runs - 1 and total:
            for name, n in by_fn.most_common(args.top):
                print('%5.1f%%  %s' % (100.0 * n / total, name[:100]))
            for name, n in by_fn.most_common(args.callers):
                print('%s:' % name[:100])
                for caller, c in callers[name].most_common(5):
                    print('    %5.1f%%  %s' % (100.0 * c / n, caller[:90]))


if __name__ == '__main__':
    main()
