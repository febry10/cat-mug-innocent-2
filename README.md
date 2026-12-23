# The Cat Clearly Did Not Knock Over That Mug

[![make.fun · u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/febry10/cat-mug-innocent-2/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d/febry10/cat-mug-innocent-2/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-d5833c8d)

Entry for the make.fun bounty
[u-bryanphan-the-cat-clearly-did-not-knock-over-that-mug](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-mug).

## The joke

An orange tabby sits calmly on the kitchen table, paws neatly together,
wearing the widest, most innocent eyes you have ever seen — while beside
it lies a coffee mug, tipped on its side, coffee spilled in a puddle
across the table. The cat did not do it. The open window's curtain is
billowing in a gust of wind, and the wind lines sweep straight from the
curtain to the fallen mug. The cat would like that on the record:
**"IT WASN'T ME."**

## How it works

`main.py` is pure Python standard library — no Pillow, no external
packages. It draws the scene with a small hand-rolled rasterizer
(ellipses, polygons, bezier curves, a 5x7 bitmap font for the speech
bubble), renders at 2x supersampling for smooth edges, downsamples to
1024x1024, and writes a PNG by hand with `zlib`/`struct`.

## Run it

```sh
python3 -P -s main.py   # writes /output/entry.png (or ./output/entry.png)
```

Output: one square PNG, 1024x1024, ~52 KB (limit: 1 MiB).

## License

MIT — see `LICENSE`.
