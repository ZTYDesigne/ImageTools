#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Sprite Sheet Generator v7 — 精确切片 + 帧间 padding + 边缘 extrude
=====================================================
在 v4（等比缩放、精确切片）基础上新增：
  --padding N   每帧四周预留 N 像素透明 padding（默认 4，可自定义）。
  --extrude N   每帧边缘像素向外扩 N 像素（用边缘色填充 padding，
                解决 ASTC / 压缩导致的边缘毛刺，默认 0=关闭）。

解决两类问题：
  1. 帧间串色（帧与帧之间没有 padding，线性采样从相邻帧吸色）：
     --padding 在每帧四周留透明间隔（相邻帧间隔 = 2N）。
  2. 压缩毛刺（ASTC/ETC 等分块压缩把透明像素的 RGB 混进边缘）：
     --extrude 把边缘像素颜色外扩，让透明→不透明过渡区颜色连续，
     避免采样吸到黑/白产生毛刺。

其余与 v4 一致：
  4096 主布局算出最佳行列，其他尺寸按比例推导整数参数。
  画布、单元格严格匹配，Unity 切片一行不差。
  输入支持 PNG / JPG / JPEG。

用法:
  python sprite_sheet_gen_v7.py <输入目录> [选项]

核心参数:
  --size S         画布预设: 16384 | 8192 | 4096 | 2048 | 1024 | 512 | 256
  --canvas W H     自定义画布
  --rows R         行数（0=自动）
  --cols C         列数（0=自动）
  --padding N      每帧四周预留 N 像素透明 padding（默认 4，0=不预留）
  --extrude N      每帧边缘像素外扩 N 像素（默认 0=关闭，不能超过 padding）
  --premultiply    透明像素 RGB 归零（premultiplied alpha），配合 premultiplied shader 根治白边
  --bleed N        把边缘颜色向透明区扩散 N 像素（straight-alpha 抗黑边白边，默认 0=关闭）

其他:
  --output FILE    输出路径
  --prefix STR     文件名前缀过滤
  --format FMT     输出格式: png / jpg（默认: png）
  --bg R G B       背景色 RGB（默认: 0 0 0）
  --export-frames  同时把缩放后的单帧导出到 frames 子文件夹

示例:
  python sprite_sheet_gen_v7.py "文件夹" --size 4096 --padding 4
  python sprite_sheet_gen_v7.py "文件夹" --size 2048 --padding 8 --extrude 4
  python sprite_sheet_gen_v7.py "文件夹" --size 2048 --padding 8 --extrude 4 --format jpg --bg 255 255 255
