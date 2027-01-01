#!/usr/bin/env python3
"""Compares chinori with SudachiPy on the same SudachiDict, in all three modes.

usage: sudachi.py <chinori> <dictionary> <text>

It needs sudachipy, and sudachidict_core of the same version as the dictionary's sources. It prints
each stretch that's split differently, SudachiPy's words first.
"""
import collections
import subprocess
import sys

import sudachipy

chinori, dictionary, text = sys.argv[1:]
lines = open(text, encoding="utf-8").read().split("\n")
sudachi = sudachipy.Dictionary(dict="core")


def places(line, words):
    """Where the words are. Both leave out white space, or have it as a word of its own."""
    at, found = 0, []
    for word in words:
        if word.strip():
            start = line.index(word, at)
            assert not line[at:start].strip(), (line, word)
            at = start + len(word)
            found.append((start, at))
    return found


for mode, flags in (("C", []), ("B", ["-m"]), ("A", ["-s"])):
    tokenizer = sudachi.tokenizer(mode=getattr(sudachipy.SplitMode, mode))
    out = subprocess.run([chinori, "-d", dictionary, *flags], input="\n".join(lines).encode() + b"\n", capture_output=True, check=True).stdout.decode()
    ours = out.split("EOS\n")[:-1]
    assert len(ours) == len(lines)
    count, differences = 0, collections.Counter()
    for line, found in zip(lines, ours):
        a = places(line, [m.surface() for m in tokenizer.tokenize(line)])
        b = places(line, [row.split("\t")[0] for row in found.splitlines()])
        count += len(a)
        ends = sorted({0} | {e for _, e in a} & {e for _, e in b})
        for start, end in zip(ends, ends[1:]):
            x, y = (["".join(line[s:e]) for s, e in words if start <= s < end] for words in (a, b))
            if x != y:
                differences["/".join(x) + " | " + "/".join(y)] += 1
    print(f"{mode}: {count} words, {differences.total()} places split differently")
    for difference, n in differences.most_common(20):
        print(f"  {n} {difference}")
