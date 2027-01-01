# Third-party notices

chinori's own code is under the [MIT licence](LICENSE). The parts below are adapted from other projects, so those projects' licences apply to them too. No dictionary and no text of a book is in this repository.

Whoever passes on chinori, also as the command line program or the WebAssembly module, has to pass on this file, `LICENSE` and the folder `LICENSES` with it.

## MeCab

Copyright (c) 2001-2008, Taku Kudo. Copyright (c) 2004-2008, Nippon Telegraph and Telephone Corporation. From <https://github.com/taku910/mecab>, commit 61b90ba6e669dc2d7d533d4a80d206f3b31d52b1.

MeCab can be used under the GPL, the LGPL or the BSD licence. chinori uses it under the [BSD licence](LICENSES/BSD-3-Clause-MeCab.txt).

These parts are written in Blood after MeCab's C++ source, and follow it closely:

| Here | From MeCab |
| --- | --- |
| `lib/tokenize.blood`: `add_guesses`, `add_guess`, and `LONGEST_GROUP`, the default of 24 for `max-grouping-size` | `lookup` in `src/tokenizer.cpp` |
| `lib/tokenize.blood`: `cheapest`, and the main loop in `tokenize_into` and `step` with the order of its nodes | `connect` and `viterbi` in `src/viterbi.cpp` |

## Sudachi

Copyright (c) 2017-2022, 2021, 2021-2026 Works Applications Co., Ltd., as in the files below. Under the [Apache License 2.0](LICENSES/Apache-2.0.txt). From <https://github.com/WorksApplications/Sudachi>, commit 434f31d8af6ef99eee97c57317e5f097dfdfe561. It has no NOTICE file.

These parts were written in Blood after reading Sudachi's Java source, and follow it closely. All of them are changed: they are in another language, work on chinori's own structures and differ in detail.

| Here | From Sudachi |
| --- | --- |
| `lib/joins.blood`: `Number`, `Decimal`, `Problem`, `match_numeral` | `NumericParser.java` |
| `lib/joins.blood`: `join_numerals`, `belongs`, `mark` | `JoinNumericPlugin.java` |
| `lib/joins.blood`: `join_katakana`, with the least length of 3 from `sudachi.json` | `JoinKatakanaOovPlugin.java` |
| `lib/tokenize.blood`: `add_sudachi_guesses`, `Walk.divides` | `MeCabOovProviderPlugin.java`, `UTF8InputTextBuilder.java` |
| `build/build.blood`: `fold` | `DefaultInputTextPlugin.java` |
| `build/spellings.blood`: which characters are left out of `SPELLINGS` | `rewrite.def` |

## Unicode

Copyright © 1991-2027 Unicode, Inc. Under the [Unicode License V3](LICENSES/Unicode-3.0.txt).

`SPELLINGS` in `build/spellings.blood` was made from the compatibility mappings (NFKC) and lower case of the Unicode Character Database 17.0.0, by way of Python's `unicodedata`.

## Kuromoji

Copyright 2010-2018 Atilika Inc. and contributors. Under the [Apache License 2.0](LICENSES/Apache-2.0.txt). From <https://github.com/atilika/kuromoji>, commit e18ff911fdea0a93c92ec600dc6e123df363fa52.

`compound_penalty` in `lib/tokenize.blood` is written to match the calculation of Kuromoji's search mode: its cases and formula are those of `getPenaltyCost` in `ViterbiSearcher.java`, and its four numbers, 2 and 3000 for words of kanji and 7 and 1700 for others, are the defaults in `Tokenizer.java` of `kuromoji-ipadic`.

## Blood's standard library

Copyright (c) 2026 Anomaly. Under the [MIT licence](LICENSES/MIT-Blood.txt). From <https://github.com/anomalyco/blood>, tag v0.0.30, commit c28f09053cb2fdabfd3bd6ee6aa8222ad3614309.

None of it is in chinori's source, but the compiler puts the parts that chinori uses, and its runtime, into the command line program and the WebAssembly module.

The command line program also gets the library's table of upper and lower case (`std/unicode.blood`), made from the Unicode Character Database. Copyright © 1991-2026 Unicode, Inc., under the [Unicode License V3](LICENSES/Unicode-3.0.txt).

## Dictionaries

`chinori build` copies a dictionary's licence into the file it makes, and `Dictionary.notice` returns it, after a sentence that says the data was converted. Whoever passes on such a file, or a program or page that contains one, has to pass on those terms too: those of [IPADIC](https://github.com/lindera/mecab-ipadic/blob/main/COPYING), or for [SudachiDict](https://github.com/WorksApplications/SudachiDict/blob/develop/LEGAL) the Apache License 2.0 and the notices of UniDic and NEologd.