"""

import os
import sys
import math
import argparse
from PIL import Image, ImageChops, ImageFilter


IMAGE_EXTS = ('.png', '.jpg', '.jpeg')


def get_image_files(input_dir, prefix=None):
    files = []
    for f in os.listdir(input_dir):
        if f.lower().endswith(IMAGE_EXTS):
            if prefix is None or f.startswith(prefix):
                files.append(f)
    files.sort()
    return files


def find_best_grid(n, canvas_w, canvas_h, orig_fw, orig_fh):
    """单元格整除画布，帧面积最大"""
    best = None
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


def extrude_edges(img, e):
    """把 img 四周各外扩 e 像素，用边缘像素颜色填充（抗压缩毛刺）"""
    if e <= 0:
        return img
    w, h = img.size
    out = Image.new('RGBA', (w + 2 * e, h + 2 * e), (0, 0, 0, 0))
    out.paste(img, (e, e))
    # 上下
    out.paste(img.crop((0, 0, w, 1)).resize((w, e)), (e, 0))
    out.paste(img.crop((0, h - 1, w, h)).resize((w, e)), (e, e + h))
    # 左右
    out.paste(img.crop((0, 0, 1, h)).resize((e, h)), (0, e))
    out.paste(img.crop((w - 1, 0, w, h)).resize((e, h)), (e + w, e))
    # 四角
    out.paste(img.crop((0, 0, 1, 1)).resize((e, e)), (0, 0))
    out.paste(img.crop((w - 1, 0, w, 1)).resize((e, e)), (e + w, 0))
    out.paste(img.crop((0, h - 1, 1, h)).resize((e, e)), (0, e + h))
    out.paste(img.crop((w - 1, h - 1, w, h)).resize((e, e)), (e + w, e + h))
    return out


def premultiply_alpha(img):
    """透明像素 RGB 归零（premultiplied alpha），避免压缩后白边/黑边"""
    img = img.convert('RGBA')
    a = img.getchannel('A')
    r = ImageChops.multiply(img.getchannel('R'), a)
    g = ImageChops.multiply(img.getchannel('G'), a)
    b = ImageChops.multiply(img.getchannel('B'), a)
    return Image.merge('RGBA', (r, g, b, a))


def color_bleed(img, radius):
    """把不透明像素的颜色向透明区扩散 radius 像素（只填 alpha=0 的透明像素，
    不透明像素保持原色，避免破坏细节/马赛克）。"""
    if radius <= 0:
        return img
    img = img.convert('RGBA')
    alpha = img.getchannel('A')
    # 归一化：RGB *= alpha（透明区归零），避免透明白/黑干扰扩散
    r = ImageChops.multiply(img.getchannel('R'), alpha)
    g = ImageChops.multiply(img.getchannel('G'), alpha)
    b = ImageChops.multiply(img.getchannel('B'), alpha)
    rgb = Image.merge('RGB', (r, g, b))
    for _ in range(radius):
        rgb = rgb.filter(ImageFilter.MaxFilter(3))
    # 关键：只对 alpha=0 的透明像素用扩散色，不透明像素保持原色（避免马赛克）
    orig_rgb = img.convert('RGB')
    mask = alpha.point(lambda a: 255 if a == 0 else 0)
    final_rgb = Image.composite(rgb, orig_rgb, mask)
    return Image.merge('RGBA', (*final_rgb.split(), alpha))


def build_sheet(input_dir, image_files, n, canvas_w, canvas_h,
                cols, rows, cell_w, cell_h, fw, fh, pad_x, pad_y, extrude=0,
                premultiply=False, bleed=0):
    """根据精确参数生成 sprite sheet"""
    out_img = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
    total_cells = rows * cols

    for i, filename in enumerate(image_files):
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
        if bleed > 0:
            img = color_bleed(img, bleed)
        if premultiply:
            img = premultiply_alpha(img)

        if extrude > 0:
            ex = extrude_edges(img, extrude)
            out_img.paste(ex, (x - extrude, y - extrude))
        else:
            out_img.paste(img, (x, y))
        img.close()

        if (i + 1) % 20 == 0 or i == n - 1:
            print(f"  Progress: {i + 1}/{n}")

    return out_img


def export_frames(input_dir, image_files, cell_w, cell_h, fw, fh, pad_x, pad_y, frames_dir, extrude=0,
                  premultiply=False, bleed=0):
    """把每一帧按单元格尺寸（含 padding）单独导出到子文件夹（PNG，保留透明）"""
    os.makedirs(frames_dir, exist_ok=True)
    for i, filename in enumerate(image_files):
        img = Image.open(os.path.join(input_dir, filename))
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        if fw != img.width or fh != img.height:
            img = img.resize((fw, fh), Image.LANCZOS)
        if bleed > 0:
            img = color_bleed(img, bleed)
        if premultiply:
            img = premultiply_alpha(img)
        cell = Image.new('RGBA', (cell_w, cell_h), (0, 0, 0, 0))
        if extrude > 0:
            ex = extrude_edges(img, extrude)
            cell.paste(ex, (pad_x - extrude, pad_y - extrude))
        else:
            cell.paste(img, (pad_x, pad_y))
        img.close()
        out_name = os.path.splitext(filename)[0] + '.png'
        cell.save(os.path.join(frames_dir, out_name))
        cell.close()
        if (i + 1) % 20 == 0 or i == len(image_files) - 1:
            print(f"  Export frames: {i + 1}/{len(image_files)}")
    return len(image_files)


def main():
    parser = argparse.ArgumentParser(
        description='Sprite Sheet Generator v7 - Exact Grid + Padding',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('input_dir', help='Directory of image sequence frames (PNG/JPG)')
    parser.add_argument('--size', type=int, default=4096,
                        choices=[256, 512, 1024, 2048, 4096, 8192, 16384],
                        help='Canvas preset (default: 4096)')
    parser.add_argument('--canvas', type=int, nargs=2, default=None,
                        metavar=('W', 'H'), help='Custom canvas')
    parser.add_argument('--rows', type=int, default=0, help='Rows (0=auto)')
    parser.add_argument('--cols', type=int, default=0, help='Cols (0=auto)')
    parser.add_argument('--padding', type=int, default=4,
                        help='Padding pixels reserved around each frame (default: 4, 0=off)')
    parser.add_argument('--extrude', type=int, default=0,
                        help='Extrude each frame edge outward by N px (fill padding with edge color; default: 0=off, max=padding)')
    parser.add_argument('--premultiply', action='store_true',
                        help='Premultiply alpha (transparent RGB -> black) to prevent ASTC/compression white/dark edge')
    parser.add_argument('--bleed', type=int, default=0,
                        help='Spread edge color into transparent area by N px (straight-alpha anti-fringe; default: 0=off)')
    parser.add_argument('--output', '-o', type=str, default=None, help='Output path')
    parser.add_argument('--prefix', type=str, default=None, help='Filename prefix filter (input)')
    parser.add_argument('--name', '-n', type=str, default=None, help='Output filename prefix (default: spritesheet)')
    parser.add_argument('--format', type=str, default='png', help='Output format: png / jpg')
    parser.add_argument('--quality', type=int, default=95, help='JPEG quality (default 95)')
    parser.add_argument('--bg', type=int, nargs=3, default=[0, 0, 0],
                        metavar=('R', 'G', 'B'), help='Background R G B')
    parser.add_argument('--export-frames', action='store_true',
                        help='Also export each resized frame to a "frames" subfolder')

    args = parser.parse_args()

    input_dir = args.input_dir
    if not os.path.isdir(input_dir):
        print(f"[ERROR] Directory not found: {input_dir}")
        sys.exit(1)

    image_files = get_image_files(input_dir, args.prefix)
    n = len(image_files)
    if n == 0:
        print(f"[ERROR] No PNG/JPG files found in: {input_dir}")
        return

    first = Image.open(os.path.join(input_dir, image_files[0]))
    orig_fw, orig_fh = first.size
    first.close()

    if args.canvas:
        target_w, target_h = args.canvas
    else:
        target_w = target_h = args.size

    padding = max(0, args.padding)
    extrude = min(max(0, args.extrude), padding)
    premultiply = args.premultiply
    bleed = max(0, args.bleed)

    # ================================================================
    # 1. 以 4096 为基准计算主布局（master）
    # ================================================================
    MASTER_W, MASTER_H = 4096, 4096

    if args.rows > 0 and args.cols > 0:
        master_rows, master_cols = args.rows, args.cols
    elif args.rows > 0:
        master_rows = args.rows
        master_cols = (n + master_rows - 1) // master_rows
    elif args.cols > 0:
        master_cols = args.cols
        master_rows = (n + master_cols - 1) // master_cols
    else:
        best = find_best_grid(n, MASTER_W, MASTER_H, orig_fw, orig_fh)
        if best is None:
            print("[ERROR] Cannot fit frames into 4096 canvas.")
            sys.exit(1)
        master_rows, master_cols, _, _, _, _, _, _ = best

    # 主布局参数（4096）
    master_cell_w = MASTER_W // master_cols
    master_cell_h = MASTER_H // master_rows

    # ================================================================
    # 2. 按比例推导目标单元格尺寸（floor 确保单元格不超画布）
    #    帧尺寸在此基础上扣除 padding，保证四周各留 padding 像素
    # ================================================================
    ratio = target_w / MASTER_W  # 宽高等比

    cols = master_cols
    rows = master_rows
    cell_w = int(master_cell_w * ratio)  # floor
    cell_h = int(master_cell_h * ratio)  # floor

    # 确保单元格不超画布
    used_w = cols * cell_w
    used_h = rows * cell_h
    if used_w > target_w or used_h > target_h:
        # 极少情况：修正 cell 尺寸
        cell_w = target_w // cols
        cell_h = target_h // rows

    # 预留 padding 后的可用区域
    avail_w = cell_w - 2 * padding
    avail_h = cell_h - 2 * padding
    if avail_w < 1 or avail_h < 1:
        print(f"[WARNING] padding={padding} too large for cell {cell_w}x{cell_h}; using padding=0")
        padding = 0
        avail_w = cell_w
        avail_h = cell_h

    # 帧在扣除 padding 后等比缩放到最大
    scale = min(avail_w / orig_fw, avail_h / orig_fh)
    fw = max(1, int(orig_fw * scale))
    fh = max(1, int(orig_fh * scale))
    # 居中，保证四周 padding >= padding（一侧满足时另一侧可能更大）
    pad_x = (cell_w - fw) // 2
    pad_y = (cell_h - fh) // 2

    total_cells = rows * cols

    print(f"Frames     : {n}")
    print(f"Original   : {orig_fw} x {orig_fh}")
    print(f"Master     : {master_rows}r x {master_cols}c @ {MASTER_W}")
    print(f"  cell={master_cell_w}x{master_cell_h}")
    print(f"Target     : {target_w} x {target_h}  (ratio={ratio:.4f})")
    print(f"  cell={cell_w}x{cell_h}  frame={fw}x{fh}  padding={padding}  extrude={extrude}")
    print(f"  gap between frames = {2 * padding}px")
    print(f"  used={used_w}x{used_h}  fit={'OK' if used_w <= target_w and used_h <= target_h else 'FIXED'}")
    print(f"Cells      : {total_cells}  ({total_cells - n} empty)")
    print()

    # ================================================================
    # 3. 生成
    # ================================================================
    print("Building...")
    out_img = build_sheet(
        input_dir, image_files, n,
        target_w, target_h,
        cols, rows, cell_w, cell_h, fw, fh, pad_x, pad_y, extrude,
        premultiply, bleed,
    )

    # ================================================================
    # 4. 保存
    # ================================================================
    if args.output:
        out_path = args.output
    else:
        ext = 'jpg' if args.format.lower() in ('jpg', 'jpeg') else 'png'
        name_prefix = args.name if args.name else 'spritesheet'
        out_dir = os.path.join(input_dir, f'{name_prefix}_output_v7')
        os.makedirs(out_dir, exist_ok=True)
        ext_tag = f'_ext{extrude}' if extrude > 0 else ''
        if premultiply:
            ext_tag += '_pm'
        if bleed > 0:
            ext_tag += f'_bleed{bleed}'
        out_path = os.path.join(
            out_dir,
            f'{name_prefix}_{target_w}x{target_h}_'
            f'{cols}colsx{rows}rows_cell{cell_w}x{cell_h}_pad{padding}{ext_tag}.{ext}'
        )

    fmt_lower = args.format.lower()
    if fmt_lower in ('jpg', 'jpeg'):
        bg = Image.new('RGB', (target_w, target_h), tuple(args.bg))
        bg.paste(out_img, mask=out_img.split()[3])
        bg.save(out_path, 'JPEG', quality=args.quality)
    else:
        out_img.save(out_path, 'PNG')

    # ================================================================
    # 5. 导出单帧（可选）
    # ================================================================
    if args.export_frames:
        frames_dir = os.path.join(os.path.dirname(out_path), f'frames_{target_w}x{target_h}')
        cnt = export_frames(input_dir, image_files, cell_w, cell_h, fw, fh, pad_x, pad_y, frames_dir, extrude, premultiply, bleed)
        print()
        print(f"  Frames exported: {cnt} PNG -> {frames_dir}")

    size_kb = os.path.getsize(out_path) / 1024
    size_str = f"{size_kb/1024:.1f} MB" if size_kb > 1024 else f"{size_kb:.0f} KB"

    print()
    print("=" * 54)
    print(f"  Output : {out_path}")
    print(f"  Size   : {target_w} x {target_h}  |  {size_str}")
    print(f"  Grid   : {rows} rows x {cols} cols")
    print(f"  Cell   : {cell_w} x {cell_h} px")
    print(f"  Frame  : {fw} x {fh} px")
    print(f"  Padding: {padding} px per side  (gap between frames = {2 * padding} px)")
    print(f"  Extrude: {extrude} px  (edge color spread into padding)")
    print(f"  Bleed: {bleed} px  (edge color spread into transparent area)")
    print(f"  Premultiply: {'ON' if premultiply else 'OFF'}  (transparent RGB -> black)")
    print()
    print(f"  [Unity Sprite Editor -> Slice -> Grid By Cell Size]")
    print(f"      Cell Size : {cell_w} x {cell_h}")
    print(f"      Padding   : 0   (padding already baked inside each cell)")
    print(f"      Columns   : {cols}")
    print(f"      Rows      : {rows}")
    print(f"      > Verify: {cell_h} x {rows} = {cell_h*rows} <= {target_h}  OK")
    print(f"      > Frame content is centered with {padding}px baked padding")
    print("=" * 54)

    info_path = os.path.splitext(out_path)[0] + '_slice_info.txt'
    with open(info_path, 'w', encoding='utf-8') as f:
        f.write(f"Master (4096) : {master_rows} rows x {master_cols} cols\n")
        f.write(f"Target canvas : {target_w} x {target_h}\n")
        f.write(f"Scale ratio   : {ratio:.4f}\n")
        f.write(f"Cell Size     : {cell_w} x {cell_h}\n")
        f.write(f"Frame px      : {fw} x {fh}\n")
        f.write(f"Padding       : {padding} px per side (gap between frames = {2*padding} px)\n")
        f.write(f"Extrude       : {extrude} px (edge color spread into padding)\n")
        f.write(f"Bleed         : {bleed} px (edge color spread into transparent area)\n")
        f.write(f"Premultiply   : {'ON' if premultiply else 'OFF'}\n")
        f.write(f"Frames        : {n}\n")
        f.write(f"Verify        : {cell_h} x {rows} = {cell_h*rows} <= {target_h}\n")
        f.write(f"\nUnity Sprite Editor:\n")
        f.write(f"  Slice -> Grid By Cell Size\n")
        f.write(f"  Cell Size: {cell_w} x {cell_h}\n")
        f.write(f"  Padding: 0  (padding already baked inside each cell)\n")
        f.write(f"  Columns: {cols}, Rows: {rows}\n")
        f.write(f"  (frame content is centered with {padding}px transparent padding)\n")
    print(f"  Info: {info_path}")


if __name__ == '__main__':
    main()
