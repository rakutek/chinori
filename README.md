# chinori

Japanese morphological analysis in [Blood](https://blood-lang.org): it splits text into words and finds their parts of speech, base forms and readings, like kagome for Go and Lindera for Rust. 血のり (*chinori*) is stage blood, and *nori* is seaweed, as is the *mekabu* that MeCab is named after. [日本語](README.ja.md)

> Version 0.1, for Blood 0.0.30. The API and the dictionary file will change.
>
> This is an unofficial project. It has no connection with the makers of MeCab, Sudachi, IPADIC, SudachiDict or the other projects named here, and they don't endorse it. It was written with Claude Code.

```blood
let d = chinori.Dictionary.from_bytes(std.sys.Fs.read("ipadic.chinori")?)?
for m in d.analyze("東京に住んだ", .{}) {
    std.sys.Stdio.write_out("${m.surface} ${m.base_form} ${m.reading ?? "-"}\n")?
}
// 東京 東京 トウキョウ
// に に ニ
// 住ん 住む スン
// だ だ ダ
```

- **Made to split text as MeCab does** with IPADIC. Each change is [compared](tests/compare.py) with MeCab 0.996 on the same dictionary, over 20,000 lines made up of its words and odd characters. Two lines differ, each between splits that cost the same.
- **One file**: IPADIC's 390,000 words take 18 MB, and the WebAssembly module is about 130 KB.
- **A current dictionary too**: it also reads SudachiDict, here the version of October 2026, and then splits text much as Sudachi does. [Compared](tests/sudachi.py) with SudachiPy 0.7.0 on the same dictionary, 2 places differed in five novels of 387,000 words.
- **Speed**: on an M5 Max, one thread splits 3 million characters in 0.53 seconds with IPADIC and 0.89 with SudachiDict ([how it's measured](#speed)).
- **Splitting for search**: `Mode.Search` also splits long compounds, so 関西国際空港 is 関西, 国際 and 空港.
- **Words of your own**, one at a time with `add_word` or many from a CSV. With ten thousand of them the run [below](#speed) with IPADIC took 0.56 seconds in all instead of 0.52.
- No C code, and no access to files or the network (`caps: []`).

## Make a dictionary

None is included. IPADIC is small, but from 2007. SudachiDict has 1.6 million words and new versions every few months, and makes a file of 170 MB.

IPADIC, in UTF-8:

```sh
git clone --depth 1 https://github.com/lindera/mecab-ipadic
blood build chinori_cli.main --release -o bin/chinori
bin/chinori build mecab-ipadic ipadic.chinori
echo すもももももももものうち | bin/chinori -d ipadic.chinori
```

SudachiDict, small and core:

```sh
mkdir sudachi && cd sudachi
s3=http://sudachi.s3-website-ap-northeast-1.amazonaws.com/sudachidict-raw
github=https://raw.githubusercontent.com/WorksApplications
curl -O $s3/20261015/small_lex.zip -O $s3/20261015/core_lex.zip -O $s3/matrix.def.zip
curl -O $github/SudachiDict/develop/LEGAL -O $github/SudachiDict/develop/LICENSE-2.0.txt
curl -O $github/Sudachi/develop/src/main/resources/char.def -O $github/Sudachi/develop/src/main/resources/unk.def
unzip '*.zip' && cd ..
bin/chinori build sudachi sudachi.chinori
```

Its words also have a `normalized_form`, one spelling for all of a word's (付属 for 附属), and `Mode.Search` splits them where the dictionary says, which is Sudachi's mode A. `Mode.Middle` is its mode B, and without either it's mode C.

| | 選挙管理委員会 |
| --- | --- |
| `Mode.Normal` | 選挙管理委員会 |
| `Mode.Middle`, `-m` | 選挙 管理 委員会 |
| `Mode.Search`, `-s` | 選挙 管理 委員 会 |

As in Sudachi, a number is one word, and so is a run of katakana that the dictionary doesn't have all of: 二十七, 1,000, ヴァルカン. `.{ join: false }` turns that off.

- A number has the part of speech of its first numeral, and its `origin` is `Number`. The `base_form` is how it's written, at half width, the `reading` is its numerals' together, and the `normalized_form` is in digits: 27 for 二十七, 1000 for 1,000.
- Joined katakana is a word the dictionary doesn't have: a common noun or the like, without a reading.
- No mode splits either. Words of your own are never joined.

## On the command line

`bin/chinori` reads text and prints each line's words as MeCab does. `-w` prints only the words, `-y` only the reading, and `-m` and `-s` split compounds. Without `-d` it takes the dictionary that `CHINORI_DICTIONARY` names.

## Words of your own

`-u` takes a CSV with a word on each line: surface, reading, part of speech and cost. It can be given more than once.

```csv
# the part of speech and the cost can be left out
ちのり丸,チノリマル
血のり,チノリ,"名詞,一般,*,*,*,*",-5000
```

```sh
echo ちのり丸だ | bin/chinori -d ipadic.chinori -u words.csv
```

- The part of speech is all six fields, as the dictionary writes them, in double quotes. Without one the word is a proper noun (`名詞,固有名詞,一般,*,*,*`).
- A lower cost is likelier. Without one it's -10000, which wins against nearly everything. Of two words with the same spelling the cheaper one wins, or else the one added first.
- Empty lines and those that start with `#` don't count. A mistake is reported with its line and the reason, and then no word of that file is added.

## Use it

Add it to the `deps` of your `package.blood`:

```blood
deps: [
    Dep { name: "chinori", source: .Git { url: "https://github.com/rakutek/chinori.git", tag: "v0.1.0", path: "lib" }, caps: [] }
]
```

- `analyze` looks everything up for every word.
- `tokenize` only says where the words are. Ask for what you need with `d.reading(t, text)` and the like.
- `tokenize_into` reuses its working memory, for many texts in a row.

```blood
d.add_word(chinori.Word { surface: "ちのり丸", reading: "チノリマル" })?
d.add_words("血のり,チノリ\n海苔巻き丸,ノリマキマル\n")?  // the text of a CSV; it reads no files
let words = d.tokenize("関西国際空港", .{ mode: .Search })
```

[llms.txt](llms.txt) is a summary of all this for AI assistants.

## Browsers and Node

There is no npm package, so build the module from this repository:

```sh
blood build chinori_wasm.open --target wasm32-unknown-unknown --emit cdylib --release -o wasm/js/chinori.wasm
```

```js
import { Chinori } from "./wasm/js/chinori.js";
const c = new Chinori(await WebAssembly.compile(wasmBytes), dictionaryBytes);
c.analyze("東京に住んだ", { mode: "search" });  // surface, baseForm, normalizedForm, reading and so on
c.addWords("血のり,チノリ\n海苔巻き丸,ノリマキマル\n");  // the text of a CSV; addWord adds one
```

`wasm/demo` is a page to try it on. `wasm/demo/build.sh ipadic.chinori <new folder>` puts all it needs in that folder, with the dictionary and the licences.

## Limits

- Words the dictionary doesn't have are guessed from the kind of their characters, and have no reading.
- With SudachiDict the words are not quite always those of Sudachi. The figure above is for each of the three modes; the novels are the ones named [below](#speed). Unusual mixes of symbols and numerals differ more often. The reading of a number can differ, as シチヒャク and ナナヒャク for 七百.
- UniDic and NEologd are untested.
- There is no N-best and no partial analysis.
- With SudachiDict, ＧＩＴ, ｶﾅ and ㈱ are found as GIT, カナ and (株), but not ｶﾞ, which is two characters. Unlike Sudachi it looks up repeated long marks, as in ーー, and readings in brackets, as in 漢字（かんじ）, as they are. With IPADIC all are looked up as they are.
- A damaged dictionary, or one made to crash the program, is an error when it's loaded. One made to split text wrongly, or very slowly, isn't noticed. Load only dictionaries you trust.

## Tests

```sh
blood test
python3 tests/cli.py bin/chinori
python3 tests/compare.py bin/chinori ipadic.chinori <MeCab dictionary> mecab-ipadic   # uses mecab
node tests/wasm.mjs wasm/js/chinori.wasm ipadic.chinori mecab-ipadic
python3 tests/sudachi.py bin/chinori sudachi.chinori <text>   # uses sudachipy and sudachidict_core
```

GitHub Actions runs all but the last one, which needs SudachiDict.

## Speed

`python3 tests/speed.py bin/chinori ipadic.chinori <text> [<MeCab dictionary>]` measures it. These figures are of version 0.1.0 on 1 January 2027, built with Blood 0.0.30 `--release`:

- A Mac with an M5 Max and macOS 26.5.1, one thread. Each is the least of 3 to 10 runs of the whole program, less the time to load.
- IPADIC from lindera/mecab-ipadic, commit fec4659, and SudachiDict 20261015, small and core.
- 3 million characters (8.9 MB): five novels from [Aozora Bunko](https://www.aozora.gr.jp/), repeated. They are 吾輩は猫である and こころ by Natsume Sōseki, 銀河鉄道の夜 by Miyazawa Kenji, 人間失格 by Dazai Osamu and 羅生門 by Akutagawa Ryūnosuke, and not in this repository.

| | IPADIC | SudachiDict |
| --- | --- | --- |
| Load the dictionary | 8 ms | 43 ms |
| Split, and print everything | 0.53 s | 0.89 s |
| Split, and print the words | 0.38 s | 0.71 s |

## Thanks

chinori builds on the work of others:

- [MeCab](https://taku910.github.io/mecab/) by Taku Kudo, from which it adapts the search and the guesses for unknown words, and whose dictionary format and output it follows.
- [Sudachi](https://github.com/WorksApplications/Sudachi) by Works Applications, from which it adapts how numbers and katakana are joined and words are guessed with SudachiDict.
- [Kuromoji](https://github.com/atilika/kuromoji) by Atilika, whose search mode the penalty for long words is written to match.
- [kagome](https://github.com/ikawaha/kagome) and [Lindera](https://github.com/lindera/lindera), which showed what such a library can be in other languages.
- [Crawdad](https://github.com/daac-tools/crawdad) numbers characters with the frequent ones first to keep a trie small, and the same method is used here.
- The Kuromoji of [Apache Lucene](https://github.com/apache/lucene) leaves out base forms and pronunciations that repeat another field and stores katakana in one byte each, and the same methods are used in chinori's dictionaries.
- The makers of IPADIC, UniDic, NEologd and SudachiDict, without whose dictionaries it could do nothing, and the volunteers of Aozora Bunko.

## Licence

chinori's own code is [MIT](LICENSE). To the parts adapted from MeCab and Sudachi their licences apply too, BSD and Apache 2.0, and to a table made from Unicode's data the Unicode License. The program and the WebAssembly module also contain parts of Blood's standard library (MIT). [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) lists them. Pass it on with `LICENSE` and `LICENSES` wherever chinori goes, also as a program or a WebAssembly module; `npm pack` in `wasm/js` puts them in.

IPADIC has [its own licence](https://github.com/lindera/mecab-ipadic/blob/main/COPYING), and SudachiDict is under [Apache 2.0](https://github.com/WorksApplications/SudachiDict/blob/develop/LEGAL) with notices of UniDic and NEologd. These must go wherever the dictionary goes. A compiled dictionary contains them in full, after a sentence that says it was converted, and `d.notice()` returns them.
