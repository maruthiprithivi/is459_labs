#!/usr/bin/env python3
"""Hadoop Streaming reducer: reads "key<TAB>value" lines SORTED BY KEY on stdin.

Because the input is sorted, all values for one key arrive together. When the
key changes, the previous key is finished: print its total and start again.
Output:  device <TAB> purchases <TAB> revenue
"""
import sys

current, count, total = None, 0, 0.0
for line in sys.stdin:
    key, value = line.rstrip("\n").split("\t")
    if key != current:
        if current is not None:
            print(f"{current}\t{count}\t{total:.2f}")
        current, count, total = key, 0, 0.0
    count += 1
    total += float(value)
if current is not None:
    print(f"{current}\t{count}\t{total:.2f}")
