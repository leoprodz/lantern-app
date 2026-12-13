"""Local ideas first. Snap only ranks a fixed list on request."""

import json
import threading
import time
from collections import deque, OrderedDict
from functools import lru_cache
from fastapi import HTTPException
from . import llm

FEATURES = {
    (("darwin", "The Descent of Man"), ("holmes", "The Memoirs")): [
        "A blind bird is well fed. What would Holmes check first?",
        "A dog stays quiet. A bird looks full. What can we prove?",
        "When does a good guess start to feel like a fact?",
    ],
    (("plato", "The Republic"), ("zhuangzi", "Chuang Tzu")): [
        "You get out of a dark cave. How do you know you woke up?",
        "You dream you are a butterfly. Could it be dreaming of you?",
        "Your friends think the shadows are real. How could you show them they are wrong?",
    ],
    (("bible", "GEN"), ("holmes", "The Memoirs")): [
        "A dad sees blood on his son's coat. What would Holmes check first?",
        "Would you trust a quiet dog more than a coat with blood on it?",
        "You hear one son's voice but feel the hands of the other. Which do you trust?",
    ],
    (("darwin", "The Descent of Man"), ("shelley", "Frankenstein")): [
        "Birds feed a blind bird. Why does a man run from the life he made?",
        "If birds can care for a weak friend, why is it so hard for Victor?",
        "You make a new life. Do you owe it a home, even if it scares you?",
    ],
    (("aesop", "Three Hundred Fables"), ("laozi", "Tao Te Ching")): [
        "The wind blows harder. Why does the man hold his coat more tightly?",
        "Grass bends in a storm. Why might a strong tree break first?",
        "You want a friend to change their mind. When should you stop pushing?",
    ],
    (("federalist", "body"), ("holmes", "The Memoirs")): [
        "A dog stays quiet. A law leaves out a right. When is silence a clue?",
        "If a rule says nothing about a game, can you play it?",
        "When would you trust what you did not hear?",
    ],
}


@lru_cache
def bank(root):
    return json.loads((root / "data/scenes.json").read_text())


def scope(key, raw, books):
    if key not in books:
        raise HTTPException(404, "Book not found.")
    sections = books[key]["sections"]
    if not raw:
        return key, tuple(sections)
    if len(raw) > 256 or any(
        not x.isascii() or not x.isdecimal() for x in raw.split(",")
    ):
        raise HTTPException(400, "Pick parts of the book.")
    indexes = sorted(set(map(int, raw.split(","))))
    if indexes[-1] >= len(sections):
        raise HTTPException(400, "Part not found.")
    return key, tuple(sections[i] for i in indexes)


def build(root, books, left, right, a, b):
    if left == right:
        raise HTTPException(400, "Pick two books.")
    sides = sorted((scope(left, a, books), scope(right, b, books)))
    data = bank(root)
    pools = []
    for key, names in sides:
        world = data["books"][key]
        if world["digest"] != books[key]["digest"]:
            raise HTTPException(503, "This book has changed.")
        pools.append([world["cards"][n] for n in names])
    for pair, questions in FEATURES.items():
        if all(
            k == key and part in names for (k, part), (key, names) in zip(pair, sides)
        ):
            break
    else:
        x, y = max(
            ((x, y) for x in pools[0] for y in pools[1]),
            key=lambda p: p[0]["theme"] == p[1]["theme"],
        )
        bridge = data["bridges"]["+".join(sorted((x["theme"], y["theme"])))]
        questions = [bridge, x["ask"], y["ask"]]
    return sides, questions


_cache = OrderedDict()
_pending = set()
_calls = deque()
_lock = threading.Lock()


def pick(sides, questions, books):
    # Cache dies on deploy. Include exact copy, scope and edition for safe reuse.
    key = (
        "en-v1",
        tuple((k, books[k]["digest"], names) for k, names in sides),
        tuple(questions),
    )
    with _lock:
        if key in _cache:
            return _cache[key]
        now = time.monotonic()
        while _calls and now - _calls[0] >= 86400:
            _calls.popleft()
        if key in _pending or len(_pending) >= 3 or len(_calls) >= 150:
            return None
        _pending.add(key)
        _calls.append(now)
    try:
        titles = [(books[k]["title"], names) for k, names in sides]
        answers, _ = llm.decide(
            json.dumps(titles),
            {
                "pick": {
                    "type": "choice",
                    "criteria": {
                        **{str(i): q for i, q in enumerate(questions)},
                        "skip": "None works for both books.",
                    },
                    "instructions": "Choose the clearest question that needs both books. Prefer a real choice or a puzzle. Skip if none fits both.",
                }
            },
            timeout=8,
            retries=0,
        )
        choice = answers["pick"]["choice"]
        if choice not in ("0", "1", "2", "skip"):
            return None
        result = None if choice == "skip" else int(choice)
        with _lock:
            _cache[key] = result
            if len(_cache) > 512:
                _cache.popitem(last=False)
        return result
    except (RuntimeError, ValueError, KeyError, TypeError, OSError):
        return None
    finally:
        with _lock:
            _pending.discard(key)
