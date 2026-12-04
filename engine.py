# -*- coding: utf-8 -*-
"""Состояние и правила игры. Чистая логика без HTTP.

Поток для двоих: кот (пул) -> мышь+имя И1 -> мышь+имя И2 ->
качели (скрытый предел взятки) -> игра.
Для одного: кот -> качели -> игра.
"""
import random
import threading
import time

from constants import (
    AGENT_WIN_PHRASES,
    CAT_NAMES,
    CAT_WEIGHTS,
    MOUSE_MODELS,
    POOL_MAX,
    POOL_MIN,
    SWINGS,
    TAKE_MIN,
    TAKE_WINDOW,
    USER_WIN_PHRASES,
)
from strategy import equilibrium_probs, strengths_by_player

NAME_MAX = 20


class GameError(ValueError):
    """Некорректный ввод или действие не в свою фазу."""


def cat_ranges() -> list:
    """Три кота: делим 124..543 на три неравные части (1 : 1.05 : 1.1)."""
    diff = POOL_MAX - POOL_MIN
    total = sum(CAT_WEIGHTS)
    parts = [int(round(diff * w / total)) for w in CAT_WEIGHTS]
    parts[-1] = diff - sum(parts[:-1])
    result = []
    low = POOL_MIN
    for i, (part, name) in enumerate(zip(parts, CAT_NAMES)):
        high = low + part
        result.append({"index": i, "name": name, "low": low,
                       "high": high, "pool": high})
        low = high
    return result


