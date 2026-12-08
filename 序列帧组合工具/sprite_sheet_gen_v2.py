#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sprite Sheet Generator v2 - 序列帧合成工具（进阶版）
=====================================================
将文件夹内 PNG 序列帧整齐排入指定画布（默认 4096x4096）。
支持两种模式：

  【普通模式】居中排列，可控间距/边距，适合预览
  【Unity 模式】零边距零间距，从 (0,0) 完美网格对齐，直接切片

用法:
  python sprite_sheet_gen_v2.py <输入目录> [选项]

核心参数:
  --canvas W H     画布尺寸（默认: 4096 4096）
  --rows R         行数（默认: 自动计算最佳布局）
  --cols C         列数（默认: 自动计算最佳布局）
  --padding P      帧与帧之间的间距，像素（默认: 2）
  --margin M       四周边距，像素（默认: 2）
  --unity           Unity 模式：margin=0, padding=0, 从(0,0)开始完美网格

其他选项:
  --output FILE    输出路径（默认: 输入目录/output/combined.png）
  --prefix STR     文件名前缀过滤
  --no-scale       禁止缩放，保持原始分辨率
  --format FMT     输出格式: png / jpg（默认: png）
  --quality Q      JPG 质量 1-100（默认: 95）
  --bg R G B       背景色 RGB 0-255（默认: 0 0 0）

示例:
  python sprite_sheet_gen_v2.py "文件夹" --padding 4 --margin 8
  python sprite_sheet_gen_v2.py "文件夹" --unity
  python sprite_sheet_gen_v2.py "文件夹" --unity --rows 9 --cols 9
  python sprite_sheet_gen_v2.py "文件夹" --unity --canvas 8192 8192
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


def find_best_grid(n, canvas_w, canvas_h, fw, fh, padding, margin):
    """
    枚举 rows x cols 组合，找到画布利用率最高的那个。
    """
    best = None  # (rows, cols, scaled_fw, scaled_fh, scale, used_w, used_h, score)

    avail_w = canvas_w - 2 * margin
    avail_h = canvas_h - 2 * margin

    for cols in range(1, n + 1):
        rows = (n + cols - 1) // cols

        frame_avail_w = (avail_w - (cols - 1) * padding) / cols
        frame_avail_h = (avail_h - (rows - 1) * padding) / rows

        if frame_avail_w <= 0 or frame_avail_h <= 0:
            continue

        scale = min(frame_avail_w / fw, frame_avail_h / fh)

        scaled_fw = max(1, int(fw * scale))
        scaled_fh = max(1, int(fh * scale))

        used_w = cols * scaled_fw + (cols - 1) * padding + 2 * margin
        used_h = rows * scaled_fh + (rows - 1) * padding + 2 * margin

        score = used_w * used_h

        if best is None or score > best[7]:
            best = (rows, cols, scaled_fw, scaled_fh, scale, used_w, used_h, score)

    return best


