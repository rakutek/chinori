#!/usr/bin/env python3
"""The command line program, with two dictionaries of a few words: one like IPADIC, one like SudachiDict.

usage: cli.py <chinori>
"""
import os
import pathlib
import subprocess
import sys
import tempfile

chinori = os.path.abspath(sys.argv[1])
NOUN, PROPER = "名詞,一般,*,*,*,*", "名詞,固有名詞,一般,*,*,*"
COMMON = {
    "matrix.def": "1 1\n0 0 0\n",
    "char.def": "DEFAULT 0 1 0\nSPACE 0 1 0\nKANJI 0 0 2\n0x0020 SPACE\n0x4E00..0x9FA5 KANJI\n",
    "unk.def": f"DEFAULT,0,0,4000,{NOUN}\nSPACE,0,0,4000,{NOUN}\nKANJI,0,0,9000,{NOUN}\n",
}
IPADIC = {
    "nouns.csv": f"東京,0,0,3000,{PROPER},東京,トウキョウ,トーキョー\n京都,0,0,3000,{PROPER},京都,キョウト,キョート\n都,0,0,4000,{NOUN},都,ト,ト\n",
    "COPYING": "the terms of IPADIC",
}


def sudachi(surface, reading, unit, a="*", b="*"):
    return f"{surface},0,0,1000,{surface},名詞,普通名詞,一般,*,*,*,{reading},{surface},*,{unit},{a},{b},*,*\n"


# The parts are numbered through both files, small_lex.csv first, though core_lex.csv sorts before it.
SUDACHI = {
    "small_lex.csv": sudachi("選挙", "センキョ", "A") + sudachi("管理", "カンリ", "A") + sudachi("委員", "イイン", "A") + sudachi("会", "カイ", "A"),
    "core_lex.csv": sudachi("委員会", "イインカイ", "B", "2/3") + sudachi("選挙管理委員会", "センキョカンリイインカイ", "C", "0/1/2/3", "0/1/4"),
    "LEGAL": "the terms of SudachiDict",
    "LICENSE-2.0.txt": "Apache",
}


def run(*arguments, text="", env=None):
    environment = {k: v for k, v in os.environ.items() if k != "CHINORI_DICTIONARY"} | (env or {})
    r = subprocess.run([chinori, *map(str, arguments)], input=text.encode(), capture_output=True, env=environment)
    return r.returncode, r.stdout.decode(), r.stderr.decode()


def check(got, code, out="", error=""):
    """`error` only has to be in what's printed; without one nothing may be."""
    assert got[:2] == (code, out) and (error in got[2] if error else not got[2]), (got, (code, out, error))


with tempfile.TemporaryDirectory() as name:
    at = pathlib.Path(name)
    for source, files in (("ipadic", IPADIC), ("sudachi", SUDACHI)):
        (at / source).mkdir()
        for file, text in (COMMON | files).items():
            (at / source / file).write_text(text, encoding="utf-8")
        check(run("build", at / source, at / f"{source}.chinori"), 0)
    ipadic, both = at / "ipadic.chinori", at / "sudachi.chinori"
    assert b"the terms of IPADIC" in ipadic.read_bytes()
    assert b"was converted by chinori" in both.read_bytes() and b"the terms of SudachiDict\n\nApache" in both.read_bytes()

    # What it prints.
    full = f"東京\t{PROPER},東京,トウキョウ,トーキョー\n都\t{NOUN},都,ト,ト\nＡ\t{NOUN},*\nEOS\nEOS\n"
    check(run("-d", ipadic, text="東京都 Ａ\n\n"), 0, full)
    check(run(text="東京都 Ａ\n\n", env={"CHINORI_DICTIONARY": str(ipadic)}), 0, full)
    check(run("-d", ipadic, "-w", text="東京都 Ａ\n京都"), 0, "東京 都 Ａ\n京都\n")
    check(run("-d", ipadic, "-y", text="東京都 Ａ\n"), 0, "トウキョウトＡ\n")
    check(run("-d", ipadic, text=""), 0)
    for flags, words in (((), "選挙管理委員会"), (("-m",), "選挙 管理 委員会"), (("-s",), "選挙 管理 委員 会")):
        check(run("-d", both, "-w", *flags, text="選挙管理委員会"), 0, words + "\n")

    # Words of one's own, from more than one file.
    one, two, bad = at / "one.csv", at / "two.csv", at / "bad.csv"
    one.write_text("\ufeff# mine\n東京都,ミヤコ\n", encoding="utf-8")
    two.write_text(f'都,ミヤ,"{NOUN}",-9000\n', encoding="utf-8")
    bad.write_text("血のり,チノリ\n\n血のり\n", encoding="utf-8")
    check(run("-d", ipadic, "-u", one, text="東京都"), 0, f"東京都\t{PROPER},東京都,ミヤコ,ミヤコ\nEOS\n")
    check(run("-u", two, "-d", ipadic, "-u", one, "-y", text="京都都\n東京都"), 0, "キョウトミヤ\nミヤコ\n")
    check(run("-d", ipadic, "-u", one, "-u", bad, text="東京都"), 1, error=f"{bad}:3: expected a surface and a reading")
    check(run("-d", ipadic, "-u", at / "none.csv", text="東京都"), 1, error="none.csv")

    # Mistakes.
    for arguments in ((), ("-d",), ("-x", "-d", ipadic), ("-d", ipadic, "-u"), ("build", at)):
        check(run(*arguments), 2, error="usage: chinori")
    check(run("-d", at / "none.chinori"), 1, error="none.chinori")
    check(run("-d", one), 1, error="not a dictionary for this version")
    whole = ipadic.read_bytes()
    for damaged in (whole[:-1], whole[:5000] + bytes([whole[5000] ^ 1]) + whole[5001:]):
        (at / "damaged.chinori").write_bytes(damaged)
        check(run("-d", at / "damaged.chinori", text="東京"), 1, error="the dictionary is damaged")
    (at / "ipadic" / "nouns.csv").write_text("東京,0,0\n", encoding="utf-8")
    check(run("build", at / "ipadic", at / "new.chinori"), 1, error="nouns.csv:1: expected 13 fields, found 3")
    assert not (at / "new.chinori").exists()
print("ok")
