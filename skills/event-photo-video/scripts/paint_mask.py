#!/usr/bin/env python3
"""Prepare an image for a text-instructed edit (remove a person, or widen the frame).

remove: paint a polygon flat grey so the person inside is never sent to a model.
  paint_mask.py remove --photo photo.jpg --poly "0,250 270,250 270,413 288,1315 0,1315" --out-dir work/
  -> work/edit_base.jpg (grey painted) and work/edit_mask.png (255 = area to take from the model)

widen: put the photo in the middle of a wider grey canvas (for a 16:9 frame from a tall photo).
  paint_mask.py widen --photo filled.png --width 1960 --out-dir work/
  -> work/edit_base.jpg and work/edit_mask.png (255 = the grey sides)

After the edit, paste back with regcomp.py so every pixel outside the mask stays original.
"""
import argparse
import os

from PIL import Image, ImageDraw

GREY = (128, 128, 128)


def points(text):
    pts = []
    for pair in text.split():
        x, y = pair.split(",")
        pts.append((float(x), float(y)))
    if len(pts) < 3:
        raise argparse.ArgumentTypeError("polygon needs at least 3 points 'x,y x,y x,y'")
    return pts


def save(base, mask, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    bp = os.path.join(out_dir, "edit_base.jpg")
    mp = os.path.join(out_dir, "edit_mask.png")
    base.save(bp, quality=95)
    mask.save(mp)
    print("base", bp, base.size, "mask", mp)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("remove")
    r.add_argument("--photo", required=True)
    r.add_argument("--poly", type=points, action="append", required=True, help="repeatable")
    r.add_argument("--out-dir", required=True)
    w = sub.add_parser("widen")
    w.add_argument("--photo", required=True)
    w.add_argument("--width", type=int, required=True)
    w.add_argument("--out-dir", required=True)
    a = p.parse_args()

    photo = Image.open(a.photo).convert("RGB")
    if a.cmd == "remove":
        mask = Image.new("L", photo.size, 0)
        for poly in a.poly:
            ImageDraw.Draw(mask).polygon(poly, fill=255)
        base = photo.copy()
        base.paste(GREY, mask=mask)
        save(base, mask, a.out_dir)
    else:
        if a.width <= photo.width:
            raise SystemExit("--width must be larger than the photo")
        x0 = (a.width - photo.width) // 2
        base = Image.new("RGB", (a.width, photo.height), GREY)
        base.paste(photo, (x0, 0))
        mask = Image.new("L", base.size, 255)
        mask.paste(0, (x0, 0, x0 + photo.width, photo.height))
        save(base, mask, a.out_dir)
        print("photo placed at x", x0)


if __name__ == "__main__":
    main()
