#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Лучшее взятие Первого: min=1, max=2 и max=3.

Сравниваем шанс P1 после каждого законного взятия. Для max=2 найден
период 9, для max=3 — период 5 (см. residue_rule).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from strategy import equilibrium_probs


def legal(n: int, low: int, high: int) -> list:
    if n <= 0:
        return []
    if n < low:
        return [n]
    return list(range(low, min(high, n) + 1))


def p1_after(n: int, take: int, low: int = 1, high: int = 2) -> float:
    return equilibrium_probs(n - take, 1, low, high, 3)[0]


def best_takes(n: int, low: int = 1, high: int = 2) -> tuple:
    """(список лучших взятий, {взятие: шанс P1})."""
    vals = {t: p1_after(n, t, low, high) for t in legal(n, low, high)}
    if not vals:
        return [], {}
    best = max(vals.values())
    return [t for t, v in vals.items() if abs(v - best) < 1e-12], vals


def residue_rule(n: int, high: int = 2):
    """Быстрое правило по остатку; 0 = без разницы, None = нет правила."""
    if high == 2:
        r = n % 9
        if r in (2, 7, 8):
            return 2
        if r in (0, 1, 5):
            return 1
        return 0
    if high >= 3:
        p = high + 2          # период
        r = n % p
        if r == 0:
            return 0          # ловушка
        if r in (1, 2):
            return 1
        return r - 1          # 3->2, 4->3, ..., p-1->high
    return None


def choose_move_fast(n: int, low: int = 1, high: int = 2):
    if low == 1:
        rule = residue_rule(n, high)
        if rule is not None:
            return rule or 1
    best, _ = best_takes(n, low, high)
    return best[0] if best else 1


if __name__ == "__main__":
    for high in (2, 3):
        print(f"=== min=1, max={high} ===")
        print("n | шансы по взятиям | лучшие | n%{0}".format(9 if high == 2 else 5))
        for n in range(2, 31):
            best, vals = best_takes(n, 1, high)
            cell = " ".join(f"{t}:{v*100:5.1f}%" for t, v in vals.items())
            print(f"{n:2d} | {cell} | {','.join(map(str,best)) or '='}")
        print()


def zero_mod5_trap(n: int, low: int = 1, high: int = 3):
    """Если n % 5 == 0: как P2/P3 удерживают P1 в этом состоянии.

    Возвращает {взятие P1: (взятие P2, взятие P3, следующий n)}.
    """
    if n % 5 != 0:
        return {}
    result = {}
    for s1 in legal(n, low, high):
        need = 5 - s1          # сумма P2+P3, чтобы всего было 5
        for s2 in legal(n - s1, low, high):
            s3 = need - s2
            if s3 in legal(n - s1 - s2, low, high):
                result[s1] = (s2, s3, n - 5)
                break
    return result


if __name__ == "__main__":
    for n in (10, 15, 20):
        print(f"n={n} (mod5=0): ответы {zero_mod5_trap(n)}")


def zero_mod6_trap(n: int, low: int = 1, high: int = 4):
    """Ловушка max=4: n % 6 == 0, сумма Round = 6."""
    if n % 6 != 0:
        return {}
    result = {}
    for s1 in legal(n, low, high):
        need = 6 - s1
        for s2 in legal(n - s1, low, high):
            s3 = need - s2
            if s3 in legal(n - s1 - s2, low, high):
                result[s1] = (s2, s3, n - 6)
                break
    return result


def zero_mod7_trap(n: int, low: int = 1, high: int = 5):
    """Ловушка max=5: n % 7 == 0, сумма Round = 7."""
    if n % 7 != 0:
        return {}
    result = {}
    for s1 in legal(n, low, high):
        need = 7 - s1
        for s2 in legal(n - s1, low, high):
            s3 = need - s2
            if s3 in legal(n - s1 - s2, low, high):
                result[s1] = (s2, s3, n - 7)
                break
    return result


def zero_trap(n: int, high: int = 5, low: int = 1):
    """Общая ловушка для max>=3: период high+2, сумма Round = high+2."""
    if high < 3 or n % (high + 2) != 0:
        return {}
    p = high + 2
    result = {}
    for s1 in legal(n, low, high):
        s2 = high + 1 - s1     # от high до 1
        s3 = 1
        if s3 in legal(n - s1 - s2, low, high):
            result[s1] = (s2, s3, n - p)
    return result


def trap_p2(n: int, high: int = 3):
    """Прямая ловушка для Второго: Первый делает ход, Второй ходит при n%p=0.

    Возвращает взятие Первого или None.
    """
    p = high + 2
    r = n % p
    if 1 <= r <= high and n - r > 0:   # у Второго должен быть ход
        return r
    return None


def trap_p3(n: int, high: int = 3):
    """Ловушка для Третьего: (взятие П1, взятие П2), после которых П3
    ходит при n%p=0. Первый не управляет ходом Второго, поэтому это
    не гарантия, а вариант сотрудничества/ошибки Второго.
    """
    p = high + 2
    out = []
    for s1 in legal(n, 1, high):
        for s2 in legal(n - s1, 1, high):
            left = n - s1 - s2
            if left > 0 and left % p == 0:   # у Третьего должен быть ход
                out.append((s1, s2))
    return out
