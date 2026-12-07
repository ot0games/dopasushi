// お題がすべて「打てる形」か、指定した画像が実在するかを検証する。使い方: node check_words.js
// （表示とふりがなの照合は python3 check_words.py）
const fs = require('fs'), path = require('path');
const tpl = fs.readFileSync(path.join(__dirname, 'src', 'game.template.html'), 'utf8');
const start = tpl.indexOf('const BASE = {};'), end = tpl.indexOf('class Matcher');
const words = fs.readFileSync(path.join(__dirname, 'src', 'words.js'), 'utf8');
const code = words + '\n' + tpl.slice(start, end) + '\nreturn {POOL, buildTokens};';
const { POOL, buildTokens } = new Function(code)();
const html = fs.existsSync(path.join(__dirname, 'index.html')) ? fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8') : '';
const m = html.match(/const SUSHI_DATA = (\{.*?\});\n/s);
const images = new Set(m ? Object.keys(JSON.parse(m[1])) : []);
let bad = 0, pending = new Set();
POOL.forEach((list, c) => {
  const seen = new Set(), lens = [];
  for (const [jp, kana, img, tag] of list) {
    try {
      const t = buildTokens(kana);
      if (!t.length || t.some(x => !x.alts || !x.alts.length || x.alts.some(a => !/^[a-z-]+$/.test(a)))) throw new Error('bad token');
      lens.push(t.length);
    } catch (e) { console.log('NG', c, jp, kana, e.message); bad++; }
    if (!['', 'd', 'j', 'z'].includes(tag)) { console.log('NG tag', c, jp, tag); bad++; }
    if (img && images.size && !images.has(img)) pending.add(img);
    if (seen.has(kana)) console.log('dup', c, kana); seen.add(kana);
  }
  console.log(['梅', '竹', '松'][c], list.length + '語', '打鍵数', Math.min(...lens), '〜', Math.max(...lens));
});
if (pending.size) console.log('画像がまだ無いキー（ランダムな画像で代用される）:', [...pending].join(', '));
console.log(bad ? bad + ' 件の問題' : 'ALL OK');
process.exit(bad ? 1 : 0);
