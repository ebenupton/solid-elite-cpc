// replay inputs recorded by cpca on the BBC reference: node replay_bbc.mjs DIR ITERS
// Writes DIR/bbc.snaps and DIR/bbc.screens (as cpca's snaps.bin and screens.txt) for tools/cmpagent.py.
// PCTRACE=file: 6502 code coverage of the replay: a byte per (map, address), 18 maps x 64K (map 0: main RAM and MOS
// (&C000-&FFFF with HAZEL off), 1-15: sideways bank at &8000-&BFFF, 16: ANDY (&8000-&8FFF, ROMSEL bit 7), 17: HAZEL
// (&C000-&DFFF, ACCCON bit 3)); 1 = an instruction started there (tools/coverage.py maps it to the listing).
// The data disc: DIR/bbcdisc.ssd if there is one (a session that starts from a saved commander), else the game disc.
import { createHash } from "crypto";
import { writeFileSync, openSync, writeSync, closeSync, unlinkSync } from "fs";
import { sessionFeeder, sessionDisc, refSeed, EventMismatch } from "./bbcsess.mjs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, physRead, mapAt, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const D = process.argv[2], ITERS = +process.argv[3];
const sy = loadSyms(CAND_SYMS), rsy = loadSyms(REF_SYMS);
// MT26 (line input: a planet name after F on the chart, a commander name to save or load) reads its keys with TT217,
// through RDKEY like every other key wait, so it replays from the K events as they come: runElite's stop at MT26 (from
// when the pilot never typed) is moved out of reach. (runElite hooks name_C if there is one: both are moved)
sy.MT26_C = sy.MT26 = -1;
const seedBoot = await refSeed(runElite, REF_DISC, rsy, makePilot, patchCommander);
const F = sessionFeeder(D, physRead, sy);
// KTRACE=iter: a line per RDKEY from that iteration on (its caller, as runElite names it), as cpca's KCALLER
if (process.env.KTRACE) { const k0 = F.pilot.keys, from = +process.env.KTRACE;
    F.pilot.keys = ctx => { if (curIter >= from) console.log(`KT it=${curIter} site=${ctx.site}${ctx.waitFor ? "<" + ctx.waitFor : ""} call=${(ctx.callSite || 0).toString(16)} ev=${F.st.p} s=${cpuRef.s.toString(16)}`); return k0(ctx); }; }
