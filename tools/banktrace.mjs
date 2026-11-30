import { writeFileSync } from "fs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
const seen = new Set();
const res = await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: +(process.argv[2]||6000), maxSecs: 3000, patch: patchCommander,
  onInit: (cpu) => { cpu.debugInstruction.add(pc => { seen.add(pc | (cpu.romsel << 16)); return false; }); } });
writeFileSync(SH + "build/banktrace.json", JSON.stringify([...seen]));
console.log("done", seen.size, res.iters);