class Engine:
    def __init__(self):
        self._lock = threading.Lock()
        self._events = []
        self._seq = 0
        self._ann_seq = 0
        self._reset()

    def _reset(self) -> None:
        self.phase = "idle"   # idle|mode|cat|mouse1|mouse2|swing|game|over
        self.mode = None
        self.order = []
        self.turn_idx = 0
        self.turn = None
        self.names = {"p1": "", "p2": ""}
        self.mice = {"p1": None, "p2": None}
        self.cat = None
        self.swing = None
        self.pool = 0
        self.max_take = 0
        self.take_low = 0
        self.winner = None
        self.message = ""
        self.announcement = None
        self.log = []
        self.history = []

    # ---------- события ----------
    def _emit(self, kind: str, **fields) -> None:
        self._seq += 1
        self._events.append({"seq": self._seq, "type": kind, **fields})
        if len(self._events) > 800:
            self._events = self._events[-800:]

    def events_after(self, seq: int) -> list:
        with self._lock:
            return [e for e in self._events if e["seq"] > seq]

    # ---------- снимок ----------
    def snapshot(self) -> dict:
        with self._lock:
            return self._snap()

    def _snap(self) -> dict:
        odds = None
        strength = None
        if self.mode == "duo" and self.phase in ("game", "over") and self.order:
            if self.phase == "over" and self.winner:
                odds = {w: (1.0 if w == self.winner else 0.0) for w in self.order}
            elif self.turn in self.order and self.pool > 0:
                idx = self.order.index(self.turn)
                probs = equilibrium_probs(self.pool, idx, self.take_low,
                                          self.max_take, 3)
                odds = {w: probs[i] for i, w in enumerate(self.order)}
                vals = strengths_by_player(self.pool, idx, self.take_low,
                                           self.max_take, 3)
                strength = {w: vals[i] for i, w in enumerate(self.order)}
        return {
            "phase": self.phase,
            "mode": self.mode,
            "order": list(self.order),
            "turn": self.turn,
            "names": dict(self.names),
            "mice": dict(self.mice),
            "mouse_models": list(MOUSE_MODELS),
            "cat": dict(self.cat) if self.cat else None,
            "cats": cat_ranges(),
            "swing": self.swing["name"] if self.swing else None,
            "swings": [{"id": s["id"], "name": s["name"]} for s in SWINGS],
            "pool": self.pool,
            "max_take": self.max_take,
            "take_low": self.take_low,
            "winner": self.winner,
            "message": self.message,
            "announcement": dict(self.announcement) if self.announcement else None,
            "log": list(self.log[-12:]),
            "history": list(self.history[-5:]),
            "odds": odds,
            "strength": strength,
            "event_seq": self._seq,
            "limits": {
                "pool_min": POOL_MIN,
                "pool_max": POOL_MAX,
                "take_min": TAKE_MIN,
                "take_window": TAKE_WINDOW,
            },
        }

    # ---------- реплика агента ----------
    def announce(self, phrase: str) -> None:
        with self._lock:
            self._ann_seq += 1
            self.announcement = {
                "seq": self._ann_seq,
                "phrase": phrase,
                "time": time.strftime("%H:%M:%S"),
            }
            self._emit("agent_announced", phrase=phrase)

    # ---------- запуск ----------
    def start(self) -> dict:
        with self._lock:
            self._reset()
            self.phase = "mode"
            self._emit("started")
            return self._snap()

    def choose_mode(self, mode: str) -> dict:
        with self._lock:
            if self.phase != "mode":
                raise GameError("Сначала нажмите «Старт»")
            if mode == "single":
                self.mode = "single"
                self.order = ["player", "agent"]
            elif mode == "duo":
                self.mode = "duo"
                self.order = ["p1", "p2", "agent"]
            else:
                raise GameError("Неизвестный режим")
            self.phase = "cat"
            self._emit("mode_chosen", mode=mode)
            return self._snap()

    # ---------- кот (пул) ----------
    def choose_cat(self, index) -> dict:
        with self._lock:
            if self.phase != "cat":
                raise GameError("Сейчас не выбор кота")
            try:
                i = int(index)
            except (TypeError, ValueError):
                raise GameError("Неизвестный кот")
            cats = cat_ranges()
            if not (0 <= i < len(cats)):
                raise GameError("Неизвестный кот")
            self.cat = cats[i]
            self.pool = cats[i]["pool"]
            self.phase = "swing" if self.mode == "single" else "mouse1"
            self._emit("cat_chosen", index=i, pool=self.pool)
            return self._snap()

    # ---------- мыши (игроки) ----------
    def choose_mouse(self, player: str, model, name) -> dict:
        with self._lock:
            if player not in ("p1", "p2"):
                raise GameError("Неизвестный игрок")
            need = "mouse1" if player == "p1" else "mouse2"
            if self.phase != need:
                raise GameError("Сейчас не выбор этой мыши")
            try:
                mid = int(model)
            except (TypeError, ValueError):
                raise GameError("Неизвестная мышь")
            if mid not in [m["id"] for m in MOUSE_MODELS]:
                raise GameError("Неизвестная мышь")
            other = "p2" if player == "p1" else "p1"
            if self.mice.get(other) == mid:
                raise GameError("Эта мышь уже занята")
            self.mice[player] = mid
            self.names[player] = self._name(name)
            self.phase = "mouse2" if player == "p1" else "swing"
            self._emit("mouse_chosen", player=player, model=mid)
            return self._snap()

    # ---------- качели (предел взятки) ----------
    def choose_swing(self, index) -> dict:
        with self._lock:
            if self.phase != "swing":
                raise GameError("Сейчас не выбор качелей")
            try:
                i = int(index)
            except (TypeError, ValueError):
                raise GameError("Неизвестные качели")
            if not (0 <= i < len(SWINGS)):
                raise GameError("Неизвестные качели")
            swing = SWINGS[i]
            self.swing = {"id": swing["id"], "name": swing["name"]}
            self.max_take = random.randint(swing["min"], swing["max"])
            self.take_low = max(TAKE_MIN, self.max_take - TAKE_WINDOW)
            self._start_game()
            self._emit("swing_chosen", index=i)
            return self._snap()

    def _name(self, value) -> str:
        name = str(value or "").strip()
        if not name:
            raise GameError("Введите имя")
        if len(name) > NAME_MAX:
            raise GameError(f"Имя не длиннее {NAME_MAX} символов")
        return name

    def _start_game(self) -> None:
        self.phase = "game"
        self.turn_idx = 0
        self.turn = self.order[0]
        self.winner = None
        self.message = ""
        swing = self.swing["name"] if self.swing else ""
        self.log = [f"Игра началась: в пуле {self.pool}, качели «{swing}»."]
        if self.mode == "duo":
            p1 = self._mouse_name("p1")
            p2 = self._mouse_name("p2")
            self.log.append(f"Играют: {self.names['p1']} ({p1}) и "
                            f"{self.names['p2']} ({p2}).")
        self._emit("game_started", mode=self.mode, pool=self.pool)
        if self.mode == "duo":
            self._emit("duo_started")

    def _mouse_name(self, player: str) -> str:
        mid = self.mice.get(player)
        for m in MOUSE_MODELS:
            if m["id"] == mid:
                return m["name"]
        return ""

    # ---------- ходы ----------
    def human_take(self, amount) -> dict:
        with self._lock:
            if self.phase != "game" or self.turn is None or self.turn == "agent":
                raise GameError("Сейчас не ваш ход")
            who = self.turn
            a = self._validate_take(amount)
            self.pool -= a
            name = self._display(who)
            verb = "берёте" if who == "player" else "берёт"
            self.log.append(f"{name} {verb} {a}. Осталось {self.pool}.")
            self.history.append({"who": who, "name": name, "amount": a,
                                 "left": self.pool})
            self._emit("human_took", who=who, amount=a, pool=self.pool)
            if self.pool == 0:
                self._finish(who)
            else:
                self._advance()
            return self._snap()

    def agent_take(self, amount, phrase: str = "") -> dict:
        with self._lock:
            if self.phase != "game" or self.turn != "agent":
                raise GameError("Сейчас не ход агента")
            a = self._validate_take(amount)
            self.pool -= a
            prefix = f"Агент: «{phrase}» " if phrase else "Агент "
            self.log.append(f"{prefix}берёт {a}. Осталось {self.pool}.")
            self.history.append({"who": "agent", "name": "Агент",
                                 "amount": a, "left": self.pool})
            self._emit("agent_took", amount=a, pool=self.pool, phrase=phrase)
            if self.pool == 0:
                self._finish("agent")
            else:
                self._advance()
            return self._snap()

    def _validate_take(self, amount) -> int:
        try:
            a = int(amount)
        except (TypeError, ValueError):
            raise GameError("Нужно целое число")
        if a <= 0:
            raise GameError("Нужно положительное число")
        if self.pool < self.take_low:
            if a != self.pool:
                raise GameError("Заберите весь остаток")
        else:
            limit = min(self.max_take, self.pool)
            if not (self.take_low <= a <= limit):
                raise GameError(f"Можно взять от {self.take_low} до {limit}")
        return a

    def _advance(self) -> None:
        self.turn_idx = (self.turn_idx + 1) % len(self.order)
        self.turn = self.order[self.turn_idx]

    def _display(self, who: str) -> str:
        if who == "player":
            return "Вы"
        if who == "agent":
            return "Агент"
        return self.names.get(who) or who

    def _finish(self, who: str) -> None:
        self.phase = "over"
        self.winner = who
        self.turn = None
        if who == "agent":
            self.message = random.choice(AGENT_WIN_PHRASES)
        elif who == "player":
            self.message = random.choice(USER_WIN_PHRASES)
        else:
            self.message = f"{self.names[who]}, ты победил!"
        self.log.append(self.message)
        self._emit("game_over", winner=who, message=self.message)

    def stop(self) -> dict:
        with self._lock:
            if self.phase == "idle":
                raise GameError("Игра уже не идёт")
            self._reset()
            self._emit("stopped")
            return self._snap()