// (unlinked first: tools/replay.sh's output directories hold symlinks to the session's own)
for (const f of ["bbc.snaps", "bbc.screens"]) try { unlinkSync(`${D}/${f}`); } catch (e) { }
const sn = openSync(`${D}/bbc.snaps`, "w"), hs = openSync(`${D}/bbc.screens`, "w");
const PCT = process.env.PCTRACE; const cov = PCT ? new Uint8Array(18 * 65536) : null;
let cpuRef = null, curIter = 0, res;
// An event mismatch throws out of runElite (bbcsess.mjs): the replay stops there with a "replayed" line that names it
// (bad events 1, err EVENT MISMATCH ...) and exit status 1; tools/session.sh logs it as the first divergence
try {
res = await runElite({
    disc: sessionDisc(D, CAND_DISC), syms: sy, pilot: F.pilot, iters: ITERS, maxSecs: 100000, seedBoot,
    onInit: (cpu) => { cpuRef = cpu; F.install(cpu);
        // PCPEEK=map:addr[,map:addr] (map m, A or a bank) with PCPEEKIT=first iteration and PCPEEKMEM=addr:len,...: a line
        // per visit (registers and those bytes, as the CPU sees them), as cpca's PCDUMP/PCDMEM
        // RWATCH=addr:from:to (zero page or main RAM): each CPU read and write of it in those iterations, with the PC
        if (process.env.RWATCH) {
            const [ad, fr, to] = process.env.RWATCH.split(":"), A = parseInt(ad, 16);
            const on = () => curIter >= +fr && curIter <= +to;
            cpu.debugRead.add((addr, v, off) => { if (addr === A && on()) console.log(`RW it=${curIter} R pc=${cpu.pc.toString(16)} romsel=${cpu.romsel.toString(16)} v=${(addr < 0x200 ? off : v).toString(16)}`); return false; });
            cpu.debugWrite.add((addr, v) => { if (addr === A && on()) console.log(`RW it=${curIter} W pc=${cpu.pc.toString(16)} romsel=${cpu.romsel.toString(16)} v=${v.toString(16)}`); return false; });
        }
        if (process.env.PCPEEK) {
            const at = process.env.PCPEEK.split(",").map(q => { const [mp, a] = q.split(":"); return [mp, parseInt(a, 16)]; });
            const from = +(process.env.PCPEEKIT || 0), mem = (process.env.PCPEEKMEM || "").split(",").filter(Boolean);
            cpu.debugInstruction.add(pc => {
                if (curIter < from) return false;
                for (const [mp, a] of at) if (pc === a && (mp === "m" || mapAt(cpu.romsel, pc) === (mp === "A" ? "A" : +mp))) {
                    const rt = (cpu.readmem(0x101 + ((cpu.s) & 255)) | cpu.readmem(0x101 + ((cpu.s + 1) & 255)) << 8);
                    let o = `PP it=${curIter} ${mp}:${a.toString(16)} ret=${((rt + 1) & 0xffff).toString(16)} a${cpu.a.toString(16)} x${cpu.x.toString(16)} y${cpu.y.toString(16)} c${cpu.p.c ? 1 : 0}`;
                    for (const q of mem) { const [ad, ln] = q.split(":"); o += ` [${ad}]`; for (let k = 0; k < +(ln || 1); k++) o += " " + cpu.readmem(parseInt(ad, 16) + k).toString(16).padStart(2, "0"); }
                    console.log(o);
                }
                return false; });
        }
        if (cov) cpu.debugInstruction.add(pc => {
            let m = 0;
            if (pc >= 0x8000 && pc < 0xc000) m = (pc < 0x9000 && cpu.romsel & 0x80) ? 16 : (cpu.romsel & 15);
            else if (pc >= 0xc000 && pc < 0xe000 && (cpu.acccon & 8)) m = 17;
            cov[m * 65536 + pc] = 1; return false; });
    },
    onIter: (i, s, r) => {
        curIter = i + 1;
        F.next("M");
        const b = r.snaps[r.snaps.length - 1]; writeSync(sn, b); r.snaps.length = 0;
        const m = cpuRef.ramRomOs;
        // (GSTASH bit 7: buffer 0 holds HAZEL, stashed there by a disc command, until f_b0new: not compared, as cpca)
        const h0 = m[sy.GSTASH] & 0x80 ? "stashed" : createHash("sha1").update(m.subarray(0x4000, 0x7000)).digest("hex").slice(0, 16);
        const h1 = createHash("sha1").update(m.subarray(0xc000, 0xfe00)).digest("hex").slice(0, 16);
        writeSync(hs, `${i} ${h0} ${h1}\n`);
        if (process.env.PEEK) for (const q of process.env.PEEK.split(",")) {   // PEEK=iter:map:addr:len,... (map m, A, or a bank)
            const [it, mp, ad, ln] = q.split(":");
            if (+it !== i) continue;
            const b = []; for (let k = 0; k < +ln; k++) b.push(physRead(cpuRef, mp === "m" || mp === "A" ? mp : +mp, parseInt(ad, 16) + k).toString(16).padStart(2, "0"));
            console.log("PEEK", i, mp, ad, b.join(" "));
        }
        if (process.env.ADUMP && i >= +process.env.ADUMP.split(":")[0] && i <= +(process.env.ADUMP.split(":")[1] || process.env.ADUMP.split(":")[0]))   // both buffers, as cpca's ADUMP (=it or =from:to)
            writeFileSync(`${D}/bbc.buf.${i}`, Buffer.concat([m.subarray(0x4000, 0x7000), m.subarray(0xc000, 0xfe00)]));
    },
});
} catch (e) {
    if (!(e instanceof EventMismatch)) throw e;
    res = { iters: curIter, error: e.message, iterTimes: [] };
}
closeSync(sn); closeSync(hs);
if (cov) writeFileSync(PCT, cov);
console.log("replayed", res.iters, "bad events", F.st.bad, "first bad", F.st.firstBad, "events left", F.st.ev.length - F.st.p, "err", res.error);
if (F.st.bad) process.exitCode = 1;
if (process.env.ITIMES) writeFileSync(`${D}/bbc.itimes`, res.iterTimes.map((t, i) => `${i} ${t.toFixed(3)}`).join("\n") + "\n");
