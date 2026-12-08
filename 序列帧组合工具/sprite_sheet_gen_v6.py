#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sprite Sheet Generator v6 — 自定义单帧分辨率
=====================================================
在 v5（自定义几张 × 五个尺寸）的基础上新增：
  指定单帧分辨率，所有帧先缩放到该分辨率，再按网格组合。

帧分辨率可选：
  --frame W H   指定单帧分辨率（例如 512 512、256 256）
                不指定时沿用 v5 行为（保持原始分辨率，放不下时自动等比缩放）。

用法:
  python sprite_sheet_gen_v6.py <输入目录> [选项]

核心参数:
  --sheets N     分成几张（0=自动，默认: 1）
  --size S       画布预设: 4096|2048|1024|512|256（默认: 4096）
  --all-sizes    生成全部五个尺寸
  --canvas W H   自定义画布
  --frame W H    单帧分辨率（不指定 = 原始分辨率）

其他:
  --name STR     输出文件名前缀（默认: spritesheet）
  --output FILE  输出路径
  --prefix STR   输入文件名前缀过滤
  --format FMT   输出格式: png / jpg（默认: png）
  --bg R G B     背景色 RGB（默认: 0 0 0）

示例:
  python sprite_sheet_gen_v6.py "文件夹" --size 4096 --frame 512 512
  python sprite_sheet_gen_v6.py "文件夹" --all-sizes --sheets 2 --frame 256 256
  python sprite_sheet_gen_v6.py "文件夹" --size 2048 --frame 100 100 --sheets 3
