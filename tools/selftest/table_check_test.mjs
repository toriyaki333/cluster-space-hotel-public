// tables.js の tableCheck(席が机のほうを向いているか)を、わざと作った席で本当に動かす(2026-12-21 指示 20261221120300170「机に背を向けておくなんておかしいやろ」)
// 机に背を向けた席は ok でない・机を向いた席は ok・長いソファの端(机の真ん中から少し横)は前の線が天板に当たれば ok・机が遠い席は確かめない
import path from 'path'; import {pathToFileURL} from 'url';
const R = process.argv[2] || '.', {tableCheck} = await import(pathToFileURL(path.resolve(R, 'tools/export/tables.js')).href);
const T = [{x: 0, y: .55, z: 0, r: .42}], p = {x: 0, y: .45, z: .95}, want = [];
const c = (name, got, exp) => { if (got !== exp) want.push(`${name}: ${got}(${exp} のはず)`) };
c('机へ向いた席', tableCheck(T, p, {x: 0, z: -1}).ok, true);
c('机に背を向けた席(7F の丸い背の椅子の見本の向き)', tableCheck(T, p, {x: 0, z: 1}).ok, false);
c('横を向いた席', tableCheck(T, p, {x: 1, z: 0}).ok, false);
c('ソファの端の席(前の線が天板に当たる)', tableCheck([{x: 0, y: .45, z: 0, r: .55}], {x: .5, y: .45, z: 1.5}, {x: 0, z: -1}).ok, true);
c('机が遠い席は確かめない', tableCheck(T, {x: 0, y: .45, z: 5}, {x: 0, z: 1}), null);
c('上の階の机は数えない', tableCheck([{x: 0, y: 8, z: 0, r: .42}], p, {x: 0, z: 1}), null);
if (want.length) { console.log(want.join('\n')); process.exit(1) }
console.log('tableCheck: 6 つとも合う');
