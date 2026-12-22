# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/maelaozera/corgi-astronaut-ramen-f73bc4e8/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/maelaozera/corgi-astronaut-ramen-f73bc4e8/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

A cheerful corgi astronaut floats in zero gravity beside a big round
window facing Earth, slurping instant ramen with chopsticks while the
noodles, broth droplets, narutomaki, egg and shrimp drift around the
cabin — one rogue noodle is even stuck to the outside of the helmet.
The whole 1024x1024 illustration is drawn from scratch in a single
Python 3 standard-library program: flat-colour scanline shapes are
rendered at 2x supersampling, box-downscaled for anti-aliasing, and
encoded as PNG by hand with zlib and struct, so there are no image
libraries and no external assets.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # writes to a path of your choice
```

No dependencies beyond Python 3 itself; the output is a 1024x1024 PNG
of about 104 KB.
