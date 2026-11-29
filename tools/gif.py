"""Minimal animated-GIF writer (standard library only).

Frames are given as palette indices for a sub-rectangle of the screen, so
only the part that changed needs encoding. Colour tables are 256 entries.
"""
import struct


def lzw_encode(data, min_size=8):
    """GIF-flavoured LZW (variable code width, max 12 bits)."""
    clear = 1 << min_size
    eoi = clear + 1
    init_bits = min_size + 1
    n_bits = init_bits
    maxcode = (1 << n_bits) - 1
    free = clear + 2
    table = {}
    out = bytearray()
    buf = 0
    nb = 0

    def emit(code, buf, nb):
        buf |= code << nb
        nb += n_bits
        while nb >= 8:
            out.append(buf & 0xFF)
            buf >>= 8
            nb -= 8
        return buf, nb

    buf, nb = emit(clear, buf, nb)
    it = iter(data)
    try:
        ent = next(it)
    except StopIteration:
        ent = None
    if ent is not None:
        for c in it:
            key = (ent << 8) | c
            v = table.get(key)
            if v is not None:
                ent = v
                continue
            buf, nb = emit(ent, buf, nb)
            if free > maxcode:
                n_bits += 1
                maxcode = 4096 if n_bits == 12 else (1 << n_bits) - 1
            ent = c
            if free < 4096:
                table[key] = free
                free += 1
            else:
                buf, nb = emit(clear, buf, nb)
                table.clear()
                free = clear + 2
                n_bits = init_bits
                maxcode = (1 << n_bits) - 1
        buf, nb = emit(ent, buf, nb)
        if free > maxcode and n_bits < 12:
            n_bits += 1
            maxcode = 4096 if n_bits == 12 else (1 << n_bits) - 1
    buf, nb = emit(eoi, buf, nb)
    if nb > 0:
        out.append(buf & 0xFF)
    return bytes(out)


def _blocks(data):
    out = bytearray()
    for i in range(0, len(data), 255):
        chunk = data[i:i + 255]
        out.append(len(chunk))
        out += chunk
    out.append(0)
    return bytes(out)


def write_gif(path, width, height, palette, frames, loop=0):
    """palette: 256 (r, g, b) tuples.
    frames: list of (x, y, w, h, indices_bytes, delay_centiseconds)."""
    pal = list(palette) + [(0, 0, 0)] * (256 - len(palette))
    with open(path, "wb") as f:
        f.write(b"GIF89a")
        f.write(struct.pack("<HHBBB", width, height, 0xF7, 0, 0))
        f.write(bytes(v for c in pal[:256] for v in c))
        # loop forever
        f.write(b"\x21\xFF\x0BNETSCAPE2.0\x03\x01" + struct.pack("<H", loop) + b"\x00")
        for (x, y, w, h, idx, delay) in frames:
            # graphic control: disposal 1 (keep), no transparency
            f.write(b"\x21\xF9\x04" + bytes([0x04]) + struct.pack("<H", delay) + b"\x00\x00")
            f.write(b"\x2C" + struct.pack("<HHHHB", x, y, w, h, 0))
            f.write(bytes([8]))
            f.write(_blocks(lzw_encode(idx, 8)))
        f.write(b"\x3B")


def animate(pictures, path, k=3, delay=8, hold=60):
    """A looping GIF of a run of pictures (each a list of rows of (r, g, b)), every pixel shown
    k times bigger. delay: centiseconds a picture; hold: extra on the last, before it loops."""
    from collections import Counter
    counts = Counter()
    for pic in pictures:
        for row in pic:
            counts.update(row)
    if len(counts) <= 256:
        palette = list(counts)
        lookup = {c: i for i, c in enumerate(palette)}
    else:
        palette = median_cut(counts, 256)
        lookup = {c: min(range(len(palette)), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, palette[i])))
                  for c in counts}
    W, H = len(pictures[0][0]) * k, len(pictures[0]) * k
    out, prev = [], None
    for pic in pictures:
        rows = []
        for row in pic:
            rows += [bytes(lookup[c] for c in row for _ in range(k))] * k
        if prev is None:
            x0, y0, x1, y1 = 0, 0, W - 1, H - 1
        else:
            changed = [y for y in range(H) if rows[y] != prev[y]]
            if not changed:                              # nothing moved: hold the last one longer
                out[-1][5] += delay
                continue
            y0, y1 = changed[0], changed[-1]
            x0 = min(next(x for x in range(W) if rows[y][x] != prev[y][x]) for y in changed)
            x1 = max(next(x for x in range(W - 1, -1, -1) if rows[y][x] != prev[y][x]) for y in changed)
        prev = rows
        out.append([x0, y0, x1 - x0 + 1, y1 - y0 + 1, b"".join(r[x0:x1 + 1] for r in rows[y0:y1 + 1]), delay])
    out[-1][5] += hold
    write_gif(path, W, H, palette, [tuple(f) for f in out])


def median_cut(counts, n=256):
    """Reduce a {colour: count} histogram to n colours."""
    boxes = [list(counts.items())]
    while len(boxes) < n:
        # split the box with the widest channel range (weighted by size)
        best, best_score, best_ch = None, -1, 0
        for i, box in enumerate(boxes):
            if len(box) < 2:
                continue
            for ch in range(3):
                vals = [c[ch] for c, _ in box]
                score = (max(vals) - min(vals)) * len(box) ** 0.5
                if score > best_score:
                    best, best_score, best_ch = i, score, ch
        if best is None:
            break
        box = sorted(boxes.pop(best), key=lambda cc: cc[0][best_ch])
        total = sum(k for _, k in box)
        acc, cut = 0, 1
        for j, (_, k) in enumerate(box):
            acc += k
            if acc >= total / 2:
                cut = max(1, min(len(box) - 1, j + 1))
                break
        boxes += [box[:cut], box[cut:]]
    palette = []
    for box in boxes:
        total = sum(k for _, k in box)
        palette.append(tuple(int(round(sum(c[ch] * k for c, k in box) / total)) for ch in range(3)))
    return palette
