// Liveness masks of the compared state, from the BBC reference run:
//   node livemask.mjs gate OUT [ITERS]          the gate's run (as tools/reftrace.mjs recorded ref/gate)
//   node livemask.mjs session DIR OUT           an agent session's BBC replay (as tools/replay_bbc.mjs: DIR/events.txt)
// Regenerate both (about 30 minutes each, run in parallel):
//   tools/livemask.sh
// For each compared byte (the regions of build/out/regions.txt, in snapshot order: ZP, K%, WP, UP, NA%, SOUND) at each
// MLOOP snapshot: DEAD if the next access to that byte after the snapshot, by any code (main loop, IRQ, NMI, MOS), is
// a write; live if it is a read (any read the 65C12 core makes: operand, indexed, indirect, RMW, stack pull, the
// dummy reads of page crossings and RMW, opcode/operand fetches), and live if it is never accessed again before the run
// stops. Writes and reads that the harness makes itself through ramRomOs (key logger injection, NOISE's SOPR, LL5's Q,
// the commander patch, the pilot's observations) are not CPU accesses and are ignored: ignoring a write can only turn
// "dead" into "live" (the next CPU access decides), and the harness reads only what it wrote itself.
// Accesses are tracked by physical address (jsbeeb's ramRomOs index: &3000-&7FFF with ACCCON X set is shadow RAM, not
// the compared main RAM).
// OUT: ITERS masks of ceil(N/8) bytes, N the snapshot length; byte o>>3, bit o&7 (LSB first) set = dead.
// Each snapshot is checked against the reference snapshots (ref/gate/snaps.bin or DIR/bbc.snaps): the masks belong to
// that exact run or the tool fails.
import { readFileSync, writeFileSync, statSync } from "fs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, regionsFor, loadSyms, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const MODE = process.argv[2];
if (MODE !== "gate" && MODE !== "session") { console.log("usage: livemask.mjs gate OUT [ITERS] | session DIR OUT"); process.exit(1); }
const D = MODE === "session" ? process.argv[3] : null;
const OUT = MODE === "session" ? process.argv[4] : process.argv[3];
const REFSNAPS = MODE === "session" ? `${D}/bbc.snaps` : SH + "ref/gate/snaps.bin";
const refSnaps = readFileSync(REFSNAPS);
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
const regions = regionsFor(sy);   // (the candidate's: checked against the run's below)
const N = regions.reduce((s, r) => s + r[1], 0), STRIDE = (N + 7) >> 3;
const NREF = Math.floor(refSnaps.length / N);
const ITERS = MODE === "gate" ? +(process.argv[4] || 10000) : NREF;
// run a couple of iterations past the last mask so that the last ones see what follows them
const RUN = ITERS + 2;

// event replay (session mode), as replay_bbc.mjs
let ev = [], p = 0, bad = 0;
const next = want => { const l = ev[p]; if (!l || l[0] !== want) { if (bad++ < 5 && p < ev.length) console.log("EVENT MISMATCH want", want, "got", l, "at", p); return null; } p++; return l; };
let pilot, patch;
if (MODE === "session") {
    sy.MT26_C = sy.MT26 = -1;
    ev = readFileSync(`${D}/events.txt`, "latin1").split("\n").filter(l => l && l[0] !== "#");
    pilot = {
        keys() { const l = next("K"); return l ? l.split(" ").slice(1).filter(Boolean).map(x => parseInt(x, 16)) : []; },
        dks() { const l = next("D"); return l ? l.split(" ")[2] === "1" : false; },
    };
} else { pilot = makePilot(); patch = patchCommander; }