"""

import os
import sys
import math
import argparse
from PIL import Image


def get_png_files(input_dir, prefix=None):
    files = []
    for f in os.listdir(input_dir):
        if f.lower().endswith('.png'):
            if prefix is None or f.startswith(prefix):
                files.append(f)
    files.sort()
    return files


def find_best_grid(n, canvas_w, canvas_h, fw, fh, allow_scale=True):
    best = None
    for cols in range(1, n + 1):
        rows = (n + cols - 1) // cols
        if not allow_scale:
            if fw * cols > canvas_w or fh * rows > canvas_h:
                continue
            cell_w = canvas_w // cols
            cell_h = canvas_h // rows
            out_fw, out_fh = fw, fh
            scale = 1.0
        else:
            cell_w = canvas_w // cols
            cell_h = canvas_h // rows
            if cell_w <= 0 or cell_h <= 0:
                continue
            scale = min(cell_w / fw, cell_h / fh)
            out_fw = max(1, int(fw * scale))
            out_fh = max(1, int(fh * scale))
        score = out_fw * out_fh
        if best is None or score > best[7]:
            best = (rows, cols, cell_w, cell_h, out_fw, out_fh, scale < 1.0, score)
    return best


def build_sheet(input_dir, png_files_subset, canvas_w, canvas_h,
                cols, rows, cell_w, cell_h, fw, fh):
    pad_x = (cell_w - fw) // 2
    pad_y = (cell_h - fh) // 2
    total_cells = rows * cols
    count = len(png_files_subset)
    out_img = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    for i, filename in enumerate(png_files_subset):
        if i >= total_cells:
            break
        row = i // cols
        col = i % cols
        x = col * cell_w + pad_x
        y = row * cell_h + pad_y
        img = Image.open(os.path.join(input_dir, filename))
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        if fw != img.width or fh != img.height:
            img = img.resize((fw, fh), Image.LANCZOS)
        out_img.paste(img, (x, y))
        img.close()
    return out_img


def generate(input_dir, png_files, n, frame_w, frame_h, fixed_frame,
             canvas_w, canvas_h, num_sheets,
             out_base, ext, fmt, quality, bg_color):
    """生成指定画布尺寸的所有 sheet"""

    max_cols = canvas_w // frame_w
    max_rows = canvas_h // frame_h
    max_per_sheet = max_cols * max_rows

    per_sheet = math.ceil(n / num_sheets)
    if fixed_frame:
        allow_scale = False
    else:
        allow_scale = per_sheet > max_per_sheet

    frame_src = "custom" if fixed_frame else "original"
    print(f"Frames       : {n}")
    print(f"Frame size   : {frame_w} x {frame_h}  ({frame_src})")
    print(f"Canvas       : {canvas_w} x {canvas_h}")
    print(f"Max/sheet    : {max_per_sheet}  ({max_rows}r x {max_cols}c)")
    print(f"Sheets       : {num_sheets}")
    print(f"Per sheet    : {per_sheet} frames", end='')
    if fixed_frame:
        print(f"  (fixed resolution)")
    elif allow_scale:
        print(f"  (need scaling)")
    else:
        print(f"  (original resolution)")
    print()

    best = find_best_grid(per_sheet, canvas_w, canvas_h, frame_w, frame_h, allow_scale)
    if best is None:
        print("[ERROR] Cannot fit. Frame is larger than canvas, or too many frames.")
        print("        Try a smaller frame, more sheets, or a larger canvas.")
        return
    rows, cols, cell_w, cell_h, fw, fh, scaled, _ = best

    print(f"Layout       : {rows} rows x {cols} cols  = {rows*cols} cells per sheet")
    print(f"Cell         : {cell_w} x {cell_h} px")
    print(f"Frame        : {fw} x {fh} px", end='')
    if fixed_frame:
        print(f"  (custom)")
    elif scaled:
        print(f"  (scaled)")
    else:
        print(f"  (original)")
    print()

    # 逐张生成
    for sheet_idx in range(num_sheets):
        start = sheet_idx * per_sheet
        subset = png_files[start:start + per_sheet]
        if len(subset) < per_sheet:
            pad_count = per_sheet - len(subset)
            subset = subset + [subset[-1]] * pad_count

        sheet_no = sheet_idx + 1
        sn = f"{sheet_no:02d}of{num_sheets:02d}"
        out_path = f"{out_base}_{canvas_w}x{canvas_h}_{cols}colsx{rows}rows_cell{cell_w}x{cell_h}_frame{fw}x{fh}_{sn}.{ext}"

        print(f"Sheet {sheet_no}/{num_sheets}: {len(subset)} frames")
        out_img = build_sheet(input_dir, subset, canvas_w, canvas_h,
                              cols, rows, cell_w, cell_h, fw, fh)

        if fmt.lower() in ('jpg', 'jpeg'):
            bg = Image.new('RGB', (canvas_w, canvas_h), bg_color)
            bg.paste(out_img, mask=out_img.split()[3])
            bg.save(out_path, 'JPEG', quality=quality)
        else:
            out_img.save(out_path, 'PNG')

        size_kb = os.path.getsize(out_path) / 1024
        size_str = f"{size_kb/1024:.1f} MB" if size_kb > 1024 else f"{size_kb:.0f} KB"
        print(f"  -> {out_path}")
        print(f"     {size_str}")
        print()

    print(f"  [Unity: Cell Size {cell_w}x{cell_h}, Columns {cols}, Rows {rows}]")
    return rows, cols, cell_w, cell_h, fw, fh, scaled


def main():
    parser = argparse.ArgumentParser(
        description='Sprite Sheet Generator v6 - Custom Frame Resolution',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('input_dir', help='Directory of PNG sequence frames')
    parser.add_argument('--sheets', type=int, default=1,
                        help='Number of sheets (0=auto, default: 1)')
    parser.add_argument('--size', type=int, default=4096,
                        choices=[256, 512, 1024, 2048, 4096],
                        help='Canvas preset (default: 4096)')
    parser.add_argument('--all-sizes', action='store_true',
                        help='Generate ALL five sizes (4096+2048+1024+512+256)')
    parser.add_argument('--canvas', type=int, nargs=2, default=None,
                        metavar=('W', 'H'), help='Custom canvas (overrides --size)')
    parser.add_argument('--frame', type=int, nargs=2, default=None,
                        metavar=('W', 'H'),
                        help='Single frame resolution (default: original)')
    parser.add_argument('--name', '-n', type=str, default='spritesheet',
                        help='Output filename prefix')
    parser.add_argument('--output', '-o', type=str, default=None,
                        help='Output path')
    parser.add_argument('--prefix', type=str, default=None,
                        help='Input filename prefix filter')
    parser.add_argument('--format', type=str, default='png',
                        help='Output format: png / jpg')
    parser.add_argument('--quality', type=int, default=95,
                        help='JPEG quality (default 95)')
    parser.add_argument('--bg', type=int, nargs=3, default=[0, 0, 0],
                        metavar=('R', 'G', 'B'), help='Background R G B')

    args = parser.parse_args()

    input_dir = args.input_dir
    if not os.path.isdir(input_dir):
        print(f"[ERROR] Directory not found: {input_dir}")
        sys.exit(1)

    png_files = get_png_files(input_dir, args.prefix)
    n = len(png_files)
    if n == 0:
        print(f"[ERROR] No PNG files found in: {input_dir}")
        return

    first = Image.open(os.path.join(input_dir, png_files[0]))
    orig_fw, orig_fh = first.size
    first.close()

    # 确定单帧分辨率
    if args.frame:
        frame_w, frame_h = args.frame[0], args.frame[1]
        if frame_w <= 0 or frame_h <= 0:
            print("[ERROR] Frame width/height must be > 0")
            return
        fixed_frame = True
    else:
        frame_w, frame_h = orig_fw, orig_fh
        fixed_frame = False

    # 确定画布尺寸列表
    if args.canvas:
        sizes = [(args.canvas[0], args.canvas[1])]
    elif args.all_sizes:
        sizes = [(4096, 4096), (2048, 2048), (1024, 1024), (512, 512), (256, 256)]
    else:
        sizes = [(args.size, args.size)]

    # 确定张数
    if args.sheets == 0:
        max_cols = (sizes[0][0]) // frame_w
        max_rows = (sizes[0][1]) // frame_h
        max_per = max_cols * max_rows
        num_sheets = math.ceil(n / max_per) if max_per > 0 else 1
        print(f"Auto sheets = {num_sheets}  (max {max_per} frames/sheet)")
    else:
        num_sheets = args.sheets

    print()

    ext = 'jpg' if args.format.lower() in ('jpg', 'jpeg') else 'png'
    fmt = args.format
    quality = args.quality
    bg_color = tuple(args.bg)

    # 输出目录
    if args.output:
        out_base = args.output
        out_dir = os.path.dirname(out_base)
    else:
        out_dir = os.path.join(input_dir, 'output_v6')
        os.makedirs(out_dir, exist_ok=True)
        out_base = os.path.join(out_dir, args.name)

    # 逐个尺寸生成
    for idx, (cw, ch) in enumerate(sizes):
        if len(sizes) > 1:
            print(f"====== [{idx+1}/{len(sizes)}] Canvas: {cw} x {ch} ======")
            print()
        generate(input_dir, png_files, n, frame_w, frame_h, fixed_frame,
                 cw, ch, num_sheets,
                 out_base, ext, fmt, quality, bg_color)

    # 总结
    print("=" * 54)
    print(f"  Done! {len(sizes)} size(s) x {num_sheets} sheet(s) each")
    print(f"  Folder: {out_dir}")
    print()
    print(f"  Frame resolution: {frame_w} x {frame_h} ({'custom' if fixed_frame else 'original'})")
    print(f"  Names: {args.name}_{{canvas}}x{{canvas}}_{{cols}}colsx{{rows}}rows_cell{{w}}x{{h}}_frame{{fw}}x{{fh}}_01of{num_sheets:02d}.{ext}")
    print("=" * 54)

    # info
    info_path = os.path.join(out_dir, 'slice_info.txt')
    with open(info_path, 'w', encoding='utf-8') as f:
        f.write(f"Sheets per size: {num_sheets}\n")
        f.write(f"Sizes generated: {[f'{w}x{h}' for w, h in sizes]}\n")
        f.write(f"Frames: {n}\n")
        f.write(f"Original frame: {orig_fw} x {orig_fh}\n")
        f.write(f"Frame resolution: {frame_w} x {frame_h} ({'custom' if fixed_frame else 'original'})\n")
    print(f"  Info: {info_path}")


if __name__ == '__main__':
    main()
