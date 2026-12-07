#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЧАСТЬ: минимальная = min*3, максимальная = max*2.

Сток = ЧАСТЬ * k. При k=2 (предпоследняя часть) получаем 6 (min)
или 8 (max) для min=1, max=2.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from strategy import can_force_win, equilibrium_probs


def part_bounds(low: int, high: int) -> tuple:
    return low * 3, high * 2


def report(low: int = 1, high: int = 2, k: int = 2) -> None:
    pmin, pmax = part_bounds(low, high)
    print(f"min={low} max={high}: ЧАСТЬ от {pmin} до {pmax}, k={k}")
    for part in (pmin, pmax):
        n = part * k
        probs = equilibrium_probs(n, 0, low, high, 3)
        forced = can_force_win(n, 0, 0, low, high, 3)
        print(f"  ЧАСТЬ={part}, сток={n}: "
              f"Перв {probs[0]*100:.1f}%, Втор {probs[1]*100:.1f}%, "
              f"Трт {probs[2]*100:.1f}%; у Первого гарантия: {forced}")


if __name__ == "__main__":
    report()
