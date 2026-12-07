#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Дерево P=4 при min=1, max=2. Отказ возможен только при n=2."""


def tree(pool, turn, seq, out):
    if pool == 0:
        out.append((list(seq), seq[-1][0]))
        return
    moves = [1, 2] if pool >= 2 else [1]
    for s in moves:
        seq.append((turn, s, pool - s))
        tree(pool - s, (turn + 1) % 3, seq, out)
        seq.pop()


if __name__ == "__main__":
    out = []
    tree(4, 0, [], out)
    names = ["Перв", "Втор", "Трт"]
    for seq, winner in out:
        line = "; ".join(f"{names[t]} {s} → {left}" for t, s, left in seq)
        print(f"{line}  | победа: {names[winner]}")
