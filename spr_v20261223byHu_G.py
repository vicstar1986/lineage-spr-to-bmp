#!/usr/bin/env python3
"""
spr_v20261223byHu_G.py - Universal Lineage 1 SPR to BMP555 / SFD converter
by Hu & G (2026-12-23)

100% compatible with original spr.exe output format (7573 / 風荒龍):
  - <stem>-a.bmp        : 58-byte 1x1 dummy RGB555 BMP (transparent key 0x7C00)
  - <stem>-000.bmp ...  : 16-bit RGB555 BMP with 0x7C00 transparent red background
  - <stem>.sfd          : CRLF tab-delimited descriptor (cp950 encoded):
                            <count>
                            <stem>-a.bmp
                            <x1>\t<y1>\t<stem>-000.bmp\tCHARACTER

Supports:
  - Palette-indexed RGB555 SPR (0xFF <count>: 32, 153, 240, 256 colors, etc.)
  - Direct 16-bit RGB555 SPR (no palette header)
  - Non-ASCII / Traditional Chinese filenames (cp950 output in .sfd)
  - Automatic pixel-bounds fallback when SPR header bounding box is altered

Usage:
  python spr_v20261223byHu_G.py 4218-0.spr
  python spr_v20261223byHu_G.py 4218-0.spr -o out_dir
  python spr_v20261223byHu_G.py *.spr -o out_dir
  python spr_v20261223byHu_G.py folder_path -o out_dir
"""
import argparse
import glob
import os
import struct
import sys

TRANSPARENT_555 = 0x7C00


