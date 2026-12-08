#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sprite Sheet Generator - 序列帧合成工具（简洁版）
==================================================
将文件夹内 PNG 序列帧组合成一张大图。

用法:
  python sprite_sheet_gen.py <输入目录> [选项]

选项:
  --rows R         行数（默认: 0 自动）
  --cols C         列数（默认: 0 自动）
  --output FILE    输出路径（默认: 输入目录下 combined.png）
  --padding P      帧间距像素（默认: 0）
  --prefix STR     文件名前缀过滤
  --max-width  W   最大宽度，超出等比缩放（默认: 4096）
  --max-height H   最大高度，超出等比缩放（默认: 4096）
  --no-scale       不缩放，保持原始分辨率
  --format FMT     输出格式: png / jpg（默认: png）
  --quality Q      JPG 质量 1-100（默认: 95）
  --bg R G B       背景色 RGB 0-255（默认: 0 0 0）

示例:
  python sprite_sheet_gen.py "F:\AE\输出素材\Day\SJHB_Water\白天水输出开发"
  python sprite_sheet_gen.py "文件夹" --rows 9 --cols 9
  python sprite_sheet_gen.py "文件夹" --rows 9 --cols 9 --padding 2
  python sprite_sheet_gen.py "文件夹" --rows 9 --cols 9 --max-width 8192 --no-scale
"""

import os
import sys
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


def create_sprite_sheet(
    input_dir, output_path,
    rows=0, cols=0, padding=0, prefix=None,
    max_width=4096, max_height=4096, no_scale=False,
    fmt='png', quality=95, bg_color=(0, 0, 0),
):
    png_files = get_png_files(input_dir, prefix)
    n = len(png_files)

    if n == 0:
        print(f"[ERROR] No PNG files found in: {input_dir}")
        return

    first = Image.open(os.path.join(input_dir, png_files[0]))
    fw, fh = first.size
    first.close()

    print(f"Found {n} frames, each {fw} x {fh}")

    # --- 行列计算 ---
    if rows > 0 and cols > 0:
        pass
    elif rows > 0:
        cols = (n + rows - 1) // rows
    elif cols > 0:
        rows = (n + cols - 1) // cols
    else:
        import math
        cols = int(math.ceil(math.sqrt(n)))
        rows = (n + cols - 1) // cols

    # --- 缩放 ---
    out_w = cols * fw + (cols - 1) * padding
    out_h = rows * fh + (rows - 1) * padding

    scale = 1.0
    if not no_scale:
        if out_w > max_width:
            scale = max_width / out_w
        if out_h > max_height:
            scale = min(scale, max_height / out_h)
        if scale < 1.0:
            fw = int(fw * scale)
            fh = int(fh * scale)
            out_w = cols * fw + (cols - 1) * padding
            out_h = rows * fh + (rows - 1) * padding
            print(f"Scaled: scale={scale:.3f}, frame={fw}x{fh}")
            print(f"Output: {out_w} x {out_h}")

    print(f"Grid: {rows} rows x {cols} cols")
    print(f"Output size: {out_w} x {out_h}")

    # --- 画布 ---
    canvas = Image.new('RGBA', (out_w, out_h), (0, 0, 0, 0))

    # --- 贴帧 ---
    for i, filename in enumerate(png_files):
        row = i // cols
        col = i % cols
        x = col * (fw + padding)
        y = row * (fh + padding)

        img = Image.open(os.path.join(input_dir, filename))
        if img.mode != 'RGBA':
            img = img.convert('RGBA')

        if scale < 1.0:
            nw = int(img.width * scale)
            nh = int(img.height * scale)
            img = img.resize((nw, nh), Image.LANCZOS)

        canvas.paste(img, (x, y))
        img.close()

        if (i + 1) % 20 == 0 or i == n - 1:
            print(f"Progress: {i + 1}/{n}")

    # --- 保存 ---
    fmt_lower = fmt.lower()
    if fmt_lower in ('jpg', 'jpeg'):
        bg = Image.new('RGB', (out_w, out_h), bg_color)
        bg.paste(canvas, mask=canvas.split()[3])
        bg.save(output_path, 'JPEG', quality=quality)
    else:
        canvas.save(output_path, 'PNG')

    size_kb = os.path.getsize(output_path) / 1024
    size_str = f"{size_kb/1024:.1f} MB" if size_kb > 1024 else f"{size_kb:.0f} KB"
    print(f"\n[Done] Saved: {output_path}")
    print(f"  Frames: {n}, Size: {size_str}")


def main():
    parser = argparse.ArgumentParser(description='Sprite Sheet Generator')
    parser.add_argument('input_dir', help='Directory of PNG sequence frames')
    parser.add_argument('--rows', type=int, default=0, help='Rows (0=auto)')
    parser.add_argument('--cols', type=int, default=0, help='Cols (0=auto)')
    parser.add_argument('--output', '-o', type=str, default=None, help='Output path')
    parser.add_argument('--padding', '-p', type=int, default=0, help='Padding pixels')
    parser.add_argument('--prefix', type=str, default=None, help='Filename prefix filter')
    parser.add_argument('--max-width', type=int, default=4096, help='Max width (default 4096)')
    parser.add_argument('--max-height', type=int, default=4096, help='Max height (default 4096)')
    parser.add_argument('--no-scale', action='store_true', help='Disable auto-scaling')
    parser.add_argument('--format', type=str, default='png', help='Output format: png / jpg')
    parser.add_argument('--quality', type=int, default=95, help='JPEG quality (default 95)')
    parser.add_argument('--bg', type=int, nargs=3, default=[0, 0, 0],
                        metavar=('R', 'G', 'B'), help='Background R G B (default 0 0 0)')

    args = parser.parse_args()

    if not os.path.isdir(args.input_dir):
        print(f"[ERROR] Directory not found: {args.input_dir}")
        sys.exit(1)

    if args.output is None:
        args.output = os.path.join(args.input_dir, 'combined.png')

    create_sprite_sheet(
        input_dir=args.input_dir,
        output_path=args.output,
        rows=args.rows,
        cols=args.cols,
        padding=args.padding,
        prefix=args.prefix,
        max_width=args.max_width,
        max_height=args.max_height,
        no_scale=args.no_scale,
        fmt=args.format,
        quality=args.quality,
        bg_color=tuple(args.bg),
    )


if __name__ == '__main__':
    main()
