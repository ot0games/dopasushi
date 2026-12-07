#!/usr/bin/env python3
"""お題・画像・ランク基準を埋め込み、遊べるページ index.html（と Artifact 用の artifact.html）を作る。
使い方: python3 build.py
  - 元の寿司GIF（zip）: ~/Desktop/個人/宣材写真・撮影素材/ の「お寿司.zip」「お寿司2.zip」
  - 追加素材        : 追加素材/out/*.webp（process_assets.py と make_shari.py が作る）
  - ランク基準      : src/rank_th.json（node calibrate_rank.js が作る）
  - みんなのランキング: src/online.json（{"url": Supabase の Project URL, "key": 公開用の anon key}）。無ければ端末内のランキングだけ
"""
import base64, json, os, re, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser('~/Desktop/個人/宣材写真・撮影素材')
ZIPS = ['お寿司.zip', 'お寿司2.zip']
MIME = {'.gif': 'image/gif', '.png': 'image/png', '.webp': 'image/webp'}

data = {}
for z in ZIPS:
    with zipfile.ZipFile(os.path.join(SRC, z)) as zf:
        for n in zf.namelist():
            if n.endswith('.gif'):
                data[os.path.splitext(os.path.basename(n))[0]] = 'data:image/gif;base64,' + base64.b64encode(zf.read(n)).decode()

# 追加素材（ファイル名がそのままキー: n_*=寿司, p_*=一品, v_<シャリ>_n_*=シャリ違い）
OUT_DIR = os.path.join(HERE, '追加素材', 'out')
if os.path.isdir(OUT_DIR):
    for f in sorted(os.listdir(OUT_DIR)):
        stem, ext = os.path.splitext(f)
        if ext in MIME and re.match(r'^(n|p|v)_', stem):
            data[stem] = f'data:{MIME[ext]};base64,' + base64.b64encode(open(os.path.join(OUT_DIR, f), 'rb').read()).decode()

words = open(os.path.join(HERE, 'src', 'words.js'), encoding='utf-8').read()
zukan = open(os.path.join(HERE, 'src', 'zukan.js'), encoding='utf-8').read()
rank = open(os.path.join(HERE, 'src', 'rank_th.json'), encoding='utf-8').read()
online_p = os.path.join(HERE, 'src', 'online.json')
online = json.dumps(json.load(open(online_p, encoding='utf-8'))) if os.path.exists(online_p) else 'null'
tpl = open(os.path.join(HERE, 'src', 'game.template.html'), encoding='utf-8').read()
out = (tpl.replace('__WORDS__', words).replace('__RANK_TH__', rank).replace('__ZUKAN__', zukan)
          .replace('__ONLINE__', online)
          .replace('__SUSHI_DATA__', json.dumps(data, ensure_ascii=False)))
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(out)

# Artifact 用：<html>/<head>/<body> の外枠を外し、暗色固定にする。みんなのランキングはつながない
out = out.replace('const ONLINE = ' + online + ';', 'const ONLINE = null;')
title = re.search(r'<title>.*?</title>', out, re.S).group(0)
style = re.search(r'<style>.*?</style>', out, re.S).group(0).replace('<style>', '<style>\n:root{color-scheme:dark}\n', 1)
body = re.search(r'<body>(.*)</body>', out, re.S).group(1)
open(os.path.join(HERE, 'artifact.html'), 'w', encoding='utf-8').write(title + '\n' + style + '\n' + body)

print(f'{len(data)} images, index.html {len(out)//1024} KB')
