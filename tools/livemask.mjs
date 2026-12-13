// Liveness masks of the compared state, from the BBC reference run:
//   node livemask.mjs gate OUT [ITERS]          the gate's run (as tools/reftrace.mjs recorded ref/gate)
//   node livemask.mjs session DIR OUT           an agent session's BBC replay (as tools/replay_bbc.mjs: DIR/events.txt)
// Regenerate both (about 30 minutes each, run in parallel):
//   tools/livemask.sh
// For each compared byte (the regions of build/out/regions.txt, in snapshot order: ZP, K%, WP, UP, NA%, SOUND) at each
// MLOOP snapshot: DEAD if the next access to that byte after the snapshot, by any code (main loop, IRQ, NMI, MOS), is
// a write; live if it is a read (any read the 65C12 core makes: operand, indexed, indirect, RMW, stack pull, the
// dummy reads of page crossings and RMW, opcode/operand fetches), and dead if it is never accessed again before the run
// stops. Writes and reads that the harness makes itself through ramRomOs (key logger injection, NOISE's SOPR, LL5's Q,
// the commander patch, the pilot's observations) are not CPU accesses and are ignored: ignoring a write can only turn
// "dead" into "live" (the next CPU access decides), and the harness reads only what it wrote itself.
// Accesses are tracked by physical address (jsbeeb's ramRomOs index: &3000-&7FFF with ACCCON X set is shadow RAM, not
// the compared main RAM).
// OUT: ITERS masks of ceil(N/8) bytes, N the snapshot length; byte o>>3, bit o&7 (LSB first) set = dead.
// Each snapshot is checked against the reference snapshots (ref/gate/snaps.bin or DIR/bbc.snaps): the masks belong to
// that exact run or the tool fails.
import { readFileSync, writeFileSync, statSync } from "fs";
import { sessionFeeder, sessionDisc, EventMismatch } from "./bbcsess.mjs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, regionsFor, loadSyms, physRead, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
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

// event replay (session mode), as replay_bbc.mjs (tools/bbcsess.mjs)
let pilot, patch, F = null;
if (MODE === "session") {
    sy.MT26_C = sy.MT26 = -1;
    F = sessionFeeder(D, physRead, sy); pilot = F.pilot;
} else { pilot = makePilot(); patch = patchCommander; }
const next = w => F ? F.next(w) : null;

