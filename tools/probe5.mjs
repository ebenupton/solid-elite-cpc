// log BBC writes to an address in bank: node probe5.mjs ADDRhex ROMSELmatch fromIter toIter
const H = "/Users/ebenupton/elite_cpc/solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
const A=parseInt(process.argv[2],16), B=parseInt(process.argv[3],16), F=+process.argv[4], T=+process.argv[5];
let it=0;
await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: T+1, maxSecs: 300, patch: patchCommander,
 onIter:(i)=>{it=i;},
 onInit:(cpu)=>{ cpu.debugWrite.add((a,v)=>{ if(a===A&&it>=F&&(cpu.romsel&15)===B) console.log('it',it,'W',a.toString(16),v.toString(16),'pc',cpu.pc.toString(16)); return false; }); } });
