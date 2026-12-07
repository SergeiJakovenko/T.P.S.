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


def p1_probability(pool: int, low: int, high: int) -> float:
    return equilibrium_probs(pool, 0, low, high, 3)[0]


def shift_takes(base_low: int = 1, base_high: int = 2,
                deltas=(0, 1, 2, 3, 4)) -> None:
    """Сдвигаем min и max на delta и смотрим P1 при k=2."""
    print("Сдвиг min/max на delta:")
    for d in deltas:
        lo, hi = base_low + d, base_high + d
        pmin, pmax = part_bounds(lo, hi)
        a = p1_probability(2 * pmin, lo, hi) * 100
        b = p1_probability(2 * pmax, lo, hi) * 100
        print(f"  d={d} {lo}-{hi}: P1 при ЧАСТИ {pmin} = {a:.1f}%, "
              f"при ЧАСТИ {pmax} = {b:.1f}%")


def shift_parts(base_low: int = 1, base_high: int = 2,
                deltas=(0, 1, 2, 3, 4)) -> None:
    """Сдвигаем саму ЧАСТЬ на delta (min/max не меняются)."""
    print("Сдвиг ЧАСТИ на delta (min=1, max=2):")
    pmin, pmax = part_bounds(base_low, base_high)
    for d in deltas:
        a = p1_probability(2 * (pmin + d), base_low, base_high) * 100
        b = p1_probability(2 * (pmax + d), base_low, base_high) * 100
        print(f"  d={d}: ЧАСТЬ {pmin+d} -> {a:.1f}%, "
              f"ЧАСТЬ {pmax+d} -> {b:.1f}%")


if __name__ == "__main__":
    report()
    print()
    shift_takes()
    print()
    shift_parts()


def p1_sequence(step: int, count: int = 16, low: int = 1,
                high: int = 2) -> list:
    """P1 для стоков step, 2*step, ..."""
    return [(step * k, p1_probability(step * k, low, high))
            for k in range(1, count + 1)]


def find_period(values: list, max_period: int = 12):
    """Ищет точный период в последовательности вероятностей."""
    for period in range(1, max_period + 1):
        if all(abs(values[i] - values[i + period]) < 1e-12
               for i in range(len(values) - period)):
            return period
    return None


def p1_all(max_n: int = 60, low: int = 1, high: int = 2) -> list:
    """Вероятности Первого для всех стоков 1..max_n."""
    return [(n, equilibrium_probs(n, 0, low, high, 3))
            for n in range(1, max_n + 1)]


def equal_from(max_n: int = 100, low: int = 1, high: int = 2):
    """Первый сток, начиная с которого все шансы равны 1/3."""
    for n, probs in p1_all(max_n, low, high):
        if all(abs(p - 1/3) < 1e-12 for p in probs):
            return n
    return None


def near_equal_from(eps: float = 1e-3, max_n: int = 300,
                    low: int = 1, high: int = 2):
    """Первый сток, начиная с которого все шансы в пределах eps от 1/3."""
    for n, probs in p1_all(max_n, low, high):
        if all(abs(p - 1/3) < eps for p in probs):
            return n
    return None
