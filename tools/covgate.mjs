// 6502 coverage of the gate's BBC run (the scripted pilot, as ref/gate): node covgate.mjs OUT [ITERS]
// OUT in replay_bbc.mjs's PCTRACE format (18 maps x 64K bytes; tools/coverage.py add-bbc OUT gate)
import { writeFileSync } from "fs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
const cov = new Uint8Array(18 * 65536);
const res = await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: +(process.argv[3] || 10000), maxSecs: 100000, patch: patchCommander,
    onIter: (i, s, r) => { r.snaps.length = 0; },
    onInit: (cpu) => { cpu.debugInstruction.add(pc => {
        let m = 0;
        if (pc >= 0x8000 && pc < 0xc000) m = (pc < 0x9000 && cpu.romsel & 0x80) ? 16 : (cpu.romsel & 15);
        else if (pc >= 0xc000 && pc < 0xe000 && (cpu.acccon & 8)) m = 17;
        cov[m * 65536 + pc] = 1; return false; }); } });
writeFileSync(process.argv[2], cov);
console.log("done", res.iters, res.error);
