#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sprite Sheet Generator v3 — 多尺寸适配 + 文件名标注切片信息
==============================================================
支持 4096 / 2048 / 1024 / 512 / 256 五个 POT 尺寸一键切换，
自动计算最佳行列，帧居中放入整除画布的单元格。
切片信息写入文件名和 .txt，图片本身保持纯净画布尺寸。

用法:
  python sprite_sheet_gen_v3.py <输入目录> [选项]

核心参数:
  --size S         画布预设: 4096 | 2048 | 1024 | 512 | 256
  --canvas W H     自定义画布（覆盖 --size）
  --rows R         行数（0=自动）
  --cols C         列数（0=自动）

其他:
  --output FILE    输出路径
  --prefix STR     文件名前缀过滤
  --format FMT     输出格式: png / jpg（默认: png）
  --bg R G B       背景色 RGB（默认: 0 0 0）

示例:
  python sprite_sheet_gen_v3.py "文件夹" --size 4096
  python sprite_sheet_gen_v3.py "文件夹" --size 2048
  python sprite_sheet_gen_v3.py "文件夹" --size 1024 --rows 9 --cols 9
  python sprite_sheet_gen_v3.py "文件夹" --canvas 8192 8192
"""

import os
import sys
import math
import argparse
from PIL import Image


# ============================================================
# 文件获取
# ============================================================

def get_png_files(input_dir, prefix=None):
    files = []
    for f in os.listdir(input_dir):
        if f.lower().endswith('.png'):
            if prefix is None or f.startswith(prefix):
                files.append(f)
    files.sort()
    return files


# ============================================================
# 自适应网格搜索
# ============================================================

def find_best_grid(n, canvas_w, canvas_h, orig_fw, orig_fh):
    """
    枚举 cols x rows 组合，找使帧面积最大的。
    单元格整除画布：cell_w = canvas_w // cols, cell_h = canvas_h // rows
    返回 (rows, cols, cell_w, cell_h, fw, fh, scale)
    """
    best = None  # (rows, cols, cell_w, cell_h, fw, fh, scale, score)

    for cols in range(1, n + 1):
        rows = (n + cols - 1) // cols

        cell_w = canvas_w // cols
        cell_h = canvas_h // rows

        if cell_w <= 0 or cell_h <= 0:
            continue

        scale = min(cell_w / orig_fw, cell_h / orig_fh)
        fw = max(1, int(orig_fw * scale))
        fh = max(1, int(orig_fh * scale))

        score = fw * fh

        if best is None or score > best[7]:
            best = (rows, cols, cell_w, cell_h, fw, fh, scale, score)

    return best


# ============================================================
# 主逻辑
# ============================================================

def create_sprite_sheet(
    input_dir, output_path,
    rows=0, cols=0,
    canvas_w=4096, canvas_h=4096,
    prefix=None,
    fmt='png', quality=95, bg_color=(0, 0, 0),
):
    png_files = get_png_files(input_dir, prefix)
    n = len(png_files)

    if n == 0:
        print(f"[ERROR] No PNG files found in: {input_dir}")
        return

    first = Image.open(os.path.join(input_dir, png_files[0]))
    orig_fw, orig_fh = first.size
    first.close()

    # --- 确定行列 + 单元格 ---
    if rows > 0 and cols > 0:
        user_grid = True
    elif rows > 0:
        cols = (n + rows - 1) // rows
        user_grid = True
    elif cols > 0:
        rows = (n + cols - 1) // cols
        user_grid = True
    else:
        user_grid = False

    if user_grid:
        cell_w = canvas_w // cols
        cell_h = canvas_h // rows
        scale = min(cell_w / orig_fw, cell_h / orig_fh, 1.0)
        fw = int(orig_fw * scale)
        fh = int(orig_fh * scale)
    else:
        best = find_best_grid(n, canvas_w, canvas_h, orig_fw, orig_fh)
        if best is None:
            print("[ERROR] Cannot fit frames into canvas.")
            return
        rows, cols, cell_w, cell_h, fw, fh, scale, _ = best

    # 帧在单元格内居中
    pad_x = (cell_w - fw) // 2
    pad_y = (cell_h - fh) // 2
    total_cells = rows * cols

    out_w = canvas_w
    out_h = canvas_h

    print(f"Frames   : {n}")
    print(f"Original : {orig_fw} x {orig_fh}")
    print(f"Canvas   : {canvas_w} x {canvas_h}")
    print(f"Grid     : {rows} rows x {cols} cols  ({total_cells} cells, {total_cells - n} empty)")
    print(f"Cell     : {cell_w} x {cell_h} px")
    print(f"Frame    : {fw} x {fh} px  (scale={scale:.4f})")
    print(f"Output   : {out_w} x {out_h}")
    print()

    # --- 创建画布 ---
    out_img = Image.new('RGBA', (out_w, out_h), (0, 0, 0, 0))

    # --- 逐个贴帧 ---
    for i, filename in enumerate(png_files):
        if i >= total_cells:
            print(f"[WARN] Grid too small, {n - i} frames skipped")
            break

        row = i // cols
        col = i % cols

        img = Image.open(os.path.join(input_dir, filename))
        if img.mode != 'RGBA':
            img = img.convert('RGBA')

        if scale < 1.0:
            img = img.resize((fw, fh), Image.LANCZOS)

        x = col * cell_w + pad_x
        y = row * cell_h + pad_y

        out_img.paste(img, (x, y))
        img.close()

        if (i + 1) % 20 == 0 or i == n - 1:
            print(f"Progress: {i + 1}/{n}")

    # --- 保存 ---
    fmt_lower = fmt.lower()
    if fmt_lower in ('jpg', 'jpeg'):
        bg = Image.new('RGB', (out_w, out_h), bg_color)
        bg.paste(out_img, mask=out_img.split()[3])
        bg.save(output_path, 'JPEG', quality=quality)
    else:
        out_img.save(output_path, 'PNG')

    # --- 输出信息 ---
    size_kb = os.path.getsize(output_path) / 1024
    size_str = f"{size_kb/1024:.1f} MB" if size_kb > 1024 else f"{size_kb:.0f} KB"

    print()
    print("=" * 54)
    print(f"  Output   : {output_path}")
    print(f"  Size     : {out_w} x {out_h}  |  {size_str}")
    print()
    print(f"  [Unity Sprite Editor -> Slice -> Grid By Cell Size]")
    print(f"      Cell Size : {cell_w} x {cell_h}")
    print(f"      Columns   : {cols}")
    print(f"      Rows      : {rows}")
    print("=" * 54)

    # 写 txt 信息文件
    info_path = os.path.splitext(output_path)[0] + '_slice_info.txt'
    with open(info_path, 'w', encoding='utf-8') as f:
        f.write(f"Canvas    : {canvas_w} x {canvas_h}\n")
        f.write(f"Grid      : {rows} rows x {cols} cols\n")
        f.write(f"Cell Size : {cell_w} x {cell_h}\n")
        f.write(f"Frame px  : {fw} x {fh}\n")
        f.write(f"Frames    : {n}\n")
        f.write(f"\nUnity Sprite Editor:\n")
        f.write(f"  Slice -> Grid By Cell Size\n")
        f.write(f"  Cell Size: {cell_w} x {cell_h}\n")
        f.write(f"  Columns: {cols}, Rows: {rows}\n")
    print(f"  Info     : {info_path}")


# ============================================================
# CLI
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description='Sprite Sheet Generator v3 - Multi-size + Filename Info',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('input_dir', help='Directory of PNG sequence frames')
    parser.add_argument('--size', type=int, default=4096,
                        choices=[256, 512, 1024, 2048, 4096],
                        help='Canvas preset (default: 4096)')
    parser.add_argument('--canvas', type=int, nargs=2, default=None,
                        metavar=('W', 'H'), help='Custom canvas (overrides --size)')
    parser.add_argument('--rows', type=int, default=0, help='Rows (0=auto)')
    parser.add_argument('--cols', type=int, default=0, help='Cols (0=auto)')
    parser.add_argument('--output', '-o', type=str, default=None, help='Output path')
    parser.add_argument('--prefix', type=str, default=None, help='Filename prefix filter')
    parser.add_argument('--format', type=str, default='png', help='Output format: png / jpg')
    parser.add_argument('--quality', type=int, default=95, help='JPEG quality (default 95)')
    parser.add_argument('--bg', type=int, nargs=3, default=[0, 0, 0],
                        metavar=('R', 'G', 'B'), help='Background R G B')

    args = parser.parse_args()

    if not os.path.isdir(args.input_dir):
        print(f"[ERROR] Directory not found: {args.input_dir}")
        sys.exit(1)

    if args.canvas:
        cw, ch = args.canvas
    else:
        cw = ch = args.size

    if args.output is None:
        ext = 'jpg' if args.format.lower() in ('jpg', 'jpeg') else 'png'
        out_dir = os.path.join(args.input_dir, 'output')
        os.makedirs(out_dir, exist_ok=True)

    # 先跑一次获取参数，用于文件名
    png_files = get_png_files(args.input_dir, args.prefix)
    n = len(png_files)
    first = Image.open(os.path.join(args.input_dir, png_files[0]))
    orig_fw, orig_fh = first.size
    first.close()

    if args.rows > 0 and args.cols > 0:
        calc_rows, calc_cols = args.rows, args.cols
    elif args.rows > 0:
        calc_rows, calc_cols = args.rows, (n + args.rows - 1) // args.rows
    elif args.cols > 0:
        calc_rows, calc_cols = (n + args.cols - 1) // args.cols, args.cols
    else:
        best = find_best_grid(n, cw, ch, orig_fw, orig_fh)
        if best is None:
            print("[ERROR] Cannot fit frames.")
            sys.exit(1)
        calc_rows, calc_cols, cell_w, cell_h, fw, fh, scale, _ = best
        # output 还没设置，继续
        cell_w = cw // calc_cols
        cell_h = ch // calc_rows

    # 计算 cell 尺寸用于文件名
    cell_w = cw // calc_cols
    cell_h = ch // calc_rows

    if args.output is None:
        args.output = os.path.join(
            out_dir,
            f'spritesheet_{cw}x{ch}_cell{cell_w}x{cell_h}_{calc_cols}colsx{calc_rows}rows.{ext}'
        )

    create_sprite_sheet(
        input_dir=args.input_dir,
        output_path=args.output,
        rows=args.rows,
        cols=args.cols,
        canvas_w=cw,
        canvas_h=ch,
        prefix=args.prefix,
        fmt=args.format,
        quality=args.quality,
        bg_color=tuple(args.bg),
    )


if __name__ == '__main__':
    main()
