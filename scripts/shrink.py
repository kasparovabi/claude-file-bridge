#!/usr/bin/env python3
import argparse
import os
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("needs Pillow, pip install pillow")


def shrink(src, dst, width, target_kb, quality):
    im = Image.open(src).convert("RGB")
    if width and im.width > width:
        h = round(im.height * width / im.width)
        im = im.resize((width, h), Image.LANCZOS)
    q = quality
    while True:
        im.save(dst, "JPEG", quality=q, optimize=True)
        size = os.path.getsize(dst)
        if size <= target_kb * 1024 or q <= 55:
            return size, q
        q -= 6


def main():
    p = argparse.ArgumentParser(description="Resize and compress images before upload.")
    p.add_argument("inputs", nargs="+")
    p.add_argument("--out", default=".")
    p.add_argument("--width", type=int, default=1120)
    p.add_argument("--target-kb", type=int, default=115)
    p.add_argument("--quality", type=int, default=84)
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)
    for src in args.inputs:
        stem = os.path.splitext(os.path.basename(src))[0]
        dst = os.path.join(args.out, stem + ".jpg")
        size, q = shrink(src, dst, args.width, args.target_kb, args.quality)
        print("%s -> %s, %d bytes at quality %d" % (src, dst, size, q))


if __name__ == "__main__":
    main()
