#!/usr/bin/env python3
"""お題の「表示」と「ふりがな」が合っているかを、読みの辞書(pykakasi)で照合する。
使い方: python3 check_words.py     （要 pip3 install pykakasi）
  - 表示を読み直した結果と、かなが違うものを一覧にする（ずれの検出）
  - タグ(d/j)・画像キーの書式、モード×コースごとの語数も出す
"""
import os, re, sys
import pykakasi

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'src', 'words.js'), encoding='utf-8').read()
kks = pykakasi.kakasi()

def hira(t): return ''.join(x['hira'] for x in kks.convert(t))
def k2h(s): return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)

# 辞書の読みと、お題で意図している読みが割れるのは許容する（例: 丼＝どん/どんぶり、寿司＝す/ず）
TOLERATE = [('どんぶり', 'どん'), ('すし', 'ずし'), ('こんにち', 'きょう'), ('なかとろ', 'ちゅうとろ'), ('だいとろ', 'おおとろ'),
            ('さいまき', 'ほそまき'), ('うえにぎり', 'じょうにぎり'), ('かい', 'がい'), ('ふたぬき', 'ふたかん'), ('さんつらぬ', 'さんかん'),
            ('てばやく', 'はやく'), ('すのにち', 'すのひ'), ('いっって', 'はいって'), ('じゅうさら', 'じゅっさら'), ('おはら', 'おなか'),
            ('まだいる', 'まだはいる'), ('いっって', 'はいって'), ('いて', 'いれて'), ('まきき', 'まき'),
            ('のうじゅう', 'のうじる'), ('やきき', 'やき'), ('のにち', 'のひ'), ('じゅうこ', 'じゅっこ'), ('もりり', 'もり'), ('いちょう', 'ぎんなん'),
            ('すしみち', 'すしどう'), ('めいざ', 'いのちざ'), ('りょうやか', 'すずやか'), ('ひゃくこ', 'ひゃっこ'), ('しゃって', 'あぶって'),
            ('いるべつ', 'はいるべつ')]   # 辞書が送り仮名を重ねる／別の読みを選ぶ例。いずれもお題側が意図した読み
def norm(s, dictionary=False):
    s = re.sub(r'[！？、。・〜]', '', k2h(s)).replace('ー', '')
    for a, b in sorted(TOLERATE, key=lambda x: -len(x[0])): s = s.replace(a, b)   # 読みの揺れを同じ形にそろえる（両側に適用）
    return s

rows, bad = [], []
for line in src.split('\n'):
    if '|' not in line or line.startswith(('//', 'const L')): continue
    f = line.split('|')
    if len(f) != 4:
        bad.append(('書式（4項目でない）', line)); continue
    jp, kana, img, tag = f
    if tag not in ('', 'd', 'j'): bad.append(('タグが不正', line))
    if img and not re.match(r'^[sdnp]_[a-z0-9_]+$', img): bad.append(('画像キーが不正', line))
    if not re.match(r'^[ぁ-ゖー]+$', kana): bad.append(('かなに使えない文字', line))
    rows.append((jp, kana, img, tag))
    if norm(hira(jp), True) != norm(kana):
        bad.append(('表示とふりがなが違う？', f'{jp} / {kana} / 辞書の読み={hira(jp)}'))

print(f'{len(rows)}語を検査')
if bad:
    print(f'要確認 {len(bad)}件')
    for k, v in bad: print(' ', k, '→', v)
else:
    print('表示とふりがなの食い違いは見つかりませんでした')

# モード×コースの語数
pools = []
cur = None
course = -1
for line in src.split('\n'):
    if line.startswith('L(`'): course += 1; pools.append([])
    elif '|' in line and not line.startswith(('//', 'const L')) and course >= 0:
        f = line.split('|')
        if len(f) == 4: pools[course].append(f[3])
for c, p in enumerate(pools):
    print(['梅', '竹', '松'][c], f'ドパ={sum(t in ("", "d") for t in p)}  上品={sum(t in ("", "j") for t in p)}  ごちゃ混ぜ={len(p)}')
sys.exit(1 if bad else 0)
