// ランクの基準点を決めるためのシミュレーション。使い方: node calibrate_rank.js
// 「毎秒 X 打鍵・ミス率 p のタイピスト」が各コースで何点取るかを、ゲームの得点ルールどおりに試算する。
const fs = require('fs'), path = require('path');
const tpl = fs.readFileSync(path.join(__dirname, 'src', 'game.template.html'), 'utf8');
const words = fs.readFileSync(path.join(__dirname, 'src', 'words.js'), 'utf8');
const code = words + '\n' + tpl.slice(tpl.indexOf('const BASE = {};'), tpl.indexOf('class Matcher')) + '\nreturn {POOL, buildTokens};';
const { POOL, buildTokens } = new Function(code)();
const TIME_CAP = 65;   // ゲーム本体と同じ値にそろえる
// コースの難しさはゲーム本体の COURSE をそのまま読む
const COURSE = new Function(tpl.slice(tpl.indexOf('const COURSE = ['), tpl.indexOf('const beltRate')) + 'return COURSE;')();
const modeOK = (tag, m) => m === 'mix' || (m === 'dopa' ? (tag === 'd' || tag === '') : m === 'norm' ? (tag === 'j' || tag === '') : tag !== 'd');
const infoCache = {};
const infoFor = (mode, course) => infoCache[mode + course] || (infoCache[mode + course] = POOL[course].filter(w => modeOK(w[3], mode))
  .map(([, kana]) => { const t = buildTokens(kana); return { n: t.length, keys: t.reduce((a, x) => a + x.alts[0].length, 0) }; }));

function play(mode, course, kps, missP, rng) {
  let time = 60, elapsed = 0, score = 0, combo = 0, fever = 0, nextFever = 30;
  const sp = COURSE[course], dt = 0.02;
  while (time > 0) {
    const list = infoFor(mode, course), w = list[Math.floor(rng() * list.length)];
    const dur = sp.b + sp.k * w.keys; let wordT = 0, perfect = true, done = 0;
    let react = 0.35 + rng() * 0.2;                               // 次の語を見てから打ち始めるまで
    let acc = 0;                                                  // 打鍵の進み具合
    while (time > 0 && wordT < dur && done < w.keys) {
      const rate = (fever > 0 ? .65 : 1) * (1 + sp.acc * Math.min(1, elapsed / 60));
      time -= dt; elapsed += dt; wordT += dt * rate; if (fever > 0) fever -= dt;
      if (react > 0) { react -= dt; continue; }
      acc += kps * dt;
      while (acc >= 1 && done < w.keys) {
        acc -= 1;
        if (rng() < missP) { combo = 0; nextFever = 30; perfect = false; acc -= 0.6; if (sp.mt) time = Math.max(0.01, time - sp.mt); continue; } // ミス: 打ち直しで少し遅れる
        done++; combo++;
        const mult = 1 + Math.min(4, Math.floor(combo / 10)), fm = fever > 0 ? 2 : 1;
        score += 10 * mult * fm; if (fever > 0) fever = Math.min(12, fever + .15);
        if (fever <= 0 && combo >= nextFever) { fever = 8; nextFever += 30; }
      }
    }
    if (done >= w.keys) {
      const mult = 1 + Math.min(4, Math.floor(combo / 10)), fm = fever > 0 ? 2 : 1;
      score += w.n * 20 * mult * (perfect ? 2 : sp.wb) * fm; if (perfect) time = Math.min(TIME_CAP, time + sp.tb);
    } else if (sp.fc) { combo = 0; nextFever = 30; }
  }
  play.lastElapsed = elapsed;
  return score;
}
function rngSeed(s) { return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }
// 見習い〜寿司神の11段の速さ（毎秒の打鍵数）。梅を基準に、竹は1.06倍、松は1.12倍の速さを求める（寿司神：梅8.0／竹8.5／松9.0）
const SPEEDS = [1.4, 2.2, 3.0, 3.7, 4.3, 4.9, 5.5, 6.1, 6.7, 7.3, 8.0], SCALE = [1, 1.06, 1.12];
const MISS = 0.02, N = 300;
const out = {};
for (const mode of ['norm', 'dopa', 'jou', 'mix']) {
  out[mode] = {};
  for (const c of [0, 1, 2]) {
    const row = SPEEDS.map(x => x * SCALE[c]).map(v => { let t = 0; const r = rngSeed(12345 + c); for (let i = 0; i < N; i++) t += play(mode, c, v, MISS, r); return Math.round(t / N / 100) * 100; });
    for (let i = 1; i < row.length; i++) row[i] = Math.max(row[i], row[i - 1] + 100);   // 必ず右肩上がりにする
    out[mode][c] = [0, ...row];                     // 皿洗い(0点)の次から、各段の速さの人の平均点
    console.log(mode.padEnd(4), ['梅', '竹', '松'][c], out[mode][c].join(' '));
  }
}
// ランクの境目は「その速度の人が平均で取る点」（ミス率2%）。寿司神はさらに正確率98%以上が必要（ゲーム本体で判定）
fs.writeFileSync(path.join(__dirname, 'src', 'rank_th.json'), JSON.stringify(out));
console.log('src/rank_th.json を書き出しました');
