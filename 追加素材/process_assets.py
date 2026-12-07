#!/usr/bin/env python3
"""raw/ の生成画像（緑 or マゼンタ背景）を、背景透過・被写体の外枠で切り抜き・縮小して out/ に webp で出力する。
  - raw/n_*.png = 寿司、raw/p_*.png = 一品料理（ファイル名がそのままゲームの画像キー）
  - 途中の透過PNGは _work/ に残す（make_shari.py が、シャリ違いの画像を作るときに使う）
使い方: python3 process_assets.py   （要 pillow, numpy）
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, OUT, WORK = (os.path.join(HERE, d) for d in ('raw', 'out', '_work'))
for d in (OUT, WORK): os.makedirs(d, exist_ok=True)
MAGENTA = {'n_salad_maki', 'n_futomaki', 'n_umeshiso_maki'}   # 背景がマゼンタの画像
MAX_W = 260                                                    # 出力の最大幅(px)
EDGE = 12                                                      # 角の丸み・端のノイズを避けて落とす幅(px)
WEBP_QUALITY = 82

KEY_TUNE = {'p_ramen': (0.46, 0.16), 'p_tempura': (0.30, 0.10), 'p_sashimi': (0.30, 0.10), 'p_dashimaki': (0.30, 0.10), 'p_hiyayakko': (0.50, 0.20), 'p_tokkuri': (0.42, 0.16), 'p_ocha': (0.50, 0.20), 'p_ayu': (0.40, 0.14)}   # 影が濃い緑で残る画像だけ、透過の効かせ方を強める（高, 低）

def key_alpha(rgb, magenta, tune=None):
    r, g, b = [rgb[..., i].astype(np.float32) for i in range(3)]
    d = (np.minimum(r, b) - g) if magenta else (g - np.maximum(r, b))   # 背景らしさ
    border = np.concatenate([d[:8].ravel(), d[-8:].ravel(), d[:, :8].ravel(), d[:, -8:].ravel()])
    bg = float(np.median(border))
    hi, lo = (bg * tune[0], bg * tune[1]) if tune else (bg * 0.62, bg * 0.28)                                       # この間をなめらかに透過（接地影の緑にじみも消える）
    a = np.clip((hi - d) / (hi - lo), 0, 1)
    if not magenta:   # 接地影（背景より暗い緑）も抜く。緑の具材（きゅうり等）は背景ほど緑が強くないので残る
        bg_g = float(np.median(np.concatenate([g[:8].ravel(), g[-8:].ravel(), g[:, :8].ravel(), g[:, -8:].ravel()])))
        shadow = np.clip((0.78 * bg_g - g) / (0.25 * bg_g), 0, 1) * (d > 0.32 * bg)
        a = a * (1 - shadow)
    return a, d

def despill(rgb, a, magenta):
    out = rgb.astype(np.float32); edge = (a < 0.999)                    # 輪郭付近だけ色にじみを除去
    if magenta:
        ex = np.clip(np.minimum(out[..., 0], out[..., 2]) - out[..., 1], 0, None) * 0.85
        out[..., 0] -= ex * edge; out[..., 2] -= ex * edge
    else:
        ex = np.clip(out[..., 1] - np.maximum(out[..., 0], out[..., 2]), 0, None) * 0.85
        out[..., 1] -= ex * edge
    return np.clip(out, 0, 255).astype(np.uint8)

def process(name):
    src = Image.open(os.path.join(RAW, name + '.png')).convert('RGB')
    w, h = src.size
    rgb = np.array(src.crop((EDGE, EDGE, w - EDGE, h - EDGE)))
    magenta = name in MAGENTA
    a, _ = key_alpha(rgb, magenta, KEY_TUNE.get(name))
    rgba = np.dstack([despill(rgb, a, magenta), (a * 255).astype(np.uint8)])
    im = Image.fromarray(rgba)
    bbox = Image.fromarray((a * 255).astype(np.uint8)).point(lambda v: 255 if v > 24 else 0).getbbox()
    if not bbox: raise SystemExit(f'{name}: 被写体が見つかりません')
    pad = 4
    im = im.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(im.width, bbox[2] + pad), min(im.height, bbox[3] + pad)))
    if im.width > MAX_W: im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
    im.save(os.path.join(WORK, name + '.png'))
    im.save(os.path.join(OUT, name + '.webp'), 'WEBP', quality=WEBP_QUALITY, method=6, alpha_quality=90)
    return im.size

if __name__ == '__main__':
    names = sorted(f[:-4] for f in os.listdir(RAW) if f.endswith('.png') and f.startswith(('n_', 'p_')))
    total = 0
    for n in names:
        sz = process(n); kb = os.path.getsize(os.path.join(OUT, n + '.webp')) / 1024; total += kb
        print(f'{n:18s} {sz[0]}x{sz[1]}  {kb:.0f}KB')
    print(f'{len(names)}枚 合計 {total:.0f}KB')
