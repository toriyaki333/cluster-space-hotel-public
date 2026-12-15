// anim_lib.js の確かめ(作り物の動きで、周期とキーの数が答えどおりか)。node tools/export/anim_test.js
const AL = require('./anim_lib.js');
const L = 200 * Math.PI, N = 2520, D = L / N; let bad = 0;
const ok = (name, got, want) => { const g = JSON.stringify(got), w = JSON.stringify(want); console.log((g === w ? 'OK ' : 'NG ') + name + ' → ' + g + (g === w ? '' : ' (答え ' + w + ')')); if (g !== w) bad++ };
// 位置3・四元数4・大きさ3 の10個。y 軸で sp rad/s 回る
const spin = (sp, n = N + 1) => { const x = new Float32Array(n * 10); for (let i = 0; i < n; i++) { const a = sp * i * D; x.set([0, 15.5, 0, 0, Math.sin(a / 2), 0, Math.cos(a / 2), 1, 1, 1], i * 10) } return x };
const tolN = x => { const ms = AL.maxStep(x, N + 1, 10, 3); return [.002, .002, .002, .0005, .0005, .0005, .0005, .0005, .0005, .0005].map((b, c) => Math.max(1e-6, Math.min(b, .25 * ms[c]))) };
for (const [sp, want] of [[.05, 504], [.08, 315], [.03, 840], [.1, 252], [.01, 2520]]) { const x = spin(sp); ok(`回転 ${sp} rad/s の周期(時刻の数)`, AL.periodLadder(x, N + 1, 10, tolN(x), 3, 3, [1, 4]).p, want) }
{ const x = spin(.008); ok('回転 .008(L で戻らない)は見つからない', AL.periodLadder(x, N + 1, 10, tolN(x), 3, 3, [1, 4]).p, -1) }
{ const x = new Float32Array((N + 1) * 10); for (let i = 0; i <= N; i++) x.set([1, 2, 3, 0, 0, 0, 1, 1, 1, 1], i * 10); ok('止まった物は見つからない(動きが無い)', AL.periodLadder(x, N + 1, 10, tolN(x), 3, 3, [1, 4]).p, -1) }
{ const x = spin(.1), p = 252; AL.quatCont(x, p + 1, 10, 3); const k = AL.reduce(x, p + 1, 10, 6, .0005); console.log('   回転 .1 の w のキー数', k.length, '(元', p + 1, ')'); if (k.length > 60 || k[k.length - 1] !== p) { console.log('NG キーが多い/最後が無い'); bad++ } }
{ const x = new Float32Array(9 * 1); for (let i = 0; i < 9; i++) x[i] = i; const r = AL.resample(x, 8, 1, 4); ok('引き直し', [...r], [0, 2, 4, 6]) }
process.exit(bad ? 1 : 0);
