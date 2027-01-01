# 血のり chinori

[Blood](https://blood-lang.org) で書いた日本語の形態素解析です。文を単語に分け、品詞、基本形、読みを調べます。Go の kagome や Rust の Lindera にあたります。名前は血のりと、MeCab の由来のめかぶに近い海苔からです。[English](README.md)

> バージョン 0.1、Blood 0.0.30 用です。API と辞書ファイルの形式は変わります。
>
> 非公式のプロジェクトです。MeCab、Sudachi、IPADIC、SudachiDict など、ここに名前を挙げたプロジェクトの作者とは関係がなく、承認も受けていません。Claude Code を使って書きました。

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

- **MeCab に合わせた分け方**（IPADIC）。変更のたびに、同じ辞書を使う MeCab 0.996 と[比べています](tests/compare.py)。辞書の単語や珍しい文字を混ぜて作った 2 万行のうち、違うのは 2 行で、どちらもコストが同点の分け方です。
- **辞書は 1 ファイル**。39 万語の IPADIC が 18 MB になります。WebAssembly 版の本体は約 130 KB です。
- **新しい辞書**。SudachiDict も読め、Sudachi に近い分け方をします。2026 年 10 月版を使い、小説 5 編、約 38.7 万語で SudachiPy 0.7.0 と[比べる](tests/sudachi.py)と、違ったのは 2 か所でした。
- **速さ**。M5 Max の 1 スレッドで 300 万字を分けるのに、IPADIC で 0.53 秒、SudachiDict で 0.89 秒でした（[測り方](#速さ)）。
- **検索用の分割**。`Mode.Search` は長い複合語も分けます。関西国際空港は、関西、国際、空港になります。
- **自分の単語**。名前や専門用語を、`add_word` で 1 語ずつ、または CSV からまとめて足せます。1 万語足すと、[下](#速さ)の IPADIC での計測は、全体で 0.52 秒から 0.56 秒になりました。
- C のコードも、ファイルやネットワークへのアクセスも要りません（`caps: []`）。

## 辞書を作る

辞書は同梱していません。IPADIC は小さい代わりに 2007 年のものです。SudachiDict は 163 万語あり、数か月ごとに新しくなりますが、ファイルは 170 MB になります。

IPADIC（UTF-8）から作る場合:

```sh
git clone --depth 1 https://github.com/lindera/mecab-ipadic
blood build chinori_cli.main --release -o bin/chinori
bin/chinori build mecab-ipadic ipadic.chinori
echo すもももももももものうち | bin/chinori -d ipadic.chinori
```

SudachiDict（small と core）から作る場合:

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

SudachiDict では、表記の揺れをまとめた `normalized_form`（附属なら付属）も取れます。`Mode.Search` は辞書に書かれた位置で分けます。Sudachi の A 単位にあたります。`Mode.Middle` は、その中間の B 単位です。何も指定しなければ C 単位です。

| | 選挙管理委員会 |
| --- | --- |
| `Mode.Normal` | 選挙管理委員会 |
| `Mode.Middle`、`-m` | 選挙 管理 委員会 |
| `Mode.Search`、`-s` | 選挙 管理 委員 会 |

Sudachi と同じように、数と、辞書に全体が載っていないカタカナの並びは、1 語につなぎます（二十七、1,000、ヴァルカン）。`.{ join: false }` でやめられます。

- 数は、最初の数詞の品詞になり、`origin` は `Number` です。`base_form` は半角にした表記、`reading` は数詞の読みをつないだもの、`normalized_form` は算用数字です（二十七なら 27、1,000 なら 1000）。
- カタカナは、辞書にない単語として扱います。普通名詞などになり、読みは付きません。
- どちらも `Mode` によらず 1 語のままです。自分で足した単語は、つなぎません。

## コマンド

`bin/chinori` は標準入力の文を 1 行ずつ分け、MeCab と同じ形で出します。`-w` は単語だけ、`-y` は読みだけを出し、`-m` と `-s` は複合語を分けます。`-d` がなければ、環境変数 `CHINORI_DICTIONARY` の辞書を使います。

## 自分の単語

1 行に 1 語、表記、読み、品詞、コストの順に書いた CSV を `-u` で渡します。`-u` は何度でも使えます。

```csv
# 品詞とコストは省略できます
ちのり丸,チノリマル
血のり,チノリ,"名詞,一般,*,*,*,*",-5000
```

```sh
echo ちのり丸だ | bin/chinori -d ipadic.chinori -u words.csv
```

- 品詞は、辞書と同じ書き方で 6 項目を書き、`"` で囲みます。省略すると固有名詞（`名詞,固有名詞,一般,*,*,*`）になります。
- コストは小さいほど選ばれやすくなります。省略すると -10000 で、ほとんどの場合に選ばれます。同じ表記ならコストの小さいほう、コストも同じなら先に足したほうが選ばれます。
- 空行と `#` で始まる行は飛ばします。誤りがあれば行番号と理由を返し、そのファイルの単語は 1 つも足しません。

## 使う

`package.blood` の `deps` に足します。

```blood
deps: [
    Dep { name: "chinori", source: .Git { url: "https://github.com/rakutek/chinori.git", tag: "v0.1.0", path: "lib" }, caps: [] }
]
```

- `analyze` は、単語ごとにすべてを調べて返します。
- `tokenize` は位置だけを返します。品詞や読みは、必要な単語についてだけ `d.reading(t, text)` などで調べられます。
- `tokenize_into` は作業用のメモリを使い回します。たくさんの文を続けて処理するときに使います。

```blood
d.add_word(chinori.Word { surface: "ちのり丸", reading: "チノリマル" })?
d.add_words("血のり,チノリ\n海苔巻き丸,ノリマキマル\n")?  // CSV の中身。ファイルは読みません
let words = d.tokenize("関西国際空港", .{ mode: .Search })
```

AI に使い方を渡すときは、[llms.txt](llms.txt)（英語）にまとめてあります。

## ブラウザと Node

npm では配っていないので、このリポジトリから作ります。

```sh
blood build chinori_wasm.open --target wasm32-unknown-unknown --emit cdylib --release -o wasm/js/chinori.wasm
```

```js
import { Chinori } from "./wasm/js/chinori.js";
const c = new Chinori(await WebAssembly.compile(wasmBytes), dictionaryBytes);
c.analyze("東京に住んだ", { mode: "search" });  // surface、baseForm、normalizedForm、reading など
c.addWords("血のり,チノリ\n海苔巻き丸,ノリマキマル\n");  // CSV の中身。1 語なら addWord
```

`wasm/demo` はデモのページです。`wasm/demo/build.sh ipadic.chinori <新しいフォルダ>` で、辞書やライセンスも含めて、必要なファイルがそのフォルダにそろいます。

## できないこと

- 辞書にない単語は文字の種類から推測し、読みは付きません。
- SudachiDict を使っても、Sudachi とまったく同じ分け方にはなりません。上の 2 か所という数は、3 つの分け方のそれぞれで同じでした。使った小説は[下](#速さ)に挙げたものです。記号と数が入り混じった珍しい並びでは、もう少し違います。数の読みは、七百がシチヒャクかナナヒャクかのように、違うことがあります。
- UniDic や NEologd では試していません。
- N-best と部分的な解析はありません。
- SudachiDict では、ＧＩＴ、ｶﾅ、㈱ も GIT、カナ、(株) として見つかります。2 文字で書く ｶﾞ は見つかりません。Sudachi と違い、「ーー」のような長音の繰り返しや、漢字（かんじ）のような括弧の読み仮名も、そのまま調べます。IPADIC では、どれもそのまま調べます。
- 壊れた辞書や細工された辞書は、読み込むときにエラーになります。ただし、分け方をおかしくしたり、とても遅くしたりする細工までは見分けられません。信頼できる辞書だけを読み込んでください。

## テスト

```sh
blood test
python3 tests/cli.py bin/chinori
python3 tests/compare.py bin/chinori ipadic.chinori <MeCab の辞書> mecab-ipadic   # mecab を使います
node tests/wasm.mjs wasm/js/chinori.wasm ipadic.chinori mecab-ipadic
python3 tests/sudachi.py bin/chinori sudachi.chinori <文章>   # sudachipy と sudachidict_core を使います
```

最後の 1 つは SudachiDict が要るので、GitHub Actions ではそれ以外を実行しています。

## 速さ

`python3 tests/speed.py bin/chinori ipadic.chinori <文章> [<MeCab の辞書>]` で測れます。次の数字は、2027 年 1 月 1 日に、Blood 0.0.30 の `--release` で作ったバージョン 0.1.0 で測ったものです。

- M5 Max の Mac（macOS 26.5.1）、1 スレッド。プログラム全体を 3〜10 回動かしたうちの最短から、読み込みの時間を引いています。
- IPADIC は lindera/mecab-ipadic のコミット fec4659、SudachiDict は 20261015 版の small と core。
- 文章は 300 万字（8.9 MB）。[青空文庫](https://www.aozora.gr.jp/)の小説 5 編を繰り返したものです。夏目漱石『吾輩は猫である』『こころ』、宮沢賢治『銀河鉄道の夜』、太宰治『人間失格』、芥川龍之介『羅生門』で、このリポジトリには入っていません。

| | IPADIC | SudachiDict |
| --- | --- | --- |
| 辞書の読み込み | 8 ミリ秒 | 43 ミリ秒 |
| 分けて、すべてを出力 | 0.53 秒 | 0.89 秒 |
| 分けて、単語だけを出力 | 0.38 秒 | 0.71 秒 |

## 謝辞

chinori は、次の方々の成果の上に成り立っています。

- 工藤拓さんの [MeCab](https://taku910.github.io/mecab/)。最もよい分け方の探し方と、辞書にない単語の推測のしかたは、MeCab をもとに書きました。辞書の形式と出力の形も合わせています。
- ワークスアプリケーションズの [Sudachi](https://github.com/WorksApplications/Sudachi)。SudachiDict を使うときの、数とカタカナのつなぎ方と、辞書にない単語の推測のしかたは、Sudachi をもとに書きました。
- アティリカの [Kuromoji](https://github.com/atilika/kuromoji)。検索用の分割で長い語に足すコストは、Kuromoji の検索モードの計算に合わせて書きました。
- [kagome](https://github.com/ikawaha/kagome) と [Lindera](https://github.com/lindera/lindera)。ほかの言語での形態素解析ライブラリの手本です。
- [Crawdad](https://github.com/daac-tools/crawdad)。よく使う文字から順に小さい番号を付けてトライを小さくする、同じ方法が使われています。
- [Apache Lucene](https://github.com/apache/lucene) の Kuromoji。ほかの欄と同じ基本形や発音を省き、カタカナを 1 文字 1 バイトで持つ、同じ方法が使われています。
- IPADIC、UniDic、NEologd、SudachiDict を作った方々と、青空文庫のボランティアの皆さん。

## ライセンス

chinori のコードは [MIT](LICENSE) です。MeCab と Sudachi をもとに書いた部分には、元のライセンス（BSD と Apache License 2.0）も適用されます。Unicode のデータから作った表には Unicode License が適用されます。コマンドと WebAssembly には、Blood の標準ライブラリ（MIT）の一部も入ります。一覧は [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) にあります。chinori を配るときは、コマンドや WebAssembly の形でも、このファイルと `LICENSE`、`LICENSES` を一緒に配ってください。`wasm/js` で `npm pack` を実行すると、自動で入ります。

IPADIC には[別のライセンス](https://github.com/lindera/mecab-ipadic/blob/main/COPYING)があります。SudachiDict は [Apache 2.0](https://github.com/WorksApplications/SudachiDict/blob/develop/LEGAL) で、UniDic と NEologd の表示も含みます。辞書を配るときは著作権表示と条件を付ける必要があります。作った辞書ファイルには、変換したことを示す 1 文に続けて、その全文が入っていて、`d.notice()` で取り出せます。
