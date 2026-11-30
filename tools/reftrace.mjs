// Record the BBC reference: run from 6-harness dir.  node reftrace.mjs OUTDIR ITERS
import { createHash } from "crypto";
import { writeFileSync, mkdirSync, openSync, writeSync, closeSync } from "fs";
const H = process.env.HARNESS || (process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/") + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, excludeSet, TIMING_EXCLUDE, RELOC_EXCLUDE, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const OUT = process.argv[2], ITERS = +(process.argv[3] || 10000);
mkdirSync(OUT, { recursive: true });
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
// events: one line each.  K <keys hex..> | D <key> <down> | P (commander patch)
const ev = openSync(`${OUT}/events.txt`, "w"), sn = openSync(`${OUT}/snaps.bin`, "w"), hs = openSync(`${OUT}/screens.txt`, "w");
const base = makePilot();
const pilot = {
    keys(ctx) { const k = base.keys(ctx) || []; writeSync(ev, "K " + k.map(x => x.toString(16)).join(" ") + "\n"); return k; },
    dks(ctx) { const d = base.dks ? base.dks(ctx) : false; writeSync(ev, `D ${ctx.key.toString(16)} ${d ? 1 : 0}\n`); return d; },
    observe(ctx) { if (base.observe) base.observe(ctx); },
};
for (const k of Object.keys(base)) if (!(k in pilot)) pilot[k] = base[k];
let cpuRef = null;
const dumpAll = (cpu, name) => {
    const m = cpu.ramRomOs;
    writeFileSync(`${OUT}/${name}.main`, m.subarray(0, 0x8000));
    writeFileSync(`${OUT}/${name}.andy`, m.subarray(0x8000, 0x9000));
    writeFileSync(`${OUT}/${name}.hazel`, m.subarray(0x9000, 0xb000));
    writeFileSync(`${OUT}/${name}.shadow`, m.subarray(0xb000, 0x10000));
    for (const b of [4, 5, 6, 7]) writeFileSync(`${OUT}/${name}.b${b}`, m.subarray(cpu.romOffset + b * 16384, cpu.romOffset + (b + 1) * 16384));
    writeFileSync(`${OUT}/${name}.regs.json`, JSON.stringify({ a: cpu.a, x: cpu.x, y: cpu.y, s: cpu.s, pc: cpu.pc, romsel: cpu.romsel, acccon: cpu.acccon }));
};
const res = await runElite({
    disc: CAND_DISC, syms: sy, pilot, iters: ITERS, maxSecs: 3000, seedBoot,
    patch: o => { writeSync(ev, "P\n"); patchCommander(o); },
    onInit: (cpu) => { cpuRef = cpu; dumpAll(cpu, "init"); },
    onIter: (i, s, r) => {
        const b = r.snaps[r.snaps.length - 1]; writeSync(sn, b); r.snaps.length = 0; 
        writeSync(ev, `M ${i}\n`);
        const m = cpuRef.ramRomOs;
        const h0 = createHash("sha1").update(m.subarray(0x4000, 0x7000)).digest("hex").slice(0, 16);
        const h1 = createHash("sha1").update(m.subarray(0xc000, 0xfe00)).digest("hex").slice(0, 16);
        writeSync(hs, `${i} ${h0} ${h1} ${cpuRef.acccon.toString(16)}\n`);
        if (i % 500 === 0 && process.env.DUMPS) dumpAll(cpuRef, `it${i}`);
        if (process.env.DUMPIT && process.env.DUMPIT.split(",").includes(String(i))) { dumpAll(cpuRef, `it${i}`); if (process.env.DUMPSTOP && i >= +process.env.DUMPSTOP) process.exit(0); }
    },
});
closeSync(ev); closeSync(sn); closeSync(hs);
writeFileSync(`${OUT}/regions.json`, JSON.stringify(res.regions));
writeFileSync(`${OUT}/excl.json`, JSON.stringify([...excludeSet(sy, [TIMING_EXCLUDE, RELOC_EXCLUDE]).keys()]));
writeFileSync(`${OUT}/summary.json`, JSON.stringify({ iters: res.iters, tt100: res.tt100, emu: res.emuSecs, err: res.error, events: res.events.slice(0, 50), keyLogLen: res.keyLog.length, seeded: (res.seeded || []).length }));
console.log("done", res.iters, res.emuSecs, res.error);
