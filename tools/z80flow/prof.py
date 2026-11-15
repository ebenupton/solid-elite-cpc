"""prof -- execution counts and measured costs from the harness's profiles.

    PROF=build/prof.bin PROFCNT=build/profcnt.bin ./emu/cpce   (tools/z80flow/profile.sh does it)

prof.bin    uint32[8][65536]: emulated ticks (4 MHz T-states) by the PC of the last opcode fetch
profcnt.bin uint32[8][65536]: M1 opcode fetches per PC (a prefixed instruction counts once at each
            prefix/opcode byte; LDIR etc. count each repetition)
Index: segment (gate array page, (cfg>>3)&7) for PC >= &C000, else 0.

Per instruction: count = fetches at its first byte; ticks = the ticks of all its bytes; measured
NOPs = ticks / 4 / count (an interrupt's acknowledge cycles land on the interrupted instruction).
Per iteration: divided by the number of main-loop iterations the run made (the gate: 10000).
"""
import array, os, re


class Prof:
    def __init__(self, P, cnt_path=None, tick_path=None, log_path=None):
        out = P.root + 'build/'
        cnt_path = cnt_path or out + 'profcnt.bin'
        tick_path = tick_path or out + 'prof.bin'
        log_path = log_path or out + 'prof.log'
        self.ok = os.path.exists(cnt_path)
        self.iters = 10000
        self.flight = None
        if os.path.exists(log_path):
            t = open(log_path, errors='replace').read()
            m = re.search(r'STOP iter (\d+)', t)
            if m:
                self.iters = int(m[1])
            m = re.search(r'flight: (\d+) iters, (\d+) NOPs/iter', t)
            if m:
                self.flight = (int(m[1]), int(m[2]))
        self.cnt = array.array('I'); self.tck = array.array('I')
        if self.ok:
            self.cnt.frombytes(open(cnt_path, 'rb').read())
            if os.path.exists(tick_path):
                self.tck.frombytes(open(tick_path, 'rb').read())
        self.P = P
        self.count = {}; self.ticks = {}
        for i in P.order:
            sg = i.space if i.addr >= 0xC000 else 0
            if sg < 0:
                sg = 0
            base = sg * 65536
            c = self.cnt[base + i.addr] if self.ok else 0
            t = sum(self.tck[base + ((i.addr + o) & 0xFFFF)] for o in range(i.n)) if len(self.tck) else 0
            self.count[i.key] = c
            self.ticks[i.key] = t
        self.total_ticks = sum(self.tck) if len(self.tck) else 0

    def per_iter(self, i):
        return self.count.get(i.key, 0) / self.iters

    def measured(self, i):
        c = self.count.get(i.key, 0)
        return self.ticks.get(i.key, 0) / 4 / c if c else None

    def nops_iter(self, i):
        """NOPs per iteration spent in i: count x static cost; a conditional instruction (two costs)
        uses its measured ticks, which hold the real taken / not-taken mix"""
        if i.cost_t is not None:
            t = self.ticks.get(i.key, 0)
            if t:
                return t / 4 / self.iters
        return self.per_iter(i) * i.cost

    def taken_frac(self, i):
        """estimated fraction of executions of a conditional instruction that took the long path"""
        if i.cost_t is None or not self.count.get(i.key):
            return None
        m = self.measured(i)
        lo, hi = i.cost, i.cost_t
        f = (m - lo) / (hi - lo) if hi != lo else None
        return None if f is None else min(1.0, max(0.0, f))
