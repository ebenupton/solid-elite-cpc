const H = "/Users/ebenupton/elite_cpc/solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const sy = loadSyms(CAND_SYMS);
let n=0,cnt=0; const log=[];
await runElite({ disc: CAND_DISC, syms: sy, pilot: makePilot(), iters: 1, maxSecs: 100, patch: patchCommander,
 onIter:(i,s,r)=>{},
 onInit:(cpu)=>{ const m=cpu.ramRomOs; cpu.debugInstruction.add(pc=>{ n++;
   if(pc===0x2be6||pc===0x2b1c||pc===0x2be7||pc===sy.IRQ1){ if(n>90000&&n<105000){ const st=[]; for(let k=1;k<7;k++) st.push(m[0x100+((cpu.s+k)&255)].toString(16)); log.push(`${n} pc ${pc.toString(16)} a ${cpu.a.toString(16)} x ${cpu.x.toString(16)} y ${cpu.y.toString(16)} s ${cpu.s.toString(16)} stk ${st}`);} }
   if(n===105000){console.log(log.join('\n'));process.exit(0);} return false; }); } });
