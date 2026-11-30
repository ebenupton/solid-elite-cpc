// instruction trace of the BBC replaying an agent session: node sesstrace.mjs SESSIONDIR OUT.bin MAXINSTR START
// As reftrace2.mjs (OUT.bin + OUT.bin.w for cpce/cpca CMP=, from iteration START), with the inputs of replay_bbc.mjs.
// CPC side: tools/sessat.sh (cpca REPLAY + CMP from START)
import { openSync, writeSync, closeSync, readFileSync } from "fs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const D = process.argv[2], OUT = process.argv[3], MAX = +process.argv[4], START = +process.argv[5];
const sy = loadSyms(CAND_SYMS), rsy = loadSyms(REF_SYMS);
sy.MT26_C = sy.MT26 = -1;
const ref = await runElite({ disc: REF_DISC, syms: rsy, pilot: makePilot(), iters: 1, maxSecs: 200, patch: patchCommander });
const seedBoot = (cregions, written, rb) => {
    const out = []; let o = 0;
    for (const [ra, n, name] of ref.regions) {
        const c = cregions.find(r => r[2] === name);
        if (c && c[1] === n) for (let i = 0; i < n; i++) if (!written.has(c[0] + i) && rb(c[0] + i) !== ref.init[o + i]) out.push([c[0] + i, [ref.init[o + i]]]);
        o += n;
    }
    return out;
};
const ev = readFileSync(`${D}/events.txt`, "latin1").split("\n").filter(l => l && l[0] !== "#");
let p = 0, bad = 0;
const next = want => { const l = ev[p]; if (!l || l[0] !== want) { if (bad++ < 5) console.log("EVENT MISMATCH want", want, "got", l, "at", p); return null; } p++; return l; };
const pilot = {
    keys() { const l = next("K"); return l ? l.split(" ").slice(1).filter(Boolean).map(x => parseInt(x, 16)) : []; },
    dks(ctx) { const l = next("D"); return l ? l.split(" ")[2] === "1" : false; },
};
const fd = openSync(OUT, "w");
const BUF = 1 << 22; const buf = new Uint8Array(BUF); let bp = 0, n = 0, inirq = false, on = false, done = false, iter = 0;
const flush = () => { writeSync(fd, buf, 0, bp); bp = 0; };
const fw = openSync(OUT + ".w", "w"); const wb = new Uint8Array(1 << 22); let wp = 0;
const wflush = () => { writeSync(fw, wb, 0, wp); wp = 0; };
const res = await runElite({
    disc: CAND_DISC, syms: sy, pilot, iters: 1000000, maxSecs: 100000, seedBoot,
    onIter: (i, s, r) => { next("M"); r.snaps.length = 0; r.iterTimes.length = 0; iter = i; if (i === START) on = true; if (done) throw new Error("done"); },
    onInit: (cpu) => {
        const joy = pc => {
            if ((pc === 0xA544 || pc === 0xA54E) && (cpu.romsel & 15) === 4) {
                const l = next("J");
                if (l) { const [, c, v] = l.split(" "); cpu.ramRomOs[0xCA7 + (+c)] = parseInt(v, 16); }
            }
            return false; };
        cpu.debugInstruction.add(joy);
        const ex = cpu.execute.bind(cpu);
        cpu.execute = n => { joy(cpu.pc); return ex(n); };
        cpu.debugWrite.add((a, v) => {
            if (inirq || !on || done) return false;
            if (a >= 0x4000 ? (a >= 0x8000 || (a >= 0x7000 && !(cpu.acccon & 4))) : a >= 0x1f13) return false;
            if ((a >= 0x100 && a < 0x400) || (a >= 0xd00 && a < 0xe00) || (a >= 0xc2 && a <= 0xd4)) return false;
            wb[wp++] = a & 255; wb[wp++] = a >> 8; wb[wp++] = v;
            if (wp >= (1 << 22) - 8) wflush();
            return false;
        });
        cpu.debugInstruction.add(pc => {
            if (pc === sy.IRQ1) inirq = true;
            if (!on || inirq || pc >= 0xe000 || (pc >= 0xc000 && !(cpu.acccon & 8))) { if (inirq && cpu.readmem(pc) === 0x40) inirq = false; return false; }
            if (done) return false;
            buf[bp++] = pc & 255; buf[bp++] = pc >> 8; buf[bp++] = cpu.a; buf[bp++] = cpu.x; buf[bp++] = cpu.y; buf[bp++] = cpu.p.asByte ? cpu.p.asByte() : 0;
            if (bp >= BUF - 8) flush();
            if (++n >= MAX) { done = true; flush(); closeSync(fd); wflush(); closeSync(fw); console.log("trace done", n, iter); process.exit(0); }
            return false;
        });
    },
}).catch(e => console.log(e.message));
