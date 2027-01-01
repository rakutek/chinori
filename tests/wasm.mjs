// node tests/wasm.mjs <chinori.wasm> <dictionary> <its source>: the module in Node, through chinori.js.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Chinori } from "../wasm/js/chinori.js";

const [, , wasm, dictionary, source] = process.argv;
const module = new WebAssembly.Module(readFileSync(wasm));
assert.throws(() => new Chinori(module, new Uint8Array(100)));
const damaged = readFileSync(dictionary);
damaged[damaged.length >> 1] ^= 1;
assert.throws(() => new Chinori(module, damaged));
const c = new Chinori(module, readFileSync(dictionary));
const words = (text, options) => c.analyze(text, options).map((m) => m.surface).join("/");
assert.equal(words("すもももももももものうち"), "すもも/も/もも/も/もも/の/うち");
assert.equal(words("関西国際空港"), "関西国際空港");
assert.equal(words("関西国際空港", { mode: "search" }), "関西/国際/空港");
assert.equal(words("関西国際空港", { mode: "middle" }), "関西国際空港");
assert.throws(() => words("空港", { mode: "A" }), /no mode/);
assert.equal(words(""), "");
assert.deepEqual(c.analyze("住ん\"\u0000")[0], {
  surface: "住ん", partOfSpeech: "動詞,自立,*,*,五段・マ行,連用タ接続", baseForm: "住む", normalizedForm: "住む", reading: "スン", pronunciation: "スン", origin: "known",
});
c.addWord({ surface: "ちのり丸", reading: "チノリマル" });
assert.equal(c.analyze("ちのり丸だ")[0].reading, "チノリマル");
assert.throws(() => c.addWord({ surface: "あ", reading: "ア", partOfSpeech: "ない" }));
c.addWords('\uFEFF# mine\r\n海苔巻き丸,ノリマキマル\r\n血のり,チノリ,"名詞,一般,*,*,*,*",-9000\r\n');
assert.equal(words("海苔巻き丸と血のり"), "海苔巻き丸/と/血のり");
assert.equal(c.analyze("血のり")[0].partOfSpeech, "名詞,一般,*,*,*,*");
assert.throws(() => c.addWords("東京都立,ア\n大学"), (e) => e.line === 2 && /a reading/.test(e.message));
assert.equal(words("東京都立"), "東京/都立");
c.addWords("");
assert.match(c.notice, /^The dictionary in this file was converted by chinori/);
assert.ok(c.notice.endsWith(readFileSync(`${source}/COPYING`, "utf8")));
assert.ok(c.analyze("東京に住む。".repeat(20000)).length === 80000);
c.close();
assert.throws(() => c.analyze("あ"), /closed/);
assert.throws(() => c.addWords("あ,ア"), /closed/);
console.log("ok");
