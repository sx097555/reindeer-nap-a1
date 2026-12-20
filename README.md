# Santa's Reindeer Caught Napping on the Job

[![make.fun · u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/sx097555/reindeer-nap-a1/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/sx097555/reindeer-nap-a1/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df?utm_source=github&utm_medium=readme&utm_campaign=u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

A wordless Christmas Eve cartoon, drawn entirely in code: a chubby
red-nosed reindeer is sprawled belly-up in the snow, head pillowed on
Santa's gift sack, tongue out, sleep bubbles (each holding a tiny
crescent moon) rising from its nose. One harness strap is on, bells
and all; the other dangles unbuckled in the snow. Behind it the
loaded sleigh waits with slack reins trailing on the ground, while
Santa stands beside it, one boot tapping, holding up a ringing alarm
clock that the reindeer completely ignores. No text anywhere in the
picture — the gag is purely visual.

## How it works

`main.py` is pure Python standard library only — a small hand-rolled
rasterizer (circles, rotated ellipses, polygons, bezier strokes,
alpha blending) plus a hand-written PNG encoder (`zlib` + `struct`).
No image assets, no third-party packages.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024, well under 1 MiB). Set
`ENTRY_OUT` to write somewhere else for local testing.
