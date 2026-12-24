# Solid Elite for the Amstrad CPC 6128

A port of [Solid Elite for the BBC Master](https://github.com/ebenupton/solid-elite-bbc-master) (Acornsoft's BBC Master Elite with solid, sunlit ships instead of wireframes) to the Amstrad CPC 6128. It runs on an unmodified 128K machine, a little faster than the Master version, and draws every frame pixel for pixel as the Master does. The Z80 code is the Master port's 6502, compiled by a 6502-to-Z80 compiler and then rewritten by hand wherever speed or size called for it, and checked against the Master at every main-loop iteration. Like the Master port, it is built on, and would not exist without, [Mark Moxon](https://github.com/markmoxon)'s [fully documented source code for BBC Master Elite](https://github.com/markmoxon/elite-source-code-bbc-master).

<p align="center">
<img src="images/solid-elite-cpc-beach-ball.png" width="50%" alt="A beach ball planet in the front view, above the dashboard">
<br>
<em>A meridian planet as a beach ball, on a CPC 6128: two great circles split the disc into land and sea. Every pixel is the BBC Master port's.</em>
</p>

What's new:

* **Everything in the Master port, on a Z80.** Solid ships lit by the sun; solid planets drawn by one circle engine (beach balls for meridian planets, true spherical craters for crater planets) spinning at half the original's rate; solid suns with a lens flare in every view; every disc drawn incrementally; kept solid rows when docking; the solid hangar and the briefing's ship; the new dashboard. The CPC's screen bytes are the Master's: at every one of the gate's 10,000 iterations both screen buffers are bit for bit the Master's.
* **The original game, exactly.** The game logic is Acornsoft's, with the Master port's changes to it: given the same keypresses, the CPC version plays out the same game as the Master port, iteration for iteration, with the same game state at every step.
* **A little faster than the Master.** In the gate's flight run the CPC takes 59,266 microseconds an iteration (16.87 iterations a second) against the Master's 60,300 (16.58). See [Speed](#speed).
* **The Master's screen on the CPC.** MODE 1, four colours (black, magenta, cyan and yellow, the Master port's palette), 256 pixels by 248 lines: a 192-line space view above a 56-line dashboard, split by a CRTC rupture. The CPC's MODE 1 byte holds four pixels exactly as the BBC's does, so the renderer's bytes need no conversion; only their addresses change. The space view is double-buffered between RAM banks 1 and 3, the buffer being drawn mapped at `&4000` and the other on show; the dashboard is always shown from bank 3, as the Master shows it from shadow RAM.
* **A stock 6128.** The game, the renderer and both screens fit the 6128's 128K, with no RAM expansion, arranged across the banks the way BBC Master Elite arranges its own sideways RAM. See [The layout](#the-layout).
* **The CPC's own keyboard, sound and disc.** The keyboard is scanned directly; the game's sound, written for the BBC's SN76489, plays on the CPC's AY-3-8912; commanders are saved and loaded by the game's own floppy disc controller code on the game disc.

<p align="center">
<img src="images/solid-elite-cpc-title.gif" width="32%" alt="The title screen, a solid Cobra Mk III turning">
<img src="images/solid-elite-cpc-craters.png" width="32%" alt="A planet with green craters on a blue sea">
<img src="images/solid-elite-cpc-station-and-sun.png" width="32%" alt="The Coriolis station in front of the sun and its lens flare">
<br>
<img src="images/solid-elite-cpc-coriolis-station.png" width="32%" alt="Approaching a Coriolis station">
<img src="images/solid-elite-cpc-combat.png" width="32%" alt="Lasers on a ship beside the planet">
<img src="images/solid-elite-cpc-sun.png" width="32%" alt="The sun, close">
<br>
<img src="images/solid-elite-cpc-galactic-chart.png" width="32%" alt="The galactic chart">
<img src="images/solid-elite-cpc-market.png" width="32%" alt="The market prices at Lave">
<br>
<em>The title screen, as it loads from the disc; a crater planet; the Coriolis station in front of the sun, with the lens flare; a Coriolis station close up; lasers on a ship; the sun, close; the galactic chart and Lave's market. Screenshots from the emulator harness, in the CPC's own palette, each scan line doubled.</em>
</p>

## Playing it

The disc is [solid-elite-cpc.dsk](solid-elite-cpc.dsk), a standard 40-track, single-sided CPC data disc (CPCEMU format). It needs a CPC 6128 (128K: banks 4 to 7 are used), or an emulator set to one. Insert the disc and type

```
RUN"ELITE
```

The loader reads the whole 128K starting image from the disc, about 40 seconds of loading, and starts the game at its title screen. The keys are BBC Master Elite's, by their legends: the CPC's keys with the BBC's names (SHIFT, CTRL, TAB, ESC, COPY, DEL, RETURN and the letters and symbols) do what the BBC's do, and the BBC's red function keys f0 to f9 are the keypad's f0 to f9 (f0 launches).

The game disc is also the commander disc. Saves and loads go through the game's own disc menu, as on the Master, to 32 commander slots on tracks 35 to 39; a hidden, read-only file, `CMDRS.SYS`, holds those tracks so that AMSDOS never writes over them. Keep a clean copy of the image if saved commanders matter.

The disc is the current stock build of this repository, rebuilt by `tools/mkdsk.py --game`; its name stays as it is, so that pages that fetch it by path (elite-agent's among them) keep working.

## Building it

```
./gate.sh
python3 tools/mkdsk.py --game solid-elite-cpc.dsk
```

`gate.sh` compiles and links the game (`tools/link.py`, about two minutes), builds the emulator harness and runs the gate (below); `mkdsk.py --game` writes the disc from the build. The build needs:

* **Python 3**, and **clang** for the emulator harness (`emu/cpce.c`); the build is developed on macOS.
* **[sjasmplus](https://github.com/z00m128/sjasmplus)**, the Z80 assembler: set `SJASMPLUS` to its path.
* **The BBC Master port's source**, [solid-elite-bbc-master](https://github.com/ebenupton/solid-elite-bbc-master) at `ac16ec3`, assembled with a BeebAsm patched to mark every line of its `-v` listing with its source file and line (`@@ file:line|source`). The compiler reads that listing as `$ELITE_SHARED/build/listing.txt`, and the symbols from the port's `3-assembled-output/symbols.txt`, with the source tree at `$ELITE_SHARED/solid-elite-bbc-master/`.
* **The gate's reference run**, recorded from the Master port's own deterministic gate in jsbeeb: `$ELITE_SHARED/ref/gate/` holds the Master's memory at the start of the game (`init.*`, which the CPC build's starting image is made from), its keyboard and joystick events, its game state and screen hashes at every iteration (`snaps.bin`, `screens.txt`), and the regions compared (`regions.json`, `excl.json`). `tools/livemask.sh` makes the liveness masks (`$ELITE_SHARED/build/live/`) from it, with Node.js and the Master port's jsbeeb harness (`6-harness`).
* **The CPC 6128's ROMs** (`os6128.rom`, `basic6128.rom`, `amsdos.rom`) for the emulator harness: set `CPC_ROMS` to their directory.

The listing, the reference run, the masks and the ROMs are not in this repository, and the defaults for `ELITE_SHARED`, `SJASMPLUS` and `CPC_ROMS` are paths on the author's machine. The session tools also need [elite-agent](https://github.com/8bitkick/elite-agent): `AGENT_SRC=<elite-agent>/cplayer emu/buildagent.sh` builds `emu/cpca`, the harness with its player linked in.

The code is in three parts. `tools/x6z.py` compiles the BeebAsm listing of the Master build, instruction by instruction, to Z80: A is A, X is C, Y is E, the carry is the carry, and the BBC's low RAM below `&1F1E` (zero page and the game's workspaces) is at the same addresses on the CPC. `tools/ovr.py` and `tools/ovr.d/*.py` replace ranges of the 6502 with hand-written Z80: the rasteriser, the planets, the frame layer, the hot game logic, the keyboard, sound and disc, and the docked screens, rewritten for size. `tools/link.py`, `tools/link_tail.py` and `tools/kzpart.py` partition the code across the banks, place it around the screens' holes, make the far-call thunks and assemble it with sjasmplus. [HACKING.md](HACKING.md) has the conventions.

## The layout

A CPC 6128 has eight 16K banks. Banks 0 to 3 are the base 64K; the gate array maps banks 4 to 7 in four configurations at `&4000` (C4 to C7), or bank 7 at `&C000` with bank 3 (C3) or bank 1 (C1) at `&4000`. The build uses only the real configurations, and arranges the code as BBC Master Elite arranges its sideways banks ([docs/BANKING.md](docs/BANKING.md) has the plan and the measurements):

| Bank | Mapped at | Holds |
|---|---|---|
| 0 | `&0000`, always | The BBC's zero page and workspaces at their BBC addresses, below `&1F1E`; the runtime (interrupts, far-call thunks, keyboard, sound and disc); fixed data and code; the stack (`&3D40-&3DFF`) and the interrupt vector table (`&3E00`) |
| 1 | `&4000` (C1) | One space-view buffer; in its dashboard rows, which are never shown, the game's text as Huffman-coded streams |
| 2 | `&8000`, always | Fixed data and code |
| 3 | `&4000` (C3) or `&C000` (C4-C6) | The other space-view buffer and the dashboard |
| 4 | `&4000` (C4) | Game logic, the Master's bank 4 |
| 5 | `&4000` (C5) | The cold code (the docked screens and other rarely run code) and the planets' meridian window, the Master's bank 7 |
| 6 | `&4000` (C6) | The frame layer, the Master's bank 6, and cooler game code |
| 7 | `&C000` (C1, C3) | The rasteriser and every routine that writes the back buffer, which needs a screen at `&4000` beside it |

The rasteriser and the frame layer's writers run in bank 7 with the back buffer at `&4000`; game code in banks 4 to 6 reaches the dashboard and the direct-mode screens through bank 3 at `&C000`. The display shows 31 character rows; the 32nd, never shown, holds in every bank that maps at `&4000` (1, 3, 4, 5 and 6) the same copy of the far-call thunks, so a call can cross from any of those banks to any other, and the last byte of each, `&7FFF`, names the configuration in force. In the stock build banks 4, 5 and 6 have 589, 292 and 819 bytes free and bank 7 1,009; the runtime in bank 0 has 15.

The loader, `src/loader.asm`, is run by `RUN"ELITE`. With the firmware still in charge it loads the image bank by bank through AMSDOS, the parts that the firmware needs while it runs (bank 0's first page and bank 2 from `&9C00`) parked in bank 1's visible area, which the image holds at zero; then, interrupts off, a short tail moves them into place, clears bank 1 again and enters the game as the harness does.

## Speed

The CPC's Z80 runs at 4 MHz, but the gate array stretches every memory access so that every instruction takes a whole number of microseconds ("NOPs"); a BBC Master at 2 MHz takes two cycles a microsecond. Speeds are measured over the flight iterations of the gate's run (9,937 of its 10,000: the Master port's deterministic pilot's launches, fights, station approaches and hyperspace jumps), in NOPs per main-loop iteration:

| Build | NOPs per iteration | Iterations per second |
|---|---:|---:|
| BBC Master port (`ac16ec3`, 120,599 cycles at 2 MHz) | 60,300 | 16.58 |
| CPC, compiled, 5 November 2026 (512K expansion) | 189,602 | 5.27 |
| CPC, after six rounds of hand-written Z80, 30 November 2026 (512K expansion) | 60,290 | 16.59 |
| CPC, 21 December 2026 (`d148a02`), 512K layout (`STOCKL=0`) | 59,042 | 16.94 |
| CPC, 21 December 2026 (`d148a02`), stock 6128 | 59,236 | 16.88 |
| CPC, this build (`850bd5b`), stock 6128 | 59,266 | 16.87 |

The step from the 512K expansion to a stock 6128 cost 194 NOPs an iteration on the same commit: with four banks in place of six segments, the partition leaves about 14 cross-bank calls an iteration against about 8. Speed is measured with `POISON=0 ./gate.sh`; the default gate poisons dead bytes, which checks correctness, not speed.

## Testing

Every change was checked against the BBC Master port, running both on the same inputs and comparing at every main-loop iteration:

* **The gate** (`./gate.sh`, about 3.5 minutes) replays the Master port's own gate run on the CPC: the Master's recorded keyboard and joystick reads are fed back at the same reads, and at every one of the 10,000 iterations the game state and both screen buffers must be bit-identical to the Master's. In its default mode it skips the bytes that the Master writes before it next reads them (liveness masks), then fills those bytes with random values (`POISON`), so code that relies on a stale value diverges. The emulator also stops the run on anything a stock 6128 cannot do or the port's conventions forbid: a RAM configuration other than C1, C3, C4, C5 or C6, code fetched from a screen bank, a write to the screen rows that hold code, a stack or program counter out of bounds, or a wrong configuration byte at `&7FFF`.
* **`tools/farcheck.py`** checks statically, from the link, that every call between banks keeps the registers and flags its callee and caller rely on; it must report 0 findings for this layout and for every near call that another layout could make far (`--all`).
* **Session replays.** [elite-agent](https://github.com/8bitkick/elite-agent), Dominic Pajak's rule-based Elite player, is linked into the emulator harness (`emu/cpca`) and plays careers on the CPC, through its keyboard and joystick; each session is replayed on the Master port in jsbeeb (`tools/bbcsess.mjs`) and compared, game state and both screens, at every iteration, with liveness masks made for that session. 36 coverage sessions, chosen for features the gate never reaches (crashes into the station, the sun and the planet, the docking computer, mining, sun-skimming, missions, tribbles, the disc menu's saves, loads, deletes and catalogues, commander files with bad checksums and files that are not commanders), stayed identical through their full length at every step of the move to a stock 6128.
* **The regression driver** (`tools/regress.sh`, "Commander Claude") runs such sessions without end, each configuration chosen to reach code that no session has yet covered, continuing careers from the commanders the last one saved, and keeps the CPC's and the Master's coverage. Between 11 and 14 December 2026 it ran 272 sessions, 3.88 million iterations; every failure was a screen difference with the game state matching the Master's, and the two causes it found, an enemy's laser beam drawn from a stale gun vertex and ships' face colours from a dropped default for the light vector, are fixed.
* **The disc.** `cpce` boots the disc as a stock 6128 from its ROMs (`BOOT=1 DISK=solid-elite-cpc.dsk`), types `RUN"ELITE` and checks, as the loader enters the game, that all 128K of RAM is the image the harness would have put in, but for the loader's 64-byte tail in the stack below the game's stack pointer; the gate run from that boot passes, at the same 59,266 NOPs an iteration.

## Credits

* **Elite** was written by **Ian Bell and David Braben** and is copyright &copy; Acornsoft 1986.

* **The source code this is built on** is **Mark Moxon**'s reconstruction of BBC Master Elite from a disassembly of the original binaries, with every line documented and explained. The commentary is copyright &copy; Mark Moxon. See his [elite.bbcelite.com](https://elite.bbcelite.com) for the full story of how Elite works.

* **The Master port** this compiles is [Solid Elite for the BBC Master](https://github.com/ebenupton/solid-elite-bbc-master).

* **The CPC port** is by Eben Upton, written with [Claude Code](https://claude.com/claude-code).

* **The emulator harness**, `emu/cpce.c`, is built on **Andre Weissflog**'s [chips](https://github.com/floooh/chips) emulator headers (in `emu/chips` and `emu/systems`), used under their zlib/libpng licence, which each header carries.

* **Regression testing** used **Dominic Pajak**'s [elite-agent](https://github.com/8bitkick/elite-agent) (Apache License 2.0), a rule-based Elite player, whose sessions on the CPC were replayed on the Master port; `emu/agent.patch` holds the harness's changes to its player.

This is an independent project. It is not affiliated with or endorsed by Mark Moxon, Ian Bell, David Braben or Acornsoft. As with Mark's repository, the original game and Mark's commentary are copyright, and no licence is granted.

## Documentation

[HACKING.md](HACKING.md): how the port works, its register conventions, timing, memory map, far calls and debugging tools. [docs/BANKING.md](docs/BANKING.md): the plan for the stock 6128's banks, after BBC Master Elite's. [NOTES.md](NOTES.md): the working notes, change by change, with every measurement.
