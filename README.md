# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/rinu2347-max/corgi-astronaut-ramen/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/rinu2347-max/corgi-astronaut-ramen/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

One square 1024x1024 PNG, drawn entirely by `main.py` with the Python
standard library only (no Pillow, no dependencies): a chubby, cheerful
orange-and-white corgi filling the frame in an open white-and-orange
astronaut helmet, slurping ramen that floats in a wavy zero-gravity
curve from a drifting cup to its mouth, chopsticks in one paw, broth
droplets, carrot slices and peas floating around it, and a round
capsule window showing blue Earth over a dark teal cabin. No text.

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024x1024, well under 1 MiB) to every writable
target among `$MAKEFUN_OUTPUT_DIR/entry.png`, `/output/entry.png`,
`output/entry.png` and `./entry.png`. Each write is best-effort: a
read-only target is skipped and the program still exits 0 as long as
one copy landed, so a restricted grading sandbox cannot fail the run.
