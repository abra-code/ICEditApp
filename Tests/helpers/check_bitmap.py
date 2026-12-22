#!/usr/bin/env python3
"""Checks icon_editor/bitmap.py against PNG and JPEG files whose pixels are known.

Usage: check_bitmap.py <helpers/icedit directory> <check>

Prints "ok <count>" or one line for each file read wrongly. The checks:

  alpha     the alpha of PNGs of every color type, bit depth, row filter and size of
            interlacing pass, written here from random pixels
  opaque    PNGs with no transparency, or with only opaque pixels, have no alpha
  damaged   a PNG that is cut short or has an unknown filter is refused
  copy      the copy without metadata keeps the picture data and drops the rest
  turned    orientation from Exif in PNG and JPEG, in both byte orders
  colored   in_color and in_gradient write PNGs with the same see-through shape
  pillow    Pillow reads the same alpha from the files of the alpha check, so the
            files themselves are right; prints "skipped" where Pillow is missing
"""

import io
import random
import struct
import sys
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from icon_editor.bitmap import Bitmap, BitmapError  # noqa: E402

CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
PASSES = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
# Every pass is empty in one of these, and rows end inside a byte
SIZES = ((1, 1), (3, 2), (5, 7), (13, 9), (32, 11))


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def near(left, up, corner):
    guess = left + up - corner
    return min((left, up, corner), key=lambda v: abs(guess - v))  # the first one wins a tie


