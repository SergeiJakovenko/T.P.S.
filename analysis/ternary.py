#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Трёхзначная логика шансов для игры на троих.

Для каждого игрока: T (гарантированно побеждает), F (не может победить),
P (возможно — зависит от ходов). Считаем по дереву игры.

Модель optimal: если игрок может забрать всё и выиграть — он это делает.
Модель pass: разрешён отказ от победы (ход, не забирающий всё), поэтому
множество возможных победителей шире.
"""
from functools import lru_cache

T, F, P = "T", "F", "P"


def legal(n: int, low: int, high: int) -> list:
    if n <= 0:
        return []
    if n < low:
        return [n]
    return list(range(low, min(high, n) + 1))


def winners(n: int, turn: int, low: int, high: int, players: int = 3,
            allow_pass: bool = False) -> set:
    """Множество возможных победителей из состояния (n, turn)."""
    @lru_cache(maxsize=None)
    def rec(pool: int, who: int) -> frozenset:
        moves = legal(pool, low, high)
        if not moves:
            return frozenset()
        win_now = pool in moves
        if win_now and not allow_pass:
            return frozenset({who})
        result = set()
        for s in moves:
            if s == pool:
                result.add(who)
            else:
                result |= rec(pool - s, (who + 1) % players)
        return frozenset(result)
    return set(rec(n, turn))


def statuses(n: int, turn: int, low: int, high: int, players: int = 3,
             allow_pass: bool = False) -> list:
    """[T|F|P] для каждого игрока (индекс = номер игрока)."""
    w = winners(n, turn, low, high, players, allow_pass)
    if len(w) == 1:
        only = next(iter(w))
        return [T if p == only else F for p in range(players)]
    return [P if p in w else F for p in range(players)]


def mover_influence(n: int, turn: int, low: int, high: int, players: int = 3,
                    allow_pass: bool = False) -> list:
    """Влияние хода: может ли ходящий выбрать, кто победит."""
    moves = legal(n, low, high)
    outcomes = set()
    for s in moves:
        if s == n:
            outcomes.add(turn)
        else:
            outcomes |= winners(n - s, (turn + 1) % players, low, high,
                                players, allow_pass)
    inf = [0] * players
    if len(outcomes) > 1:
        inf[turn] = 100
    return inf


if __name__ == "__main__":
    print("=== пример: мин 1, макс 2, сток 4, ход Первого ===")
    print("optimal: статусы", statuses(4, 0, 1, 2))
    print("pass:    статусы", statuses(4, 0, 1, 2, allow_pass=True))
    print("влияние хода Первого:", mover_influence(4, 0, 1, 2))
    print("сток 2, ход Второго:", statuses(2, 1, 1, 2),
          "влияние", mover_influence(2, 1, 1, 2))
    print("сток 3, ход Второго:", statuses(3, 1, 1, 2))
    print()
    print("=== порог 2*max: кто в каком состоянии ===")
    for low, high in ((1, 2), (2, 3), (3, 4), (5, 10)):
        n = 2 * high
        print(f"low={low} high={high} n={n}: {statuses(n, 0, low, high)}")
