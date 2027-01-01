#!/bin/sh
# wasm/demo/build.sh <dictionary made from IPADIC> <new folder>: puts all that the page needs in the folder.
set -eu
dictionary=$(realpath "$1")
mkdir "$2"
to=$(realpath "$2")
cd "$(dirname "$0")/../.."
cp wasm/demo/index.html wasm/js/chinori.js wasm/js/chinori.wasm "$to"
cp "$dictionary" "$to/ipadic.bin"
# The page shows each part under its heading.
part() { printf '=== %s\n' "$1"; cat "$2"; }
{
  part "chinori（MIT）" LICENSE
  part "ほかのプロジェクトをもとにした部分の一覧" THIRD_PARTY_NOTICES.md
  part "MeCab（BSD）" LICENSES/BSD-3-Clause-MeCab.txt
  part "Sudachi と Kuromoji（Apache License 2.0）" LICENSES/Apache-2.0.txt
  part "Unicode（Unicode License V3）" LICENSES/Unicode-3.0.txt
  part "Blood の標準ライブラリ（MIT）" LICENSES/MIT-Blood.txt
} > "$to/licenses.txt"