def filtered(kind, row, above, step):
    out = bytearray([kind])
    for i, value in enumerate(row):
        left = row[i - step] if i >= step else 0
        corner = above[i - step] if i >= step else 0
        up = above[i]
        out.append((value - (0, left, up, (left + up) // 2, near(left, up, corner))[kind]) & 255)
    return bytes(out)


def packed(samples, depth):
    if depth == 16:
        return b"".join(struct.pack(">H", s) for s in samples)
    bits = "".join(format(s, "0%db" % depth) for s in samples)
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


def png(pixels, color, depth, interlaced, extra=(), last=()):
    """pixels: rows of tuples of samples. extra and last: chunks before and after the picture."""
    height, width = len(pixels), len(pixels[0])
    step = max(1, CHANNELS[color] * depth // 8)
    data, count = b"", 0
    for x, y, dx, dy in PASSES if interlaced else ((0, 0, 1, 1),):
        above = None
        for line in pixels[y::dy]:
            samples = [s for pixel in line[x::dx] for s in pixel]
            if not samples:
                continue
            row = packed(samples, depth)
            data += filtered(count % 5, row, above or bytes(len(row)), step)
            above, count = row, count + 1
    header = struct.pack(">IIBBBBB", width, height, depth, color, 0, 0, int(interlaced))
    whole = zlib.compress(data)
    cut = len(whole) // 2  # the picture may come in several chunks
    return b"\x89PNG\r\n\x1a\n" + b"".join(chunk(k, b) for k, b in (
        (b"IHDR", header), *extra, (b"IDAT", whole[:cut]), (b"IDAT", whole[cut:]), *last, (b"IEND", b"")))


def samples_of_alpha():
    """(name, file, the alpha of each row) for every form of PNG with transparency."""
    chance = random.Random(1)
    for color, depths in DEPTHS.items():
        for depth in depths:
            for interlaced in (False, True):
                for width, height in SIZES:
                    top = (1 << depth) - 1
                    pixels = [[tuple(chance.randint(0, top) for _ in range(CHANNELS[color])) for _ in range(width)]
                              for _ in range(height)]
                    key = pixels[0][0]
                    extra = []
                    if color in (4, 6):
                        alpha = [bytes(p[-1] >> (depth - 8) for p in row) for row in pixels]
                    elif color == 3:
                        # Shorter than the palette: the colors after it are opaque
                        table = bytes(chance.randint(0, 254) for _ in range(top // 2 + 1))
                        extra = [(b"PLTE", bytes(3 * (top + 1))), (b"tRNS", table)]
                        alpha = [bytes((table + b"\xff" * 256)[p[0]] for p in row) for row in pixels]
                    else:
                        extra = [(b"tRNS", b"".join(struct.pack(">H", s) for s in key))]
                        # A neighbor of the clear color, one step away in its last sample
                        pixels[-1][-1] = key if (width, height) == (1, 1) else key[:-1] + (key[-1] ^ 1,)
                        alpha = [bytes(0 if p == key else 255 for p in row) for row in pixels]
                    name = "color type %d, %d bits, %s, %dx%d" % (
                        color, depth, "interlaced" if interlaced else "plain", width, height)
                    yield name, png(pixels, color, depth, interlaced, extra), alpha


def exif(value, order):
    return {"<": b"II", ">": b"MM"}[order] + struct.pack(order + "HIH", 42, 8, 1) + struct.pack(order + "HHIHH", 274, 3, 1, value, 0)


def jpeg(segments):
    frame = struct.pack(">BHHB", 8, 20, 30, 1) + b"\1\x11\0"
    parts = [*segments, (0xC0, frame), (0xDA, b"\1\1\0\0\x3f\0")]
    return b"\xff\xd8" + b"".join(struct.pack(">BBH", 255, k, len(b) + 2) + b for k, b in parts) + b"\x12\x34\xff\xd9"


def rgba(alphas):
    return [[(9, 8, 7, a) for a in row] for row in alphas]


def refused(data):
    try:
        Bitmap(data).alpha()
    except BitmapError:
        return True
    return False


def check_alpha():
    for name, data, alpha in samples_of_alpha():
        read = Bitmap(data).alpha()
        yield name, read == (None if all(v == 255 for row in alpha for v in row) else alpha)


def check_opaque():
    yield "RGB", Bitmap(png([[(1, 2, 3)]], 2, 8, False)).alpha() is None
    yield "RGBA, all 255", Bitmap(png(rgba([b"\xff\xff"]), 6, 8, False)).alpha() is None
    yield "RGBA, one 254", Bitmap(png(rgba([b"\xff\xfe"]), 6, 8, False)).alpha() == [b"\xff\xfe"]


def check_damaged():
    good = png(rgba([b"\1\2", b"\3\4"]), 6, 8, False)
    yield "the good file", not refused(good)
    for size in range(8, len(good)):
        yield "cut at %d" % size, refused(good[:size])
    start = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
    for name, rows in (("filter 5", b"\5\0\0\0\0"), ("too few pixels", b"\0\0\0")):
        yield name, refused(start + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    yield "not a stream", refused(start + chunk(b"IDAT", b"nonsense") + chunk(b"IEND", b""))


def check_copy():
    pixels = rgba([b"\1\2", b"\3\4"])
    notes = [(b"tEXt", b"Author\0x"), (b"tIME", bytes(7)), (b"eXIf", exif(1, ">"))]
    color = [(b"gAMA", struct.pack(">I", 45455))]
    yield "PNG", Bitmap(png(pixels, 6, 8, False, color + notes, notes)).data == png(pixels, 6, 8, False, color)
    jfif, profile, adobe = (0xE0, b"JFIF\0"), (0xE2, b"ICC_PROFILE\0"), (0xEE, b"Adobe")
    notes = [(0xE1, b"Exif\0\0" + exif(1, "<")), (0xFE, b"comment"), (0xED, b"Photoshop")]
    made = Bitmap(jpeg([jfif, *notes, profile, adobe]))
    yield "JPEG", made.data == jpeg([jfif, profile, adobe])
    yield "JPEG size", (made.width, made.height) == (30, 20)


def check_turned():
    for order in "<>":
        for value, expected in [(v, v) for v in range(1, 9)] + [(0, 1), (9, 1)]:
            for name, data in (("PNG", png([[(0,)]], 0, 8, False, [(b"eXIf", exif(value, order))])),
                               ("JPEG", jpeg([(0xE1, b"Exif\0\0" + exif(value, order))]))):
                yield "%s %s%d" % (name, order, value), Bitmap(data).orientation == expected


def check_colored():
    chance = random.Random(2)
    alpha = [bytes(chance.randint(0, 255) for _ in range(9)) for _ in range(5)]
    picture = Bitmap(png(rgba(alpha), 6, 8, False))
    red, blue = (1.0, 0.0, 0.0, 1.0), (0.0, 0.0, 1.0, 1.0)
    made = {"in_color": picture.in_color(red)}
    for name, stop in (("across", (9.0, 0.0)), ("down", (0.0, 5.0)), ("slanted", (9.0, 5.0))):
        made["in_gradient " + name] = picture.in_gradient((0.0, 0.0), stop, [(0.0, red), (1.0, blue)])
    for name, one in made.items():
        # Read again from the file, not from what the picture remembers
        yield name, Bitmap(one.data).alpha() == alpha
    clear = (1.0, 0.0, 0.0, 0.0)
    faded = picture.in_gradient((0.0, 0.0), (9.0, 0.0), [(0.0, clear), (1.0, clear)])
    yield "a clear gradient", Bitmap(faded.data).alpha() == [bytes(9)] * 5


def check_pillow():
    from PIL import Image
    for name, data, alpha in samples_of_alpha():
        # Pillow finds the clear color wrongly in these: it compares 16 bits as 8, and gray of
        # 2 or 4 bits after stretching it to 8. libpng reads them as this file expects.
        if name.startswith(("color type 0, 2", "color type 0, 4", "color type 0, 16", "color type 2, 16")):
            continue
        with Image.open(io.BytesIO(data)) as image:
            seen = image.convert("RGBA").getchannel("A").tobytes()
        yield name, seen == b"".join(alpha)


def main():
    count = 0
    wrong = []
    try:
        for name, right in globals()["check_" + sys.argv[2]]():
            count += 1
            if not right:
                wrong.append(name)
    except ImportError:
        print("skipped")
        return
    print("\n".join(wrong) if wrong else "ok %d" % count)


if __name__ == "__main__":
    main()
