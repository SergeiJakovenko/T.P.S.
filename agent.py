#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Агент: играет идеально (см. strategy.py) и объявляет фразы.

Одиночная игра — двухplayer-оптимум; игра для двоих — трёхplayer-алгоритм
(гарантия победы, иначе максимум вероятности против случайных соперников).
"""
import json
import random
import time
import urllib.request

from constants import AGENT_PHRASES
from strategy import choose_move, choose_move_multi

BASE = "http://127.0.0.1:8080"


def get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=2) as r:
        return json.load(r)


def post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=3) as r:
        return json.load(r)


def main() -> None:
    cursor = 0
    print("agent started", flush=True)
    while True:
        try:
            state = get_json(f"{BASE}/state")
            if state["event_seq"] < cursor:
                cursor = 0
            for event in get_json(f"{BASE}/events?after={cursor}"):
                cursor = event["seq"]
                kind = event["type"]

                if kind == "duo_started":
                    post_json(f"{BASE}/announce",
                              {"phrase": "А я буду играть с вами."})
                    print("agent: joins the duo game", flush=True)
                    continue

                if kind != "human_took":
                    continue

                time.sleep(0.3)
                st = get_json(f"{BASE}/state")
                if st["phase"] != "game" or st["turn"] != "agent":
                    continue
                pool, low, high = st["pool"], st["take_low"], st["max_take"]
                if st["mode"] == "duo":
                    amount = choose_move_multi(
                        pool, low, high, len(st["order"]),
                        st["order"].index("agent"))
                else:
                    amount = choose_move(pool, low, high)
                if amount is None:
                    continue
                phrase = random.choice(AGENT_PHRASES)
                post_json(f"{BASE}/announce", {"phrase": phrase})
                time.sleep(random.uniform(1.3, 1.8))
                post_json(f"{BASE}/agent_take",
                          {"amount": amount, "phrase": phrase})
                print(f"agent: {phrase!r} -> takes {amount}", flush=True)
        except Exception:
            pass
        time.sleep(0.3)


if __name__ == "__main__":
    main()
