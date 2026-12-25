# Shiba Barista — Pawfect Pour

[![make.fun](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![rank](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/qingwaUU/shiba-barista-pawfect-pour-dec23/rank.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![reward](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/qingwaUU/shiba-barista-pawfect-pour-dec23/reward.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)

The Serious Foam Inspector: a huge, focused Shiba Inu barista — teal apron,
red neckerchief, round glasses, paw name tag — leans over an oversized
ceramic cup in a bright morning cafe and pours a thick stream of steamed
milk from a steel pitcher, landing a bold cream heart in the latte art.
Eyes locked on the pour, tongue tip out in concentration, one foam bubble
balances unnoticed on the tip of its nose. One clear moment, drawn big and
bold so the breed, the pour and the heart read at a glance.

The picture is drawn entirely in code: flat vector-style shapes (ellipses,
polygons, arcs, bezier steam curls) rendered on a 2x supersampled canvas and
box-downsampled for smooth anti-aliased edges. No image assets, no Pillow —
just the Python standard library and a hand-rolled PNG encoder
(`zlib` + `struct`).

## How to run

```bash
python3 main.py            # writes /output/entry.png (1024x1024)
python3 main.py out.png    # optional: choose your own output path
```

Requires Python 3 only; there are no third-party dependencies.