// physical address -> snapshot offset
const idx = new Int32Array(0x10000).fill(-1);
{ let o = 0; for (const [a, n] of regions) { for (let i = 0; i < n; i++) idx[a + i] = o + i; o += n; } }
const pend = new Int32Array(N).fill(-1);       // first snapshot not yet resolved (-1: none pending)
const dead = new Uint8Array(RUN * STRIDE);
const LMDBG = process.env.LMDBG === undefined ? -1 : +process.env.LMDBG;
let nsnap = 0, mism = 0, firstMism = -1, nreads = 0, nwrites = 0;
const resolve = (o, isWrite) => {
    const f = pend[o];
    if (f < 0) return;
    pend[o] = -1;
    if (LMDBG === o) console.log(`LMDBG ${isWrite ? "W" : "R"} snaps ${f}..${nsnap - 1} pc ${cpuRef.pc.toString(16)} romsel ${cpuRef.romsel.toString(16)}`);   // LMDBG=offset: how that byte's snapshots resolve
    if (isWrite) { const b = o >> 3, m = 1 << (o & 7); for (let k = f; k < nsnap; k++) dead[k * STRIDE + b] |= m; }
};
let cpuRef = null, res;
// (an event mismatch stops the run: the masks up to there are written, and LIVEMASK FAIL)
try {
res = await runElite({
    disc: MODE === "session" ? sessionDisc(D, CAND_DISC) : CAND_DISC, syms: sy, pilot, iters: RUN, maxSecs: 100000, seedBoot, patch,
    onInit: (cpu) => {
        cpuRef = cpu;
        // getzp (cold pass) swaps zero page &90-&EF with a stash in shadow RAM around each disc command, and swaps it
        // back after: its reads and writes are copies, not uses, and between the two swaps zero page holds the
        // stash (the MOS's and DFS's), not the game's bytes. So from the first swap's entry to the second's RTS,
        // accesses to &90-&EF are not the game's: they are ignored (a pending byte is decided by the next access
        // after the swap back; were the swaps ever unpaired, the bytes stay pending, i.e. live: safe)
        let gzRts = -1, gzIn = false, gzN = 0;
        if (sy.getzp_C !== undefined) for (let a = sy.getzp_C; a < sy.getzp_C + 48; a++) if (physRead(cpu, 7, a) === 0x60) { gzRts = a; break; }
        if (gzRts >= 0) cpu.debugInstruction.add(pc => {
            if ((cpu.romsel & 15) !== 7) return false;
            if (pc === sy.getzp_C) { gzIn = true; gzN++; }
            else if (pc === gzRts && gzIn) gzIn = false;
            return false; });
        // The frame (F_FRAME in bank 6, from ff1 to the end of its restore) keeps the zero page the rasteriser uses
        // (&06-&27) and its own (&D2-&E1 but LSX, which it does not put back) in f_zsv, draws with them as scratch,
        // and puts them back: copies and the renderer's own bytes, not the game's uses. Ignored likewise, from ff1
        // to the instruction after the restore's last STA &27 (found in bank 6 after ff_stars9)
        let frEnd = -1, frIn = false;
        if (sy.ff1 !== undefined && sy.ff_stars9 !== undefined) for (let a = sy.ff_stars9; a < sy.ff_stars9 + 400; a++)
            if (physRead(cpu, 6, a) === 0x85 && physRead(cpu, 6, a + 1) === 0x27) { frEnd = a + 2; break; }
        // The window opens at F_FRAME's BEQ ff1 when taken, or at any instruction of the keep chain (LDA z : STA f_zsv
        // pairs from ff1): jsbeeb sometimes calls no instruction hook for ff1 itself (an interrupt taken there), and a
        // window that never opened left that frame's copies counted as uses (s00017: K4 live for 395 iterations)
        let ffEnd = sy.ff1 ?? -1;
        if (ffEnd >= 0) while (physRead(cpu, 6, ffEnd) === 0xa5 && physRead(cpu, 6, ffEnd + 2) === 0x8d) ffEnd += 5;
        const ffBeq = sy.ff1 !== undefined && physRead(cpu, 6, sy.ff1 - 2) === 0xf0 ? sy.ff1 - 2 : -1;
        // It closes at the restore's end or at any instruction of the straight-line tail after it, up to f_reset: jsbeeb
        // sometimes calls no hook for the first one (an execute() slice starting there), and a window left open hid the
        // game's own uses of &D2-&E1 until the next frame's end (cov mn2: TT18's read of QQ8 &DF at the hyperspace's end
        // went unseen, QQ8 dead for 3000 iterations, a POISON failure at 6457)
        const frTail = sy.f_reset !== undefined && sy.f_reset > frEnd && sy.f_reset < frEnd + 64 ? sy.f_reset : frEnd;
        if (frEnd >= 0) cpu.debugInstruction.add(pc => {
            if ((cpu.romsel & 15) !== 6 || pc < 0x8000 || pc >= 0xc000) return false;
            if ((pc >= sy.ff1 && pc < ffEnd) || (pc === ffBeq && cpu.p.z)) frIn = true; else if (pc >= frEnd && pc <= frTail) frIn = false;
            return false; });
        const lsx = sy.LSX ?? 0xd4;
        const gz = ph => ((gzIn || (gzN & 1)) && ph >= 0x90 && ph < 0xf0) ||
            (frIn && ((ph >= 0x06 && ph <= 0x27) || (ph >= 0xd2 && ph <= 0xe1 && ph !== lsx)));
        cpu.debugRead.add((addr, v, off) => {
            // readmem passes (addr, value, memLook offset); readmemZpStack passes (addr, 0, value): pages 0-1 are never
            // remapped, so their physical address is addr
            const ph = addr < 0x200 ? addr : addr + off;
            if (ph < 0 || ph >= 0x10000 || gz(ph)) return false;
            const o = idx[ph];
            if (o >= 0 && pend[o] >= 0) { nreads++; resolve(o, false); }
            return false;
        });
        cpu.debugWrite.add((addr, v) => {
            let ph;
            if (addr < 0x200) ph = addr;
            else { const st = cpu.memStatOffset + (addr >>> 8); if (cpu.memStat[st] !== 1) return false; ph = cpu.memLook[st] + addr; }
            if (ph < 0 || ph >= 0x10000 || gz(ph)) return false;
            const o = idx[ph];
            if (o >= 0 && pend[o] >= 0) { nwrites++; resolve(o, true); }
            return false;
        });
        if (MODE === "session") F.install(cpu);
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
} catch (e) {
    if (!(e instanceof EventMismatch)) throw e;
    res = { iters: nsnap, error: e.message, regions };
}
if (JSON.stringify(res.regions) !== JSON.stringify(regions)) { console.log("REGIONS DIFFER", JSON.stringify(res.regions)); process.exit(1); }
// whatever is still pending was never accessed again before the run stopped: dead (nothing the session
// observes reads it; such bytes made sessions that end docked, or in another mode, fail for thousands of
// iterations on scratch the BBC never touches again: LSX &D4, XX &3C-&3F, widget &97. TAILSKIP is no longer needed)
const n = Math.min(ITERS, nsnap);
for (let o = 0; o < N; o++) if (pend[o] >= 0) { const b = o >> 3, m = 1 << (o & 7); for (let k = pend[o]; k < nsnap; k++) dead[k * STRIDE + b] |= m; }
writeFileSync(OUT, dead.subarray(0, n * STRIDE));
let tot = 0; for (let k = 0; k < n * STRIDE; k++) { let x = dead[k]; while (x) { tot += x & 1; x >>= 1; } }
console.log(`masks ${n} x ${N} bytes -> ${OUT}; dead per iter ${(tot / n).toFixed(1)}; snapshot mismatches ${mism} (first ${firstMism}); ` +
    `ran ${res.iters} err ${res.error}; bad events ${F ? F.st.bad : 0}`);
if (mism || n < ITERS || (F && F.st.bad)) { console.log("LIVEMASK FAIL"); process.exit(1); }
console.log("LIVEMASK OK");