// physical address -> snapshot offset
const idx = new Int32Array(0x10000).fill(-1);
{ let o = 0; for (const [a, n] of regions) { for (let i = 0; i < n; i++) idx[a + i] = o + i; o += n; } }
const pend = new Int32Array(N).fill(-1);       // first snapshot not yet resolved (-1: none pending)
const dead = new Uint8Array(RUN * STRIDE);
let nsnap = 0, mism = 0, firstMism = -1, nreads = 0, nwrites = 0;
const resolve = (o, isWrite) => {
    const f = pend[o];
    if (f < 0) return;
    pend[o] = -1;
    if (isWrite) { const b = o >> 3, m = 1 << (o & 7); for (let k = f; k < nsnap; k++) dead[k * STRIDE + b] |= m; }
};
let cpuRef = null;
const res = await runElite({
    disc: CAND_DISC, syms: sy, pilot, iters: RUN, maxSecs: 100000, seedBoot, patch,
    onInit: (cpu) => {
        cpuRef = cpu;
        cpu.debugRead.add((addr, v, off) => {
            // readmem passes (addr, value, memLook offset); readmemZpStack passes (addr, 0, value): pages 0-1 are never
            // remapped, so their physical address is addr
            const ph = addr < 0x200 ? addr : addr + off;
            if (ph < 0 || ph >= 0x10000) return false;
            const o = idx[ph];
            if (o >= 0 && pend[o] >= 0) { nreads++; resolve(o, false); }
            return false;
        });
        cpu.debugWrite.add((addr, v) => {
            let ph;
            if (addr < 0x200) ph = addr;
            else { const st = cpu.memStatOffset + (addr >>> 8); if (cpu.memStat[st] !== 1) return false; ph = cpu.memLook[st] + addr; }
            if (ph < 0 || ph >= 0x10000) return false;
            const o = idx[ph];
            if (o >= 0 && pend[o] >= 0) { nwrites++; resolve(o, true); }
            return false;
        });
        if (MODE === "session") {
            const joy = pc => {
                if ((pc === 0xA544 || pc === 0xA54E) && (cpu.romsel & 15) === 4) {
                    const l = next("J");
                    if (l) { const [, c, v] = l.split(" "); cpu.ramRomOs[0xCA7 + (+c)] = parseInt(v, 16); }
                }
                return false; };
            cpu.debugInstruction.add(joy);
            const ex = cpu.execute.bind(cpu);
            cpu.execute = n => { joy(cpu.pc); return ex(n); };
        }
    },
    onIter: (i, s, r) => {
        if (MODE === "session") next("M");
        const b = r.snaps[r.snaps.length - 1]; r.snaps.length = 0; r.iterTimes.length = 0;
        if (i < NREF) {
            const rb = refSnaps.subarray(i * N, (i + 1) * N);
            for (let k = 0; k < N; k++) if (b[k] !== rb[k]) { if (firstMism < 0) { firstMism = i; console.log("SNAPSHOT MISMATCH iter", i, "offset", k, b[k], rb[k]); } mism++; break; }
        }
        for (let o = 0; o < N; o++) if (pend[o] < 0) pend[o] = nsnap;
        nsnap++;
        if (i % 1000 === 0) console.log("iter", i, "reads", nreads, "writes", nwrites);
    },
});
if (JSON.stringify(res.regions) !== JSON.stringify(regions)) { console.log("REGIONS DIFFER", JSON.stringify(res.regions)); process.exit(1); }
// whatever is still pending was never accessed again: live
const n = Math.min(ITERS, nsnap);
writeFileSync(OUT, dead.subarray(0, n * STRIDE));
let tot = 0; for (let k = 0; k < n * STRIDE; k++) { let x = dead[k]; while (x) { tot += x & 1; x >>= 1; } }
console.log(`masks ${n} x ${N} bytes -> ${OUT}; dead per iter ${(tot / n).toFixed(1)}; snapshot mismatches ${mism} (first ${firstMism}); ` +
    `ran ${res.iters} err ${res.error}; bad events ${bad}`);
if (mism || n < ITERS) { console.log("LIVEMASK FAIL"); process.exit(1); }
console.log("LIVEMASK OK");
