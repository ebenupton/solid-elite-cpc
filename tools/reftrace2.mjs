// instruction trace of the BBC reference: node reftrace2.mjs OUT.bin MAXINSTR [startIter]
import { openSync, writeSync, closeSync } from "fs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const OUT = process.argv[2], MAX = +process.argv[3], START = +(process.argv[4] || -1);
const sy = loadSyms(CAND_SYMS), rsy = loadSyms(REF_SYMS);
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
const fd = openSync(OUT, "w");
const BUF = 1 << 22; const buf = new Uint8Array(BUF); let bp = 0, n = 0, inirq = false, on = START < 0, done = false, iter = 0;
const flush = () => { writeSync(fd, buf, 0, bp); bp = 0; };
const fw = openSync(OUT + ".w", "w"); const wb = new Uint8Array(1 << 22); let wp = 0;
const wflush = () => { writeSync(fw, wb, 0, wp); wp = 0; };
const res = await runElite({
    disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: 1000000, maxSecs: 3000, seedBoot, patch: patchCommander,
    onIter: (i, s, r) => { r.snaps.length = 0; r.iterTimes.length = 0; iter = i; if (START >= 0 && i === START) on = true; if (done) throw new Error("done"); },
    onInit: (cpu) => {
        cpu.debugWrite.add((a, v) => {
            if (inirq || !on || done) return false;
            if (!process.env.ALLW && (a >= 0x4000 ? (a >= 0x8000 || (a >= 0x7000 && !(cpu.acccon & 4))) : a >= 0x1f1e)) return false;
            if ((a >= 0x100 && a < 0x400) || (a >= 0xd00 && a < 0xe00) || (a >= 0xc2 && a <= 0xd4)) return false;
            wb[wp++] = a & 255; wb[wp++] = a >> 8; wb[wp++] = v;
            if (wp >= (1 << 22) - 8) wflush();
            return false;
        });
        cpu.debugInstruction.add(pc => {
            if (pc === sy.IRQ1) inirq = true;
            const op = cpu.ramRomOs; 
            if (!on || inirq || pc >= 0xe000 || (pc >= 0xc000 && !(cpu.acccon & 8))) { if (inirq && cpu.readmem(pc) === 0x40) inirq = false; return false; }
            if (done) return false;
            buf[bp++] = pc & 255; buf[bp++] = pc >> 8; buf[bp++] = cpu.a; buf[bp++] = cpu.x; buf[bp++] = cpu.y; buf[bp++] = cpu.p.asByte ? cpu.p.asByte() : 0;
            if (bp >= BUF - 8) flush();
            if (++n >= MAX) { done = true; flush(); closeSync(fd); wflush(); closeSync(fw); console.log("trace done", n, iter); process.exit(0); }
            return false;
        });
    },
}).catch(e => console.log(e.message));