def to_screen(tx, ty):
    """Exact Lineage 1 SPR staggered isometric tile-to-pixel offset."""
    return 24 * ((tx + 1) // 2 + ty), -12 * (tx // 2 - ty)


def save_bmp555(path, width, height, grid_rgb555, bg=TRANSPARENT_555, bi_size_image_zero=True):
    """Write uncompressed 16-bit RGB555 BMP (BI_RGB=0, bottom-up, 4-byte aligned)."""
    row_bytes = width * 2
    pad = (4 - (row_bytes % 4)) % 4
    stride = row_bytes + pad
    img_size = stride * height
    file_size = 54 + img_size

    buf = bytearray()
    buf += struct.pack('<2sIHHI', b'BM', file_size, 0, 0, 54)
    buf += struct.pack(
        '<IIIHHIIIIII',
        40, width, height, 1, 16, 0,
        0 if bi_size_image_zero else img_size,
        0, 0, 0, 0,
    )
    for y in range(height - 1, -1, -1):
        for x in range(width):
            buf += struct.pack('<H', grid_rgb555.get((x, y), bg) & 0x7FFF)
        if pad:
            buf += b'\x00' * pad
    with open(path, 'wb') as f:
        f.write(buf)


def save_dummy_bmp(path):
    """Write exact 58-byte 1x1 0x7C00 dummy BMP matching spr.exe output."""
    save_bmp555(path, 1, 1, {(0, 0): TRANSPARENT_555}, bg=TRANSPARENT_555, bi_size_image_zero=True)


def parse_spr(path):
    with open(path, 'rb') as f:
        data = f.read()

    pos = 0
    palette = None
    n_colors = 0
    if data[pos] == 0xFF:
        pal_count = data[pos + 1]
        n_colors = 256 if pal_count == 0 else pal_count
        palette = struct.unpack_from(f'<{n_colors}H', data, pos + 2)
        pos += 2 + n_colors * 2

    n_frames = data[pos]
    pos += 1

    frames = []
    for _ in range(n_frames):
        x1, y1, x2, y2 = struct.unpack_from('<hhhh', data, pos)
        pos += 8
        unk = struct.unpack_from('<bbBB', data, pos)
        pos += 4
        block_count = struct.unpack_from('<H', data, pos)[0]
        pos += 2
        blocks = []
        for _ in range(block_count):
            tx, ty, mask, bid = struct.unpack_from('<bbBH', data, pos)
            pos += 5
            blocks.append((tx, ty, mask, bid))
        frames.append((x1, y1, x2, y2, unk, blocks))

    num_imgs = struct.unpack_from('<I', data, pos)[0]
    pos += 4
    offsets = list(struct.unpack_from(f'<{num_imgs}I', data, pos))
    pos += num_imgs * 4

    if pos + 4 <= len(data):
        total_data_len = struct.unpack_from('<I', data, pos)[0]
        if pos + 4 + total_data_len == len(data):
            pos += 4
        elif pos + total_data_len == len(data):
            pass
        elif palette is not None:
            pos += 4

    img_base = pos
    offsets.append(len(data) - img_base)

    def decode_block(bid):
        start = img_base + offsets[bid]
        end = img_base + offsets[bid + 1]
        p = start
        if p + 4 > end:
            return []
        bx, by, bw, bh = data[p], data[p + 1], data[p + 2], data[p + 3]
        p += 4
        pixels = []
        for row in range(bh):
            if p >= end:
                break
            segs = data[p]
            p += 1
            cx = bx
            for _ in range(segs):
                if p + 2 > end:
                    break
                skip = data[p]
                run = data[p + 1]
                p += 2
                cx += skip // 2
                for k in range(run):
                    if palette is not None:
                        if p >= end:
                            break
                        cidx = data[p]
                        p += 1
                        val = palette[cidx] & 0x7FFF
                    else:
                        if p + 2 > end:
                            break
                        val = struct.unpack_from('<H', data, p)[0] & 0x7FFF
                        p += 2
                    pixels.append((cx + k, by + row, val))
                cx += run
        return pixels

    return (palette is not None, n_colors), frames, decode_block


def decode_file(path, out_dir, bg=TRANSPARENT_555):
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    (has_pal, n_colors), frames, decode_block = parse_spr(path)

    # 1. Exact 58-byte dummy anchor BMP (<stem>-a.bmp)
    dummy_name = f"{stem}-a.bmp"
    save_dummy_bmp(os.path.join(out_dir, dummy_name))

    # 2. SFD header matching spr.exe / 7573 format
    sfd_lines = [str(len(frames)), dummy_name]
    all_ok = True

    for fi, (x1, y1, x2, y2, unk, blocks) in enumerate(frames):
        bmp_name = f"{stem}-{fi:03d}.bmp"

        raw_px = []
        for tx, ty, mask, bid in blocks:
            ox, oy = to_screen(tx, ty)
            for px, py, val555 in decode_block(bid):
                raw_px.append((ox + px, oy + py, val555))

        if not raw_px:
            save_dummy_bmp(os.path.join(out_dir, bmp_name))
            sfd_lines.append(f"{x1}\t{y1}\t{bmp_name}\tCHARACTER")
            continue

        mnx = min(p[0] for p in raw_px)
        mxx = max(p[0] for p in raw_px)
        mny = min(p[1] for p in raw_px)
        mxy = max(p[1] for p in raw_px)

        exact = (mnx == x1 and mny == y1 and mxx + 1 == x2 and mxy + 1 == y2)
        if not exact:
            all_ok = False
        bx1 = x1 if exact else mnx
        by1 = y1 if exact else mny
        w = (x2 - x1) if exact else (mxx - mnx + 1)
        h = (y2 - y1) if exact else (mxy - mny + 1)

        grid555 = {}
        for rx, ry, val555 in raw_px:
            sx = rx - bx1
            sy = ry - by1
            if 0 <= sx < w and 0 <= sy < h:
                grid555[(sx, sy)] = val555

        save_bmp555(os.path.join(out_dir, bmp_name), w, h, grid555, bg=bg)
        sfd_lines.append(f"{bx1}\t{by1}\t{bmp_name}\tCHARACTER")

    # Use cp950 (Windows Traditional Chinese) so Chinese filenames do not crash
    sfd_bytes = ('\r\n'.join(sfd_lines) + '\r\n').encode('cp950', errors='replace')
    with open(os.path.join(out_dir, f"{stem}.sfd"), 'wb') as f:
        f.write(sfd_bytes)

    mode = f"PAL{n_colors}" if has_pal else "RGB555"
    status = "EXACT" if all_ok else "CHECK"
    print(f"[OK] {os.path.basename(path)} -> {len(frames)} frames ({mode}, bounds={status})")
    return len(frames), all_ok


def main():
    parser = argparse.ArgumentParser(
        description="Lineage 1 SPR -> BMP555 / SFD converter (by Hu & G, spr.exe compatible)"
    )
    parser.add_argument('inputs', nargs='+', help=".spr files, glob patterns, or folders")
    parser.add_argument('-o', '--out', default='.', help="Output directory")
    args = parser.parse_args()

    targets = []
    for item in args.inputs:
        if os.path.isdir(item):
            targets.extend(sorted(glob.glob(os.path.join(item, '*.spr'))))
            targets.extend(sorted(glob.glob(os.path.join(item, '*.SPR'))))
        elif any(ch in item for ch in '*?[]'):
            targets.extend(sorted(glob.glob(item)))
        elif os.path.isfile(item):
            targets.append(item)
        else:
            print(f"[SKIP] Not found: {item}", file=sys.stderr)

    seen = set()
    uniq = []
    for t in targets:
        ap = os.path.abspath(t)
        if ap not in seen:
            seen.add(ap)
            uniq.append(t)

    if not uniq:
        print("No .spr files found.", file=sys.stderr)
        sys.exit(1)

    for t in uniq:
        try:
            decode_file(t, args.out)
        except Exception as e:
            print(f"[ERR] {t}: {e}", file=sys.stderr)


if __name__ == '__main__':
    main()
