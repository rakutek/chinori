// chinori in a browser, a worker, Node or Deno. Copyright (c) 2027 raku, MIT licence. chinori.wasm also has
// parts under other licences: pass on LICENSE, THIRD_PARTY_NOTICES.md and LICENSES with it.

const encoder = new TextEncoder();
const decoder = new TextDecoder();

/**
 * @typedef {object} Morpheme
 * @property {string} surface
 * @property {string} partOfSpeech Six fields with commas between them; "*" is an empty one.
 * @property {string} baseForm
 * @property {string} normalizedForm One spelling for all of a word's, such as 付属 for 附属, and 27 for 二十七,
 *   if the dictionary is SudachiDict. Otherwise the base form.
 * @property {string | null} reading In katakana; null for a word the dictionary doesn't have.
 * @property {string | null} pronunciation
 * @property {"known" | "unknown" | "own" | "number"} origin "number" is several numerals joined into one.
 */

export class Chinori {
  #e;
  #handle;

  /**
   * @param {WebAssembly.Module} module `chinori.wasm`
   * @param {Uint8Array} dictionary A dictionary made by `chinori build`.
   */
  constructor(module, dictionary) {
    this.#e = new WebAssembly.Instance(module, {}).exports;
    this.#e.__wasm_call_ctors?.();
    this.#handle = this.#with([dictionary], (d) => this.#e.chinori_open(...d));
    if (this.#handle === 0n) throw new Error("chinori: not a dictionary for this version, or a damaged one");
  }

  /**
   * @param {string} text
   * @param {{mode?: "normal" | "middle" | "search", join?: boolean}} [options] "search" also splits long
   *   compounds, and "middle" only the longest, which takes SudachiDict. Without `join`, which only
   *   matters with SudachiDict, numerals stay apart, and so does katakana around a guess.
   * @returns {Morpheme[]}
   */
  analyze(text, { mode = "normal", join = true } = {}) {
    const number = ["normal", "middle", "search"].indexOf(mode);
    if (number < 0) throw new Error(`chinori: no mode ${mode}`);
    const length = this.#with([encoder.encode(text)], (t) => this.#e.chinori_analyze(this.#handle, ...t, number, join ? 1 : 0));
    return JSON.parse(this.#answer(length)).map(([surface, partOfSpeech, baseForm, normalizedForm, reading, pronunciation, origin]) =>
      ({ surface, partOfSpeech, baseForm, normalizedForm, reading, pronunciation, origin }));
  }

  /** @param {{surface: string, reading: string, partOfSpeech?: string, cost?: number}} word */
  addWord({ surface, reading, partOfSpeech = "", cost = -10000 }) {
    const ok = this.#with([surface, reading, partOfSpeech].map((s) => encoder.encode(s)),
      (s, r, p) => this.#e.chinori_add_word(this.#handle, ...s, ...r, ...p, cost));
    if (!ok) throw new Error(`chinori: the dictionary has no part of speech ${partOfSpeech || "for proper nouns"}`);
  }

  /**
   * Adds the words of a CSV with a surface, reading, part of speech and cost on each line. The last two
   * can be left out, and a part of speech goes in double quotes. If a line is wrong, no word is added.
   * @param {string} csv
   * @throws {Error} with the number of the wrong line as `line`
   */
  addWords(csv) {
    const length = this.#with([encoder.encode(csv)], (c) => this.#e.chinori_add_words(this.#handle, ...c));
    const [line, reason] = JSON.parse(this.#answer(length));
    if (line) throw Object.assign(new Error(`chinori: line ${line}: ${reason}`), { line });
  }

  /** The licence of the dictionary's data. */
  get notice() { return this.#answer(this.#e.chinori_notice(this.#handle)); }

  close() { this.#e.chinori_close(this.#handle); }

  #answer(length) {
    const n = Number(length);
    if (n === 0) throw new Error("chinori: closed");
    const at = this.#e.blood_alloc(n, 16) >>> 0;
    if (at === 0) throw new Error("chinori: out of memory");
    try {
      this.#e.chinori_answer(this.#handle, at, n);
      return decoder.decode(new Uint8Array(this.#e.memory.buffer, at, n));
    } finally { this.#e.blood_free(at, n); }
  }

  /** Lends each of `buffers` to `call` as a pointer and a length. */
  #with(buffers, call) {
    const lent = [];
    try {
      for (const b of buffers) {
        const at = b.length === 0 ? 0 : this.#e.blood_alloc(b.length, 16) >>> 0;
        if (b.length > 0 && at === 0) throw new Error("chinori: out of memory");
        lent.push([at, b.length]);
        new Uint8Array(this.#e.memory.buffer).set(b, at);
      }
      return call(...lent);
    } finally { for (const [at, n] of lent) if (n > 0) this.#e.blood_free(at, n); }
  }
}
