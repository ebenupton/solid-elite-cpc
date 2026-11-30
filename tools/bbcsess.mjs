// Shared by the BBC replays of agent sessions (replay_bbc.mjs, livemask.mjs, sesstrace.mjs, covtrace):
// the event feeder (K, D, J, M lines of DIR/events.txt, as cpca recorded them) and the joystick hook.
//
// The joystick hooks are the two LDA JOPOS / LDA JOPOS+1 in DK15 (bank 4: DOKEY's joystick branch), found in the
// assembled code from the symbols, not hard-wired: the old reference had them at &A544/&A54E, the new one (ac16ec3)
// at &A4FD/&A507. The CPC's hooks are the same instructions (tools/link_tail.py JOY0/JOY1 = LB4_<addr>).
import { readFileSync, existsSync } from "fs";

export function joyHooks(sy, cpu, physRead) {
    const lo = sy.JOPOS & 255, hi = sy.JOPOS >> 8, at = [];
    for (let a = sy.DK15; a < sy.DK15 + 64 && at.length < 2; a++)
        if (physRead(cpu, 4, a) === 0xad && physRead(cpu, 4, a + 1) === ((sy.JOPOS + at.length) & 255) && physRead(cpu, 4, a + 2) === hi) at.push(a);
    if (at.length !== 2) throw new Error(`DK15: LDA JOPOS / LDA JOPOS+1 not found (${at.map(a => a.toString(16))})`);
    return at;
}

// events: lines of events.txt (no comments). Returns { pilot, next, install(cpu), stats }
// A mismatch (the BBC asks for an event of another kind than the CPC recorded next, a DKS5 key or a joystick channel
// that differs) throws EventMismatch out of the emulator, so runElite rejects: the replay has diverged and cannot come
// back (a key wait fed nothing would spin until maxSecs: s00036 ran for 47 minutes). opts.lenient or LENIENT=1: the old way (print
// the first five, go on). The message names the iteration (count of M events consumed) and the event index.
export class EventMismatch extends Error { }
export function sessionFeeder(D, physRead, sy, opts = {}) {
    const ev = readFileSync(`${D}/events.txt`, "latin1").split("\n").filter(l => l && l[0] !== "#");
    const st = { p: 0, bad: 0, firstBad: -1, over: 0, ev, iter: 0, msg: null };
    const mismatch = m => {
        if (st.firstBad < 0) st.firstBad = st.p;
        const msg = `${m} at event ${st.p} (iter ${st.iter})`;
        if (!st.msg) st.msg = msg;
        if (st.bad++ < 5) console.log(msg);
        if (!(opts.lenient ?? process.env.LENIENT)) throw new EventMismatch(msg);
    };
    const next = want => {
        const l = ev[st.p];
        if (!l) { st.over++; return null; }      // (past the end: a run that goes on a little after the session)
        if (l[0] !== want) { mismatch(`EVENT MISMATCH want ${want} got ${l}`); return null; }
        st.p++; if (want === "M") st.iter++;
        return l;
    };
    const pilot = {
        keys() { const l = next("K"); return l ? l.split(" ").slice(1).filter(Boolean).map(x => parseInt(x, 16)) : []; },
        dks(ctx) {
            const l = next("D"); if (!l) return false;
            const [, k, d] = l.split(" ");
            if (ctx && parseInt(k, 16) !== ctx.key) { st.p--; mismatch(`DKS5 KEY MISMATCH want ${k} got ${ctx.key.toString(16)}`); st.p++; }
            return d === "1";
        },
    };
    const install = cpu => {
        const [j0, j1] = joyHooks(sy, cpu, physRead);
        const joy = pc => {
            if ((pc === j0 || pc === j1) && (cpu.romsel & 15) === 4) {
                const l = next("J");
                if (l) {
                    const [, c, v] = l.split(" ");
                    if (+c !== (pc === j1 ? 1 : 0)) { st.p--; mismatch(`JOY CHANNEL MISMATCH want ${c}`); st.p++; }
                    cpu.ramRomOs[sy.JOPOS + (+c)] = parseInt(v, 16);
                }
            }
            return false;
        };
        cpu.debugInstruction.add(joy);
        // jsbeeb doesn't call debugInstruction for the first instruction of each execute() (runElite calls its own
        // handler by hand there): without this, a 50000-cycle slice that began at a hook lost that J event
        const ex = cpu.execute.bind(cpu);
        cpu.execute = n => { joy(cpu.pc); return ex(n); };
    };
    return { pilot, next, install, st };
}

// The data disc of a session: DIR/bbcdisc.ssd if the session made one (a commander to load: tools/mkdsk.py --cmdr),
// else the game disc
export function sessionDisc(D, CAND_DISC) { return existsSync(`${D}/bbcdisc.ssd`) ? `${D}/bbcdisc.ssd` : CAND_DISC; }

// The reference's boot state for seedBoot (as each tool did by hand)
export async function refSeed(runElite, REF_DISC, rsy, makePilot, patchCommander) {
    const ref = await runElite({ disc: REF_DISC, syms: rsy, pilot: makePilot(), iters: 1, maxSecs: 200, patch: patchCommander });
    return (cregions, written, rb) => {
        const out = []; let o = 0;
        for (const [ra, n, name] of ref.regions) {
            const c = cregions.find(r => r[2] === name);
            if (c && c[1] === n) for (let i = 0; i < n; i++) if (!written.has(c[0] + i) && rb(c[0] + i) !== ref.init[o + i]) out.push([c[0] + i, [ref.init[o + i]]]);
            o += n;
        }
        return out;
    };
}
