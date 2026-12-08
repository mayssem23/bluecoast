#!/usr/bin/env python3
# Lab 6 wordcount mapper (local fallback: cat | mapper | sort | reducer)
import sys
for line in sys.stdin:
    for word in line.split():
        print(f"{word}\t1")