def create_sprite_sheet(
    input_dir, output_path,
    rows=0, cols=0,
    padding=2, margin=2,
    canvas_w=4096, canvas_h=4096,
    prefix=None, no_scale=False,
    fmt='png', quality=95, bg_color=(0, 0, 0),
    unity=False,
):
    png_files = get_png_files(input_dir, prefix)
    n = len(png_files)

    if n == 0:
        print(f"[ERROR] No PNG files found in: {input_dir}")
        return

    # --- Unity 模式：强制零间距零边距 ---
    if unity:
        padding = 0
        margin = 0
        print(f"[Unity Mode] padding=0, margin=0, grid starts at (0,0)")
        print()

    # 单帧原始尺寸
    first = Image.open(os.path.join(input_dir, png_files[0]))
    orig_fw, orig_fh = first.size
    first.close()

    print(f"Frames : {n}")
    print(f"Original frame : {orig_fw} x {orig_fh}")
    print(f"Canvas  : {canvas_w} x {canvas_h}")
    if not unity:
        print(f"Padding : {padding} px")
        print(f"Margin  : {margin} px")
    print()

    # --- 确定行列 + 帧尺寸 ---
    if rows > 0 and cols > 0:
        user_grid = True
    elif rows > 0:
        cols = (n + rows - 1) // rows
        user_grid = True
    elif cols > 0:
        rows = (n + cols - 1) // cols
        user_grid = True
    else:
        # 自动寻找最佳布局
        best = find_best_grid(n, canvas_w, canvas_h, orig_fw, orig_fh, padding, margin)
        if best is None:
            print("[ERROR] Cannot fit frames into canvas.")
            return
        rows, cols, fw, fh, scale, used_w, used_h, _ = best
        user_grid = False

    if user_grid:
        # 用户指定了行列，计算帧尺寸
        avail_w = canvas_w - 2 * margin - (cols - 1) * padding
        avail_h = canvas_h - 2 * margin - (rows - 1) * padding

        if no_scale:
            fw, fh = orig_fw, orig_fh
            scale = 1.0
        else:
            frame_avail_w = avail_w / cols
            frame_avail_h = avail_h / rows
            scale = min(frame_avail_w / orig_fw, frame_avail_h / orig_fh, 1.0)
            fw = int(orig_fw * scale)
            fh = int(orig_fh * scale)

        used_w = cols * fw + (cols - 1) * padding + 2 * margin
        used_h = rows * fh + (rows - 1) * padding + 2 * margin

    # --- 输出尺寸：始终使用完整画布（POT 对 GPU 友好） ---
    out_w = canvas_w
    out_h = canvas_h

    print(f"Grid    : {rows} rows x {cols} cols")
    if scale < 1.0:
        print(f"Frame   : {fw} x {fh}  (scale={scale:.4f})")
    else:
        print(f"Frame   : {fw} x {fh}")
    print(f"Output  : {out_w} x {out_h}")
    if not unity:
        print(f"Used    : {used_w} x {used_h}")
        print(f"Fill    : {used_w * used_h / (canvas_w * canvas_h) * 100:.1f}%")
    print()

    # --- 创建画布 ---
    canvas = Image.new('RGBA', (out_w, out_h), (0, 0, 0, 0))

    # --- 起始偏移 ---
    if unity:
        offset_x = 0
        offset_y = 0
    else:
        offset_x = (canvas_w - used_w) // 2 + margin
        offset_y = (canvas_h - used_h) // 2 + margin

    # --- 逐个贴入帧 ---
    for i, filename in enumerate(png_files):
        if i >= rows * cols:
            print(f"[WARN] Grid too small: {rows}x{cols}={rows*cols} < {n} frames, some skipped")
            break

        row = i // cols
        col = i % cols

        x = offset_x + col * (fw + padding)
        y = offset_y + row * (fh + padding)

        img = Image.open(os.path.join(input_dir, filename))
        if img.mode != 'RGBA':
            img = img.convert('RGBA')

        if scale < 1.0 and not no_scale:
            # 所有帧缩放到统一的 fw×fh
            img = img.resize((fw, fh), Image.LANCZOS)

        canvas.paste(img, (x, y))
        img.close()

        if (i + 1) % 20 == 0 or i == n - 1:
            print(f"Progress: {i + 1}/{n}")

    # --- 格式处理 ---
    fmt_lower = fmt.lower()
    if fmt_lower in ('jpg', 'jpeg'):
        bg = Image.new('RGB', (out_w, out_h), bg_color)
        bg.paste(canvas, mask=canvas.split()[3])
        bg.save(output_path, 'JPEG', quality=quality)
    else:
        canvas.save(output_path, 'PNG')

    # --- 输出信息 ---
    size_kb = os.path.getsize(output_path) / 1024
    size_str = f"{size_kb/1024:.1f} MB" if size_kb > 1024 else f"{size_kb:.0f} KB"

    print()
    print("=" * 50)
    print(f"  Output : {output_path}")
    print(f"  Frames : {n}  ({rows} rows x {cols} cols)")
    print(f"  Size   : {out_w} x {out_h}  |  {size_str}")
    print(f"  Frame  : {fw} x {fh} px")
    if unity:
        print()
        print(f"  [Unity Sprite Editor -> Slice -> Grid By Cell Size]")
        print(f"      Cell Size : {fw} x {fh}")
        print(f"      Columns   : {cols}")
        print(f"      Rows      : {rows}")
        print(f"      Pivot     : Center (or as needed)")
    else:
        print(f"  Gap    : {padding} px  |  Margin : {margin} px")
    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description='Sprite Sheet Generator v2 - Advanced',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('input_dir', help='Directory of PNG sequence frames')
    parser.add_argument('--canvas', type=int, nargs=2, default=[4096, 4096],
                        metavar=('W', 'H'), help='Canvas size (default: 4096 4096)')
    parser.add_argument('--rows', type=int, default=0, help='Rows (0=auto)')
    parser.add_argument('--cols', type=int, default=0, help='Cols (0=auto)')
    parser.add_argument('--padding', '-p', type=int, default=2,
                        help='Gap between frames in px (default: 2, ignored in --unity)')
    parser.add_argument('--margin', '-m', type=int, default=2,
                        help='Outer margin in px (default: 2, ignored in --unity)')
    parser.add_argument('--unity', action='store_true',
                        help='Unity mode: padding=0, margin=0, perfect grid from (0,0)')
    parser.add_argument('--output', '-o', type=str, default=None, help='Output path')
    parser.add_argument('--prefix', type=str, default=None, help='Filename prefix filter')
    parser.add_argument('--no-scale', action='store_true', help='Disable auto-scaling')
    parser.add_argument('--format', type=str, default='png', help='Output format: png / jpg')
    parser.add_argument('--quality', type=int, default=95, help='JPEG quality (default 95)')
    parser.add_argument('--bg', type=int, nargs=3, default=[0, 0, 0],
                        metavar=('R', 'G', 'B'), help='Background R G B (default: 0 0 0)')

    args = parser.parse_args()

    if not os.path.isdir(args.input_dir):
        print(f"[ERROR] Directory not found: {args.input_dir}")
        sys.exit(1)

    if args.output is None:
        ext = 'jpg' if args.format.lower() in ('jpg', 'jpeg') else 'png'
        suffix = '_unity' if args.unity else ''
        out_dir = os.path.join(args.input_dir, 'output')
        os.makedirs(out_dir, exist_ok=True)
        args.output = os.path.join(out_dir, f'combined{suffix}.{ext}')

    create_sprite_sheet(
        input_dir=args.input_dir,
        output_path=args.output,
        rows=args.rows,
        cols=args.cols,
        padding=args.padding,
        margin=args.margin,
        canvas_w=args.canvas[0],
        canvas_h=args.canvas[1],
        prefix=args.prefix,
        no_scale=args.no_scale,
        fmt=args.format,
        quality=args.quality,
        bg_color=tuple(args.bg),
        unity=args.unity,
    )


if __name__ == '__main__':
    main()
