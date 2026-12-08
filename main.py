"""Hand in the keyframe sheet for the Astral Age Sprint entry.

Copies keyframes.jpg (the 8-still sheet of video.mp4, made with the exact
ffmpeg commands in the competition rules) to /output/entry.png and prints
that path. Standard library only.
"""

import os
import shutil


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "keyframes.jpg")
    if not os.path.exists(src):
        raise SystemExit("keyframes.jpg is missing beside main.py; "
                         "build it from video.mp4 with the commands "
                         "in the competition rules first.")
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
