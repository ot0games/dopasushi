#!/usr/bin/env python3
"""握り寿司の「シャリ」だけを別のものに差し替えた画像を作る。 _work/n_*.png → out/v_<シャリ>_n_*.webp
  tapi    = 酢タピオカ（黒褐色のつやつやした粒の塊）
  tanishi = ジャンボタニシの卵（鮮やかなピンクの小さな粒）
  ketchup = ケチャップライス（米粒の色を赤橙に）
  chahan  = チャーハン（米粒を黄金色にして、卵・ネギ・ハムの欠片を散らす）
シャリの場所は「白っぽく彩度が低い」ことと「ネタの下側にある」ことから自動で見つける。
使い方: python3 process_assets.py の後に  python3 make_shari.py  （要 pillow, numpy）。確認用の一覧は _work/shari_preview.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
WORK, OUT = os.path.join(HERE, '_work'), os.path.join(HERE, 'out')
NIGIRI = ['n_hotate', 'n_akagai', 'n_awabi', 'n_kani', 'n_buri', 'n_iwashi', 'n_aburi_salmon', 'n_aburi_toro', 'n_ebiten', 'n_hamburg',
          'n_roastbeef', 'n_unagi', 'n_wiener', 'n_cheese', 'n_steak', 'n_karubi', 'n_meatball', 'n_choco_banana', 'n_ichigo']
Y0 = {'n_hotate': (.50, .80), 'n_ichigo': (.62, .62), 'n_choco_banana': (.50, .80), 'n_awabi': (.46, .62), 'n_buri': (.50, .72), 'n_kani': (.52, .90), 'n_iwashi': (.52, .85)}   # シャリの上端の高さ（左端, 右端）。高さに対する割合。白いネタが混ざる画像だけ調整
SHARIS = ['tapi', 'tanishi', 'ketchup', 'chahan']

def rice_mask(rgba, y0):
    y0 = y0 if isinstance(y0, tuple) else (y0, y0)
    a = rgba[..., 3] / 255.; rgb = rgba[..., :3].astype(np.float32)
    mx, mn = rgb.max(2), rgb.min(2); s = (mx - mn) / np.maximum(mx, 1); v = mx / 255.
    h, w = a.shape; ys = np.arange(h)[:, None] / h; xs = np.arange(w)[None, :] / w
    top = y0[0] + (y0[1] - y0[0]) * xs                                           # シャリの上端は左右で傾いている
    core = (a > .5) & (s < .20) & (v > .45) & (ys > top)
    # 縁の灰色の陰（シャリの側面）まで少し広げる。ただしネタの色（彩度が高い所）は含めない
    img = Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    grown = (np.array(img) > 127) & (a > .5) & (s < .30) & (ys > top - .02)
    return grown

def sphere_sprite(R, dark, light, rng, spec=True):
    n = 2 * R + 1; yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32); d = np.sqrt(xx ** 2 + yy ** 2)
    hl = np.sqrt((xx + .38 * R) ** 2 + (yy + .42 * R) ** 2) / R                 # 左上にハイライト
    t = np.clip(hl / 1.5, 0, 1)[..., None]
    col = np.array(light, np.float32) * (1 - t) + np.array(dark, np.float32) * t
    col *= (0.93 + .14 * rng.random())
    alpha = np.clip(R + .5 - d, 0, 1)
    if spec:
        sp = np.clip(1 - np.sqrt((xx + .42 * R) ** 2 + (yy + .46 * R) ** 2) / (.34 * R), 0, 1) ** 1.5
        col = col + (255 - col) * sp[..., None] * .85
    return np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.float32)

def paint_spheres(w, h, Rr, step, dark, light, bg, seed, jitter=2.2):
    rng = np.random.default_rng(seed)
    canvas = np.zeros((h, w, 3), np.float32) + np.array(bg, np.float32)
    pts = [(x + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter)) for y in np.arange(-step, h + step, step * .9) for x in np.arange(-step, w + step, step)]
    pts.sort(key=lambda p: p[1])
    for (x, y) in pts:
        R = int(rng.integers(Rr[0], Rr[1] + 1)); sp = sphere_sprite(R, dark, light, rng)
        x0, y0 = int(x) - R, int(y) - R
        xs, ys = max(0, x0), max(0, y0); xe, ye = min(w, x0 + 2 * R + 1), min(h, y0 + 2 * R + 1)
        if xs >= xe or ys >= ye: continue
        piece = sp[ys - y0:ye - y0, xs - x0:xe - x0]; al = piece[..., 3:4] / 255.
        canvas[ys:ye, xs:xe] = canvas[ys:ye, xs:xe] * (1 - al) + piece[..., :3] * al
    return canvas / 255.

def specks(h, w, mask, seed, kinds):
    rng = np.random.default_rng(seed); layer = np.zeros((h, w, 4), np.float32)
    ys, xs = np.where(mask)
    if len(ys) == 0: return layer
    for color, count_per_1000, (rw, rh) in kinds:
        n = int(len(ys) / 1000 * count_per_1000)
        for i in rng.integers(0, len(ys), n):
            cx, cy = xs[i], ys[i]; ang = rng.uniform(0, np.pi); rr = rng.uniform(.7, 1.3)
            yy, xx = np.mgrid[-5:6, -5:6].astype(np.float32)
            u = (xx * np.cos(ang) + yy * np.sin(ang)) / (rw * rr); vv = (-xx * np.sin(ang) + yy * np.cos(ang)) / (rh * rr)
            al = np.clip(1.15 - np.sqrt(u * u + vv * vv), 0, 1)
            y0, x0 = cy - 5, cx - 5; ys0, xs0 = max(0, y0), max(0, x0); ye0, xe0 = min(h, y0 + 11), min(w, x0 + 11)
            if ys0 >= ye0 or xs0 >= xe0: continue
            a = al[ys0 - y0:ye0 - y0, xs0 - x0:xe0 - x0]
            sl = layer[ys0:ye0, xs0:xe0]; sl[..., :3] = sl[..., :3] * (1 - a[..., None]) + np.array(color, np.float32) * a[..., None]; sl[..., 3] = np.maximum(sl[..., 3], a)
    return layer

def make(name, kind):
    rgba = np.array(Image.open(os.path.join(WORK, name + '.png')).convert('RGBA'))
    h, w = rgba.shape[:2]
    m = rice_mask(rgba, Y0.get(name, .40))
    rgb = rgba[..., :3].astype(np.float32) / 255.
    L = (rgb * [.299, .587, .114]).sum(2)
    meanL = float(np.mean(L[m])) if m.any() else .8
    if kind in ('tapi', 'tanishi'):
        shade = np.clip(L / max(meanL, .05), .45, 1.25)[..., None] ** .9
        if kind == 'tapi':
            tex = paint_spheres(w, h, (5, 7), 9, dark=(34, 20, 15), light=(120, 80, 60), bg=(18, 10, 8), seed=hash(name) % 9999)
            new = np.clip(tex * (0.55 + .65 * shade), 0, 1)
        else:
            tex = paint_spheres(w, h, (4, 6), 7, dark=(190, 28, 100), light=(255, 150, 200), bg=(150, 20, 80), seed=hash(name) % 9999)
            new = np.clip(tex * (0.62 + .55 * shade), 0, 1)
    elif kind == 'ketchup':
        tint = np.array([1.0, .40, .22], np.float32)
        new = np.clip(L[..., None] ** .85 * tint * 1.1, 0, 1)
        hi = np.clip((L - .88) * 6, 0, 1)[..., None]; new = new + (1 - new) * hi * .5     # つや
    else:  # chahan
        tint = np.array([.96, .74, .40], np.float32)
        base = np.clip(L[..., None] ** .9 * tint * 1.08, 0, 1)
        sp = specks(h, w, m, hash(name) % 9999, [((250, 208, 60), 38, (2.6, 1.9)), ((70, 150, 55), 16, (3.2, 1.0)), ((200, 95, 85), 9, (2.4, 1.8)), ((120, 70, 35), 14, (2.0, 1.5))])
        new = base * (1 - sp[..., 3:4]) + sp[..., :3] / 255. * sp[..., 3:4] * (0.55 + .6 * np.clip(L / max(meanL, .05), .4, 1.2)[..., None])
        new = np.clip(new, 0, 1)
    mf = np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.9)), np.float32)[..., None] / 255.
    out_rgb = np.clip(rgb * (1 - mf) + new * mf, 0, 1)
    out = np.dstack([(out_rgb * 255).astype(np.uint8), rgba[..., 3]])
    return Image.fromarray(out), m

if __name__ == '__main__':
    names = NIGIRI if len(sys.argv) < 2 else sys.argv[1:]
    os.makedirs(OUT, exist_ok=True); previews = []
    for n in names:
        row = []
        for k in SHARIS:
            im, m = make(n, k)
            im.save(os.path.join(OUT, f'v_{k}_{n}.webp'), 'WEBP', quality=82, method=6, alpha_quality=90)
            row.append(im)
        previews.append(row)
    cw, ch = 190, 150
    sheet = Image.new('RGB', (cw * 4, ch * len(previews)), (60, 15, 50))
    for r, row in enumerate(previews):
        for c, im in enumerate(row):
            t = im.copy(); t.thumbnail((cw - 8, ch - 8)); sheet.paste(t, (c * cw + (cw - t.width) // 2, r * ch + (ch - t.height) // 2), t)
    sheet.save(os.path.join(WORK, 'shari_preview.png'))
    print(len(names) * 4, '枚を出力')
