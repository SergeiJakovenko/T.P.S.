#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Лучшее взятие Первого при min=1, max=2.

Сравниваем шанс P1 после взятия 1 и 2. Обнаружен период 9:
  n % 9 in {2,7,8} -> брать 2
  n % 9 in {0,1,5} -> брать 1
  n % 9 in {3,4,6} -> без разницы
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from strategy import equilibrium_probs


def p1_after(n: int, take: int, low: int = 1, high: int = 2) -> float:
    return equilibrium_probs(n - take, 1, low, high, 3)[0]


def best_take(n: int, low: int = 1, high: int = 2):
    a = p1_after(n, 1, low, high)
    b = p1_after(n, 2, low, high)
    if b > a + 1e-12:
        return 2, a, b
    if a > b + 1e-12:
        return 1, a, b
    return 0, a, b


def residue_rule(n: int):
    r = n % 9
    if r in (2, 7, 8):
        return 2
    if r in (0, 1, 5):
        return 1
    return 0


if __name__ == "__main__":
    print("n | взять 1 | взять 2 | лучше | n%9")
    for n in range(5, 41):
        best, a, b = best_take(n)
        print(f"{n:2d} | {a*100:5.1f}% | {b*100:5.1f}% | "
              f"{best or '=':>5} | {n%9}")
    print("\nпроверка правила остатков:")
    for n in range(5, 41):
        best, _, _ = best_take(n)
        rule = residue_rule(n)
        if best != rule:
            print(f"  расхождение при n={n}: факт {best}, правило {rule}")
    print("готово")


def choose_move_fast(n: int, low: int = 1, high: int = 2):
    """Быстрый идеальный ход для модели min=1, max=2.

    Использует правило остатков; при равенстве берёт 1.
    """
    if low == 1 and high == 2:
        r = residue_rule(n)
        if r in (1, 2):
            return r
    best, _, _ = best_take(n, low, high)
    return best or 1
