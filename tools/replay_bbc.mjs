// replay inputs recorded by cpca on the BBC reference: node replay_bbc.mjs DIR ITERS
import { createHash } from "crypto";
import { readFileSync, writeFileSync, openSync, writeSync, closeSync } from "fs";
const SH = process.env.ELITE_SHARED || "/Users/ebenupton/elite_cpc_up/";
const H = SH + "solid-elite-bbc-master/6-harness/";
const { runElite, loadSyms, CAND_DISC, CAND_SYMS, REF_DISC, REF_SYMS } = await import(H + "mlib.mjs");
const { makePilot, patchCommander } = await import(H + "mpilot.mjs");
const D = process.argv[2], ITERS = +process.argv[3];
const sy = loadSyms(CAND_SYMS), rsy = loadSyms(REF_SYMS);
// MT26 (line input: a planet name after F on the chart, a commander name to save or load) reads its keys with TT217,
// through RDKEY like every other key wait, so it replays from the K events as they come: runElite's stop at MT26 (from
// when the pilot never typed) is moved out of reach. (runElite hooks name_C if there is one: both are moved)
sy.MT26_C = sy.MT26 = -1;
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
const ev = readFileSync(`${D}/events.txt`, "latin1").split("\n").filter(l => l && l[0] !== "#");
let p = 0, bad = 0;
const next = want => { const l = ev[p]; if (!l || l[0] !== want) { if (bad++ < 5) console.log("EVENT MISMATCH want", want, "got", l, "at", p); return null; } p++; return l; };
const pilot = {
    keys() { const l = next("K"); return l ? l.split(" ").slice(1).filter(Boolean).map(x => parseInt(x, 16)) : []; },
    dks(ctx) { const l = next("D"); return l ? l.split(" ")[2] === "1" : false; },
};
const sn = openSync(`${D}/bbc.snaps`, "w"), hs = openSync(`${D}/bbc.screens`, "w");
let cpuRef = null;
const res = await runElite({
    disc: CAND_DISC, syms: sy, pilot, iters: ITERS, maxSecs: 100000, seedBoot,
    onInit: (cpu) => { cpuRef = cpu;
        const joy = pc => {
            if ((pc === 0xA544 || pc === 0xA54E) && (cpu.romsel & 15) === 4) {
                const l = next("J");
                if (l) { const [, c, v] = l.split(" "); cpu.ramRomOs[0xCA7 + (+c)] = parseInt(v, 16); }
            }
            return false; };
        cpu.debugInstruction.add(joy);
        // jsbeeb doesn't call debugInstruction for the first instruction of each execute() (runElite calls its own
        // handler by hand there): without this, a 50000-cycle slice that began at A544 or A54E lost that J event and
        // the replay fell out of step (about once in 4000 iterations)
        const ex = cpu.execute.bind(cpu);
        cpu.execute = n => { joy(cpu.pc); return ex(n); };
    },
    onIter: (i, s, r) => {
        next("M");
        const b = r.snaps[r.snaps.length - 1]; writeSync(sn, b); r.snaps.length = 0;
        const m = cpuRef.ramRomOs;
        // (GSTASH bit 7: buffer 0 holds HAZEL, stashed there by a disc command, until f_b0new: not compared, as cpca)
        const h0 = m[sy.GSTASH] & 0x80 ? "stashed" : createHash("sha1").update(m.subarray(0x4000, 0x7000)).digest("hex").slice(0, 16);
        const h1 = createHash("sha1").update(m.subarray(0xc000, 0xfe00)).digest("hex").slice(0, 16);
        writeSync(hs, `${i} ${h0} ${h1}\n`);
        if (process.env.ADUMP && i === +process.env.ADUMP)     // both buffers, as cpca's ADUMP
            writeFileSync(`${D}/bbc.buf.${i}`, Buffer.concat([m.subarray(0x4000, 0x7000), m.subarray(0xc000, 0xfe00)]));
    },
});
closeSync(sn); closeSync(hs);
console.log("replayed", res.iters, "bad events", bad, "events left", ev.length - p, "err", res.error);
if (process.env.ITIMES) writeFileSync(`${D}/bbc.itimes`, res.iterTimes.map((t, i) => `${i} ${t.toFixed(3)}`).join("\n") + "\n");
