#!/usr/bin/env python3
"""Compares chinori with MeCab on the same dictionary.

usage: compare.py <chinori> <dictionary> <MeCab dictionary> <dictionary source> [<text>...]

Besides the texts it makes up 20,000 lines, of words from the dictionary's source and odd characters.
Where two splits cost the same, which one MeCab takes depends on the order its dictionary was
compiled in. So a different split is fine if MeCab also finds it, at the same cost as its own.
"""
import glob
import random
import subprocess
import sys

chinori, dictionary, mecab_dictionary, source, *texts = sys.argv[1:]
POOLS = ["あいうえおかきくけこんっゃー", "アイウエオカキンッャー", "一二三四五百千万億兆〇々", "漢字東京都大学院国際空港鬱龍", " \t　",
         "abcXYZ019", "０１９ＡｚＺ", "！？、。「」…—～", "αβЖд", "ｱｲｳﾞﾟ", "😀𠮷한글ไทย", "é½²℃㈱㍿─★"]


def made_up(count):
    rng = random.Random(7)
    words = [line.split(",")[0] for f in sorted(glob.glob(f"{source}/*.csv")) for line in open(f, encoding="utf-8")]
    for _ in range(count):
        line = ""
        for _ in range(rng.randint(1, 14)):
            if rng.random() < 0.45:
                line += rng.choice(words)
            else:
                pool = rng.choice(POOLS)
                line += "".join(rng.choice(pool) for _ in range(rng.choice([1, 1, 2, 3, 5, 30])))
        yield line


lines = list(made_up(20000))
for t in texts:
    lines += open(t, encoding="utf-8").read().split("\n")
text = ("\n".join(lines) + "\n").encode()
MECAB = ["mecab", "-b", "1000000", "-r", "/dev/null", "-d", mecab_dictionary]


def run(command, data):
    return subprocess.run(command, input=data, capture_output=True, check=True).stdout.decode()


def ties(line):
    """MeCab's splits of `line` that cost as little as its first one."""
    found = run([*MECAB, "-N", "512", "-E", "EOS %pc\n"], (line + "\n").encode())
    splits, lowest, split = set(), None, ""
    for row in found.splitlines(keepends=True):
        if not row.startswith("EOS "):
            split += row
            continue
        cost, lowest = int(row[4:]), lowest if lowest is not None else int(row[4:])
        if cost == lowest:
            splits.add(split)
        split = ""
    return splits


ours = run([chinori, "-d", dictionary], text).split("EOS\n")
theirs = run(MECAB, text).split("EOS\n")
assert len(ours) == len(theirs), f"{len(ours)} lines and {len(theirs)}"
different = [(l, a, b) for l, a, b in zip(lines, ours, theirs) if a != b]
wrong = [(l, a, b) for l, a, b in different if a not in ties(l)]
print(f"{len(lines)} lines: {len(different) - len(wrong)} ties that went the other way, {len(wrong)} wrong")
for line, a, b in wrong[:3]:
    print(line)
    print("".join(f"  chinori {x}\n  mecab   {y}\n" for x, y in zip(a.split("\n"), b.split("\n")) if x != y))
sys.exit(len(wrong) > 0)
