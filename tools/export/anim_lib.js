// 動く物の記録を縮める道具(2026-12-13)。export.js がページに読み込んで使う。node でも試せる(node tools/export/anim_test.js)。
// x は Float32Array。n 個の時刻 × 1つに dim 個の数を並べた物。tol は dim 個の「同じとみなす差」。
// qs: 四元数(4個)の始まりの位置(無ければ -1)。四元数は q と -q が同じ向きなので、近い方で比べる。
(function () {
  const AL = {};
  const diff = (x, dim, i, j, c, qs) => {
    const a = x[i * dim + c], b = x[j * dim + c];
    if (qs >= 0 && c >= qs && c < qs + 4) {
      let d = 0; for (let k = 0; k < 4; k++) d += x[i * dim + qs + k] * x[j * dim + qs + k];
      return d < 0 ? Math.abs(a + b) : Math.abs(a - b);
    }
    return Math.abs(a - b);
  };
  // 時刻 i と j が tol の中で同じか
  AL.close = (x, dim, i, j, tol, qs) => { for (let c = 0; c < dim; c++) if (diff(x, dim, i, j, c, qs) > tol[c]) return false; return true };
  // 隣どうしの差の最大(数ごと)
  AL.maxStep = (x, n, dim, qs) => { const m = new Float64Array(dim); for (let i = 0; i + 1 < n; i++) for (let c = 0; c < dim; c++) { const d = diff(x, dim, i, i + 1, c, qs); if (d > m[c]) m[c] = d } return m };
  // 0..p の間の動きの幅(数ごと)
  const range = (x, n, dim, c) => { let lo = Infinity, hi = -Infinity; for (let i = 0; i < n; i++) { const v = x[i * dim + c]; if (v < lo) lo = v; if (v > hi) hi = v } return hi - lo };
  // 一番短い周期 p(時刻の数)を探す。全ての i で x[i+p] ≒ x[i]。さらに 0..p の間に tol の minMove 倍より大きい動きがある事
  // (ゆっくり動く物が「1つ先とほぼ同じ」で周期 1 と見なされないため)。見つからなければ -1
  AL.period = (x, n, dim, tol, qs, minMove) => {
    for (let p = 1; p < n; p++) {
      let ok = true;
      for (let i = 0; i + p < n; i++) if (!AL.close(x, dim, i, i + p, tol, qs)) { ok = false; break }
      if (!ok) continue;
      let moved = false;
      for (let c = 0; c < dim && !moved; c++) if (range(x, p + 1, dim, c) > tol[c] * minMove) moved = true;
      if (moved) return p;
    }
    return -1;
  };
  // tol を ladder の倍率で順に広げて探す。返すのは {p, lvl}(lvl = 使った倍率、見つからなければ p=-1)
  AL.periodLadder = (x, n, dim, tol, qs, minMove, ladder) => {
    for (const k of ladder) { const t = tol.map(v => v * k); const p = AL.period(x, n, dim, t, qs, minMove); if (p > 0) return { p, lvl: k } }
    return { p: -1, lvl: 0 };
  };
  // 四元数の向きをそろえる(となりと逆向きなら -1 を掛ける)。キーを減らす前にする
  AL.quatCont = (x, n, dim, qs) => {
    for (let i = 1; i < n; i++) { let d = 0; for (let k = 0; k < 4; k++) d += x[(i - 1) * dim + qs + k] * x[i * dim + qs + k]; if (d < 0) for (let k = 0; k < 4; k++) x[i * dim + qs + k] *= -1 }
  };
  // 1つの数の並び(0..n-1)を、直線でつないだ時の差が tol に収まるキーだけに減らす。返すのは残すキーの番号
  AL.reduce = (x, n, dim, c, tol) => {
    const keys = [0]; let a = 0;
    while (a < n - 1) {
      let b = a + 1;
      for (let e = a + 2; e < n; e++) {
        const va = x[a * dim + c], ve = x[e * dim + c]; let ok = true;
        for (let k = a + 1; k < e; k++) { const v = va + (ve - va) * (k - a) / (e - a); if (Math.abs(v - x[k * dim + c]) > tol) { ok = false; break } }
        if (!ok) break; b = e;
      }
      keys.push(b); a = b;
    }
    return keys;
  };
  // p+1 個の記録(0..p、p は 0 に戻る所)を、K 等分の時刻に直線で引き直す
  AL.resample = (x, p, dim, K) => {
    const out = new Float32Array(K * dim);
    for (let k = 0; k < K; k++) { const s = k * p / K, i = Math.floor(s), f = s - i, j = Math.min(i + 1, p); for (let c = 0; c < dim; c++) out[k * dim + c] = x[i * dim + c] * (1 - f) + x[j * dim + c] * f }
    return out;
  };
  AL.b64 = f32 => { const u8 = new Uint8Array(f32.buffer, f32.byteOffset, f32.byteLength); let s = ''; for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768)); return typeof btoa !== 'undefined' ? btoa(s) : Buffer.from(u8).toString('base64') };
  AL.r6 = v => +(+v).toPrecision(6);
  if (typeof module !== 'undefined') module.exports = AL; else window.AL = AL;
})();
