const H = "/Users/ebenupton/elite_cpc/solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
let n=0,it=0;
await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: 64, maxSecs: 100, patch: patchCommander,
 onIter:(i)=>{it=i;},
 onInit:(cpu)=>{ cpu.debugInstruction.add(pc=>{ 
   if(it>=60){ const x=cpu.readmem(pc);
    if(pc===0x843a&&n<10){ n++; console.log('it',it,'LOIN acc',cpu.acccon.toString(16),'SC',cpu.ramRomOs[10].toString(16),cpu.ramRomOs[11].toString(16),'y',cpu.y); }
    if((x===0x0c||x===0x1c)&&cpu.readmem(pc+1)===0x34&&cpu.readmem(pc+2)===0xfe) console.log('it',it,x==0x0c?'TSB':'TRB',pc.toString(16),'a',cpu.a.toString(16),'acc',cpu.acccon.toString(16));
   } return false; }); } });
