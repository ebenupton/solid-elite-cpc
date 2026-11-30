const H = "/Users/ebenupton/elite_cpc/solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
let n=0;
await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: 3, maxSecs: 100, patch: patchCommander,
 onInit:(cpu)=>{ console.log('init',cpu.ramRomOs[0x2e2e].toString(16)); cpu.debugWrite.add((a,v)=>{ if(a>=0x2c00&&a<0x2f00&&n++<20) console.log('W',a.toString(16),v.toString(16),'pc',cpu.pc.toString(16),'romsel',cpu.romsel.toString(16)); return false; });
   cpu.debugInstruction.add(pc=>{ if(pc===0x2bbc&&cpu.y===6&&cpu.a===0x60&&n<25){ n++; console.log('read60 P',cpu.ramRomOs[12].toString(16),cpu.ramRomOs[13].toString(16),'mem',cpu.ramRomOs[0x2e2e].toString(16),'acc',cpu.acccon.toString(16)); } return false; }); } });
