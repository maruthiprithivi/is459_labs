#!/usr/bin/env python3
"""Hadoop Streaming mapper: reads CSV click events on stdin, writes "key<TAB>value" lines.

For every purchase it emits:   device <TAB> revenue
The same file runs unchanged on a real Hadoop cluster (see the lab README).
"""
import sys

for line in sys.stdin:
    parts = line.rstrip("\n").split(",")
    if len(parts) != 8 or parts[0] == "event_id":      # skip the header and broken lines
        continue
    _, _, _, event_type, _, price, quantity, device = parts
    if event_type == "purchase":
        print(f"{device}\t{float(price) * int(quantity):.2f}")
