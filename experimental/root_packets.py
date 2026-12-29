"""同一根上多枚外名列、普通叶和相邻两类上确界。见 root_packets.md。"""

from __future__ import annotations

from dataclasses import dataclass

from full import grades as gr

B = gr.BARE


def fee(d, x, p=None):
    row = ((x, B),) if p is None else ((x, B), (p, B))
    return d, (row,)


def crown(d):
    return (1, d + 3, d + 4, 2, d + 5, d + 8, d + 10)


def triplet(d):
    return d + 9, d + 14, d + 17


@dataclass(frozen=True, order=True)
class Packet:
    d: int
    m: int = 1
    leaves: int = 0
    limit: bool = False

    def __post_init__(self):
        if (
            any(type(v) is not int for v in (self.d, self.m, self.leaves))
            or self.d < 0
            or self.m < 1
            or self.leaves < 0
        ):
            raise ValueError("d 和普通叶数须非负，外名列数须为正")
        if self.limit and not (self.leaves == 1 or (self.m == 1 and not self.leaves)):
            raise ValueError("取上确界时，末种列只能有一枚")

    def raw(self):
        d = self.d
        t = (1, 2, 4) + triplet(d) * self.m + (d + 9,) * self.leaves
        if self.limit:
            return t + (d + 10,)
        if self.leaves:
            return t
        return t[:-1] + (d + 16,)

    def y(self):
        h = crown(self.d)
        if self.m == 1 and not (self.leaves or self.limit):
            return h
        return h + self.raw()[2:]

    def form(self):
        row = ((),) + tuple(
            ((0, fee(self.d, x, 0 if x <= self.m else None)),)
            for x in range(1, self.m + self.leaves + 1)
        )
        if self.limit:
            return row + (((len(row) - 1, B),),)
        return row

    def bt(self):
        return gr.decode(self.form())

    def at(self, bt):
        return self.bt() if bt else self.y()

    def label(self):
        return f"{self.d},{self.m},{self.leaves}" + ("*" if self.limit else "")

    @classmethod
    def parse(cls, s):
        v = s.replace("，", ",").strip()
        q = v.endswith("*")
        p = tuple(map(int, v.removesuffix("*").split(",")))
        if len(p) != 3:
            raise ValueError("需要 d,外名列数,普通叶数，可在最后加 *")
        return cls(*p, limit=q)

    @classmethod
    def read_y(cls, t):
        if len(t) < 7:
            return None
        d = t[1] - 3
        if d < 0 or t[:7] != crown(d):
            return None
        if len(t) == 7:
            return cls(d)
        if t[7] != 4:
            return None
        limit = t[-1] == d + 10
        u = t[8:-1] if limit else t[8:]
        if not u:
            return None
        if u[-1] == d + 16:
            u = u[:-1] + (d + 17,)
        i = 0
        while u[i : i + 3] == triplet(d):
            i += 3
        if not i:
            return None
        try:
            z = cls(d, i // 3, len(u) - i, limit)
        except ValueError:
            return None
        return z if z.y() == t else None

    @classmethod
    def read_form(cls, f):
        if len(f) < 2 or f[0] or len(f[1]) != 1:
            return None
        d = f[1][0][1][0]
        limit = f[-1] == ((len(f) - 2, B),)
        n = len(f) - 1 - int(limit)
        i = 0
        while i < n and f[i + 1] == ((0, fee(d, i + 1, 0)),):
            i += 1
        if not i:
            return None
        try:
            z = cls(d, i, n - i, limit)
        except ValueError:
            return None
        return z if z.form() == f else None

    @classmethod
    def read(cls, bt, t):
        if not bt:
            return cls.read_y(t)
        if len(t) < 2 or t[0] or len(t[1]) != 1:
            return None
        return cls.read_form(gr.encode(t, check=False))

    def repetition(self, n):
        """上确界的同号真实支。外名上确界的 Y 支还需补足末位。"""
        if not self.limit or type(n) is not int or n < 0:
            raise ValueError("要求上确界的一条自然数支")
        return Packet(
            self.d,
            self.m + (n if not self.leaves else 0),
            self.leaves + (n if self.leaves else 0),
        )

    def positive(self):
        """裸列群后只添一枚同次普通叶。"""
        return Packet(self.d, self.m, 1)
