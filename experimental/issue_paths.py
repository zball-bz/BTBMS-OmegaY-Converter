"""签发合取的有限例子。母项的名字和命中共同决定其唯一依赖。"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class Mother:
    name: int
    hit: bool
    initial: bool
    largest_slot: int


@dataclass(frozen=True)
class Cut:
    older: tuple[bool, ...]
    records: tuple[Mother, ...]
    issued: tuple[tuple[int, ...] | None, ...]

    def ordered(self):
        out = []
        for a, indexes in enumerate(self.issued):
            active = bool(a and self.older[a] and indexes is not None)
            for j in indexes or ():
                if not active:
                    break
                m = self.records[j]
                active = (max(m.name, m.largest_slot) < a and
                          (m.initial or (m.name >= 0 and m.hit and out[m.name])))
            out.append(active)
        return tuple(out)

    def paths(self):
        bad = set()
        back = [set() for _ in self.issued]
        for a, indexes in enumerate(self.issued):
            if not a or not self.older[a] or indexes is None:
                bad.add(a)
            for j in indexes or ():
                m = self.records[j]
                if max(m.name, m.largest_slot) >= a:
                    bad.add(a)
                if not m.initial:
                    if m.name < 0 or not m.hit:
                        bad.add(a)
                    else:
                        back[m.name].add(a)
        q = deque(bad)
        while q:
            for a in back[q.popleft()]:
                if a not in bad:
                    bad.add(a)
                    q.append(a)
        return tuple(a not in bad for a in range(len(back)))


def test():
    rnd = random.Random(765)
    for _ in range(10000):
        n = rnd.randint(2, 32)
        rows = tuple(Mother(rnd.randrange(-1, n), rnd.random() < .85,
                            rnd.random() < .25, rnd.randrange(-1, n))
                     for _ in range(2 * n))
        flags = tuple(rnd.random() < .93 for _ in range(n))
        issues = tuple(None if rnd.random() < .1 else
                       tuple(rnd.choices(range(2 * n), k=rnd.randrange(4)))
                       for _ in range(n))
        c = Cut(flags, rows, issues)
        assert c.ordered() == c.paths()
    print("10000 组有限签发的逐个求值和路径闭包一致。")


if __name__ == "__main__":
    test()
