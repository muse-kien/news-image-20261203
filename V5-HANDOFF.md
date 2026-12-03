# News Image 20261203 — v5 handoff

Built by builder d99cd9ab (2026-12-03); finished (README sync, commit,
push, submit) by the parent after the user's explicit security-flag
clearance on 2026-12-03 22:44 +07.

## Why v5

The kit brief (RULES.txt) defines the day's news as events that
happened or were first reported on 3 Dec 2026, and judge criterion #1
penalizes older events shown as the day's news. v4 failed that on 2 of
3 stories (Kyiv embassy damage was a 2 Dec event; the Mauritania boat
was first reported 1 Dec). v5 anchors all three slots to 3 Dec:

- Hero: tanker hits sea mine in the Strait of Hormuz (Reuters, 3 Dec).
- Card 1: Russian strike hits Kyiv shopping centre on the morning of
  3 Dec, at least 4 killed (BBC via mayor Klitschko, 3 Dec); Berlin
  summoned Russia's ambassador 3 Dec over the 2 Dec embassy damage.
- Card 2: Kim Jong Un ends China state visit, departing 3 Dec via
  Tianjin (Xinhua/KCNA).

## Changes vs v4 (commit 703caab)

- `tools/render.py`: pictograms, headlines and fact lines rewritten
  for the three 3-Dec stories; `main.ts` untouched.
- `entry.png`: re-rendered, 1024×1024, 96,305 B,
  sha256 2140196db8be0b5ee3ea497d4afeda976710563d9b942debcc67a5cbeee42ad1.
- `README.md`: story section synced to the v5 edition.

## Gates

- Re-render byte-identical (verified again by the parent at finish).
- `node main.ts` ×2 byte-identical; PNG viewed at full size: legible,
  no overflow. Secret scan 0. Deterministic.
