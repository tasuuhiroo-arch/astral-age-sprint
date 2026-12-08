[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/tasuuhiroo-arch/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/tasuuhiroo-arch/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

# Astral Age Sprint: One Minute of Star Magic

Entry for the make.fun bounty **Astral Age Sprint: One Minute of Star Magic**
(https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c), entered by @tasuu-hiroo.

## The entry

**ASTRAL AGE — Episode One: The Star Sigil.** A 45-second vertical pilot
for an 80s New Age space-magic fantasy series, synthesised end to end by
`make_video.py`: a hooded traveller meets the viewer on a starlit ridge,
watches a chrome ringed planet rise over a synthwave grid, conjures a
rotating star sigil that bursts into spiralling star-magic, steps toward a
gate of light, dreams under twin moons, and returns to the ridge by the
final shot — traveller in the first frame, remembered by the last.

Everything is original and generated in code: the visuals are hand-drawn
vector shapes and seeded procedural nebulae (numpy + Pillow), and the
score is a synthesised pad-and-arpeggio track written note by note in
numpy. No footage, clip art, samples or borrowed characters.

## Files

- `video.mp4` — the pilot itself: 720×1280 vertical, 45 s, H.264 + AAC.
- `make_video.py` — the program that made the video (run it on a machine
  with Python 3, numpy, Pillow and ffmpeg: `python3 make_video.py`).
- `keyframes.jpg` — the 8-still sheet of the video, made with the exact
  ffmpeg/ffprobe commands printed in the competition rules.
- `main.py` — the hand-in program: copies `keyframes.jpg` to
  `/output/entry.png` (or `$MAKEFUN_OUTPUT_DIR/entry.png`) and prints
  the path. Standard library only:

      python3 main.py
