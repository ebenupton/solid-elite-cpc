const H = "/Users/ebenupton/elite_cpc/solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
let n=0;
await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: 30, maxSecs: 100, patch: patchCommander,
 onInit:(cpu)=>{ cpu.debugInstruction.add(pc=>{ if(pc===0x2b19&&cpu.a===0x74&&n<8){ n++; console.log('CHPR t: x',cpu.x,'y',cpu.y,'P',cpu.ramRomOs[12],cpu.ramRomOs[13],'mem',cpu.ramRomOs[0x2ea6].toString(16),'QQ17',cpu.ramRomOs[0x13]); } 
   if(pc===0x2bbc&&cpu.y===6&&cpu.a===0&&cpu.ramRomOs[12]==0xa0&&n<14){ n++; console.log('zero t row: P',cpu.ramRomOs[12].toString(16),cpu.ramRomOs[13].toString(16),'mem',cpu.ramRomOs[0x2ea6].toString(16),'sc',cpu.ramRomOs[10].toString(16),cpu.ramRomOs[11].toString(16)); }
   return false; }); } });
