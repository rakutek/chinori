# Changes

## 0.1.0, 1 January 2027

The first version.

- Splits text into words and finds their parts of speech, base forms and readings, with IPADIC as MeCab does.
- Reads SudachiDict, splitting much as Sudachi does, with code adapted from it: the modes A (`Mode.Search`), B (`Mode.Middle`) and C (`Mode.Normal`), normalized forms, and joined numbers and katakana (`Options.join`).
- Splits long compounds for a search index, also with IPADIC.
- Words of your own, one at a time (`add_word`) or from a CSV (`add_words`, `-u`).
- Dictionaries are compiled into one file, which contains their licence. A damaged file, or one made to crash the program, is refused when it's loaded.
- A summary for AI assistants in `llms.txt`.
- Third-party notices in `THIRD_PARTY_NOTICES.md`.
- A command line program, and a WebAssembly module for browsers and Node with a demo page.
