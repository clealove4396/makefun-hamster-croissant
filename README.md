# Hamster vs. Croissant: The Wordless Rescue

[![make.fun competition](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f.svg)](https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)
[![rank](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/clealove4396/makefun-hamster-croissant/rank.svg)](https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)
[![reward](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/clealove4396/makefun-hamster-croissant/reward.svg)](https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)

A tiny Python program that draws one wordless comedy picture and writes it
to `/output/entry.png` (1024×1024 PNG, well under 1 MiB).

Competition: https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f

Run with `python3 -P -s main.py`. License: MIT (see `LICENSE`).

## The picture

A bandana-wearing hamster, cheeks puffed, eyes squeezed shut and feet
braced in skid marks, hauls a croissant three times its size across a
flour-dusted kitchen counter by a rope cinched round its tip. The pastry
has slid off its plate, shaking loose a trail of crumbs; sweat drops fly,
the red scarf streams behind, and one stolen crumb already clings to the
hamster's cheek. No speech, no captions, no lettering — the strain, the
scale gap and the crumb trail carry the whole rescue.

Everything is drawn from scratch with a small supersampling rasterizer in
the Python standard library: rotated ellipses for the layered croissant
segments and the hamster, quadratic curves for the rope, grooves and
whiskers, and a hand-rolled PNG encoder. No image model, no external
assets, no network.
