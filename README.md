# Shiba Barista — Pawfect Pour

[![make.fun](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![rank](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/qingwaUU/shiba-barista-pawfect-pour-dec23/rank.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![reward](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/qingwaUU/shiba-barista-pawfect-pour-dec23/reward.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)

A focused Shiba Inu barista — teal apron, little visor cap, tongue tip of
concentration, one heroic sweat drop — pours a thin stream of steamed milk
from a steel pitcher into an oversized cup, landing a cream paw-print in the
caramel latte art. Pendant lamps, a chalk menu board, a shelf of cups, a sunny
window, and one croissant making a break for the counter edge complete the
warm cafe scene. The joke lands in the details: the milk stream finishes a
paw-print (one pad, four toes) in the foam, while the croissant on its plate
sprouts motion lines as if sliding away from being served next.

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
