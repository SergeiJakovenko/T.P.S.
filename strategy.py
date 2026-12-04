#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Оптимальная стратегия игры «кто берёт последнее». Сохранено для будущего.

Правила
-------
В куче `pool` предметов. За ход можно взять от `low` до `high` предметов.
Если в куче меньше `low`, разрешено забрать весь остаток (и выиграть).
Кто забирает последний предмет, тот выигрывает.

Теория (с учётом правила «забрать остаток»)
-------------------------------------------
Пусть M = low + high и r = pool mod M. Позиция проигрышна для игрока,
чей ход, тогда и только тогда, когда

    pool == 0   или   (pool >= low  и  (r == 0  или  r > high))

Иначе позиция выигрышна, и выигрышный ход — любой допустимый ход,
после которого остаётся проигрышная позиция (их не больше `high-low+1`,
поэтому перебор дешёвый).

Важно: без правила «забрать остаток» теория была бы другой
(проигрышны r < low). Здесь это правило есть, поэтому полоса
проигрышных остатков — в конце периода: r = 0 или r > high.

Проверка: `python3 strategy.py` — перебором сверяет теорию и каждый
предложенный ход на диапазонах low/high, которые использует игра.
"""
import random
from functools import lru_cache
from typing import List, Optional

Move = int


def legal_moves(pool: int, low: int, high: int) -> List[Move]:
    """Все допустимые взятки из текущей кучи."""
    if pool <= 0:
        return []
    if pool < low:
        return [pool]
    return list(range(low, min(high, pool) + 1))


def is_losing(pool: int, low: int, high: int) -> bool:
    """True, если позиция проигрышна для игрока, чей ход."""
    if pool <= 0:
        return True
    if pool < low:
        return False
    r = pool % (low + high)
    return r == 0 or r > high


def winning_move(pool: int, low: int, high: int) -> Optional[Move]:
    """Ход, оставляющий сопернику проигрышную позицию, или None."""
    for move in legal_moves(pool, low, high):
        if is_losing(pool - move, low, high):
            return move
    return None


def choose_move(pool: int, low: int, high: int,
                rng: Optional[random.Random] = None) -> Optional[Move]:
    """Идеальный ход; в проигрышной позиции — случайный допустимый."""
    move = winning_move(pool, low, high)
    if move is not None:
        return move
    moves = legal_moves(pool, low, high)
    if not moves:
        return None
    return (rng or random).choice(moves)


# =====================================================================
# Три игрока: игрок 1 -> игрок 2 -> агент. Побеждает забравший последнее.
# =====================================================================
def can_force_win(pool: int, turn: int, agent_idx: int, low: int, high: int,
                  n_players: int, memo: Optional[dict] = None) -> bool:
    """Может ли агент гарантировать победу при любых ходах соперников.

    AND-OR: на своём ходу агент выбирает ход (exists), на ходу соперника
    учитываются все его ходы (for all). Это сильнее «оптимальной игры»:
    гарантия не зависит от того, как именно ошибаются соперники.
    """
    if memo is None:
        memo = {}

    def rec(n: int, t: int) -> bool:
        if n <= 0:
            return False
        key = (n, t)
        if key in memo:
            return memo[key]
        moves = [n] if n < low else list(range(low, min(high, n) + 1))
        if t == agent_idx:
            res = any(s == n or rec(n - s, (t + 1) % n_players) for s in moves)
        else:
            res = all(s < n and rec(n - s, (t + 1) % n_players) for s in moves)
        memo[key] = res
        return res

    return rec(pool, turn)


def win_probability(pool: int, turn: int, agent_idx: int, low: int, high: int,
                    n_players: int, memo: Optional[dict] = None) -> float:
    """Вероятность победы агента, если соперники ходят равновероятно,
    а агент — оптимально. Служит эвристикой, когда гарантии нет."""
    if memo is None:
        memo = {}

    def rec(n: int, t: int) -> float:
        if n <= 0:
            return 0.0
        key = (n, t)
        if key in memo:
            return memo[key]
        moves = [n] if n < low else list(range(low, min(high, n) + 1))
        if t == agent_idx:
            res = max(1.0 if s == n else rec(n - s, (t + 1) % n_players)
                      for s in moves)
        else:
            res = sum(0.0 if s == n else rec(n - s, (t + 1) % n_players)
                      for s in moves) / len(moves)
        memo[key] = res
        return res

    return rec(pool, turn)


def choose_move_multi(pool: int, low: int, high: int, n_players: int,
                      agent_idx: int) -> Optional[Move]:
    """Ход агента в игре на 2–3 игроков.

    1. Забрать всё, если это возможно (немедленная победа).
    2. Ход, гарантирующий победу (can_force_win).
    3. Иначе — ход с максимальной вероятностью победы против случайных
       соперников (win_probability).
    """
    if pool <= 0:
        return None
    moves = legal_moves(pool, low, high)
    if not moves:
        return None
    if pool <= high:
        return pool
    for move in moves:
        if can_force_win(pool - move, (agent_idx + 1) % n_players,
                         agent_idx, low, high, n_players):
            return move
    best, best_p = moves[0], -1.0
    for move in moves:
        p = win_probability(pool - move, (agent_idx + 1) % n_players,
                            agent_idx, low, high, n_players)
        if p > best_p:
            best, best_p = move, p
    return best


# =====================================================================
# Оценка шансов при равной силе (каждый максимизирует свой выигрыш,
# равнозначные ходы выбираются равновероятно). Это модель, а не истина:
# в игре троих «оптимально» не определено однозначно.
# =====================================================================
@lru_cache(maxsize=None)
def _equilibrium(n: int, turn: int, low: int, high: int,
                 players: int) -> tuple:
    if n <= 0:
        return (0.0,) * players
    moves = [n] if n < low else list(range(low, min(high, n) + 1))
    options = []
    for s in moves:
        if s == n:
            v = [0.0] * players
            v[turn] = 1.0
        else:
            v = list(_equilibrium(n - s, (turn + 1) % players, low, high, players))
        options.append(v)
    best = max(v[turn] for v in options)
    chosen = [v for v in options if abs(v[turn] - best) < 1e-12]
    return tuple(sum(v[p] for v in chosen) / len(chosen) for p in range(players))


def equilibrium_probs(pool: int, turn: int, low: int, high: int,
                      players: int = 3) -> tuple:
    """Вектор вероятностей победы каждого игрока при равной силе."""
    return _equilibrium(pool, turn, low, high, players)


# =====================================================================
# Сила хода по оптимальной линии.
# Для каждого хода: насколько он отнимает шансы у СЛЕДУЮЩЕГО игрока.
# =====================================================================
def optimal_line(pool: int, turn: int, low: int, high: int,
                 players: int = 3, max_steps: int = 400) -> list:
    """Оптимальная линия (каждый максимизирует свой шанс; при равенстве —
    ход, сильнее всего бьющий по следующему). Возвращает список ходов."""
    line = []
    n, t = pool, turn
    for _ in range(max_steps):
        if n <= 0:
            break
        moves = legal_moves(n, low, high)
        if not moves:
            break
        before = _equilibrium(n, t, low, high, players)
        scored = []
        for s in moves:
            if s == n:
                after = tuple(1.0 if i == t else 0.0 for i in range(players))
            else:
                after = _equilibrium(n - s, (t + 1) % players, low, high, players)
            scored.append((s, after))
        best = max(a[1][t] for a in scored)
        candidates = [a for a in scored if abs(a[1][t] - best) < 1e-12]
        nxt = (t + 1) % players
        s, after = min(candidates, key=lambda a: a[1][nxt])
        best_q = max(a[1][nxt] for a in scored)
        q_after = after[nxt]
        strength = 0.0 if best_q <= 0 else max(0.0, (best_q - q_after) / best_q)
        line.append({"mover": t, "move": s, "strength": strength})
        n -= s
        t = nxt
    return line


def strengths_by_player(pool: int, turn: int, low: int, high: int,
                        players: int = 3) -> list:
    """Сила каждого игрока по его первому ходу в оптимальной линии."""
    values = [None] * players
    for entry in optimal_line(pool, turn, low, high, players):
        if values[entry["mover"]] is None:
            values[entry["mover"]] = entry["strength"]
    return values


# ---------------------------------------------------------------- самопроверка
def _bruteforce(low: int, high: int, limit: int) -> List[bool]:
    """win[n] = True, если игрок, чей ход при куче n, выигрывает."""
    win = [False] * (limit + 1)
    for n in range(1, limit + 1):
        moves = [n] if n < low else list(range(low, min(high, n) + 1))
        win[n] = any(not win[n - s] for s in moves)
    return win


def _self_test() -> None:
    for low, high in ((2, 7), (5, 10), (8, 13)):
        limit = 500
        win = _bruteforce(low, high, limit)
        for n in range(limit + 1):
            assert win[n] != is_losing(n, low, high), (
                f"{low}-{high}: неверная оценка позиции n={n}"
            )
            if win[n]:
                move = winning_move(n, low, high)
                assert move is not None, f"{low}-{high}: нет хода из n={n}"
                assert move in legal_moves(n, low, high)
                assert is_losing(n - move, low, high), (
                    f"{low}-{high}: ход {move} из n={n} не ведёт в проигрышную"
                )
            else:
                assert winning_move(n, low, high) is None
        print(f"low={low} high={high}: теория и ходы подтверждены до {limit}")


def _self_test_multi() -> None:
    for low, high in ((5, 10), (2, 7), (8, 13)):
        n_players, agent_idx = 3, 2
        for n in (1, 5, 20, 50, 124, 200):
            for t in range(n_players):
                if can_force_win(n, t, agent_idx, low, high, n_players):
                    continue
            move = choose_move_multi(n, low, high, n_players, agent_idx)
            if move is not None:
                legal = legal_moves(n, low, high)
                assert move in legal, f"{low}-{high}: n={n} недопустимый ход {move}"
        print(f"low={low} high={high}: ходы для трёх игроков допустимы")


if __name__ == "__main__":
    _self_test()
    _self_test_multi()
    print("OK")
