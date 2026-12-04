#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Вариант: игрок ходит ДВА раза подряд, затем агент. Кто выигрывает?

Модель: состояния h1 (первый ход игрока), h2 (второй), a (ход агента).
Игрок выбирает оба хода сам, агент — один. Кто забрал последнее, тот победил.
"""
from functools import lru_cache


def human_wins(nmax: int, low: int, high: int) -> dict:
    H1, H2, A = 0, 1, 2
    win = {}

    def moves(n):
        return [n] if n < low else list(range(low, min(high, n) + 1))

    for n in range(1, nmax + 1):
        win[(n, H1)] = any(s == n or win[(n - s, H2)] for s in moves(n))
        win[(n, H2)] = any(s == n or win[(n - s, A)] for s in moves(n))
        win[(n, A)] = all(s < n and win[(n - s, H1)] for s in moves(n))
    return win


def analyze(low: int, high: int, nmax: int = 600) -> None:
    win = human_wins(nmax, low, high)
    human = [n for n in range(1, nmax + 1) if win[(n, 0)]]
    agent = [n for n in range(1, nmax + 1) if not win[(n, 0)]]
    print(f"взятка {low}-{high}:")
    print(f"  человек (два хода) выигрывает при {len(human)} из {nmax} пулов")
    print(f"  агент выигрывает только при: {agent or 'ни при одном'}")
    for n in (124, 200, 300):
        print(f"  пул {n}: {'человек' if win[(n, 0)] else 'агент'}")


if __name__ == "__main__":
    for low, high in ((5, 10), (2, 7), (8, 13)):
        analyze(low, high)
        print()
