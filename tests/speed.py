#!/usr/bin/env python3
"""How long chinori takes to load a dictionary and to split text, and MeCab if it's given one too.

usage: speed.py <chinori> <dictionary> <text> [<MeCab dictionary>]

The text is repeated up to 10 MB. Each time is the least of several runs of the whole program, and that
of an empty text is taken for loading. What the programs print goes nowhere.
"""
import pathlib
import subprocess
import sys
import time

chinori, dictionary, text, *mecab_dictionary = sys.argv[1:]
once = pathlib.Path(text).read_bytes().rstrip(b"\n") + b"\n"
data = once * max(1, 10_000_000 // len(once))


def least(command, data):
    times = []
    while len(times) < 3 or len(times) < 10 and sum(times) < 3:
        start = time.perf_counter()
        subprocess.run(command, input=data, stdout=subprocess.DEVNULL, check=True)
        times.append(time.perf_counter() - start)
    return min(times)


commands = {"chinori": [chinori, "-d", dictionary], "chinori -w": [chinori, "-w", "-d", dictionary], "chinori -s": [chinori, "-s", "-d", dictionary]}
if mecab_dictionary:
    commands["mecab"] = ["mecab", "-b", "1000000", "-r", "/dev/null", "-d", *mecab_dictionary]
print(f"{len(data) / 1e6:.1f} MB, {len(data.decode()):,} characters")
for name, command in commands.items():
    load = least(command, b"")
    split = least(command, data) - load
    print(f"{name:10}  load {load * 1000:4.0f} ms   split {split * 1000:5.0f} ms   {len(data) / 1e6 / split:5.1f} MB/s")
