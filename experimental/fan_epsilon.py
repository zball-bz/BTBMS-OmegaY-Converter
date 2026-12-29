"""全域 BT 的 ω 对数、ω 幂，以及把 P 只留给 ε 数极限点的比较。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks, cross, fan
from full import ordinal_y as oy
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import BudgetExceeded
from low import bridge
from low.native_bt import _copy, bt_step, show_bt

ROOT = ((),)
WEAK = ((0, ()),)
STRONG = (WEAK + WEAK,)
EPS0 = ROOT + STRONG


@lru_cache(maxsize=16384)
def core(b):
    j = next((i for i, c in enumerate(b) if c == WEAK), len(b))
    v = _copy(tuple(() if c == WEAK else c for c in b[j:]), 0, -j)
    return b[:j], v


def is_epsilon(b):
    return bool(b and b != ROOT and () not in b[1:] and WEAK not in b)


def attach(a, v):
    return a + tuple(c or WEAK for c in _copy(v, 0, len(a)))


def log_bt(b, *, check=True):
    if not b or b[0] or () in b[1:] or check and not bt_standard(b):
        raise ValueError("需要标准 BT 单根项")
    a, v = core(b)
    if a == ROOT:
        return v
    return blocks.add_bt(a, v, check=False)


def exp_bt(b, *, check=True):
    if check and not bt_standard(b):
        raise ValueError("需要标准 BT 项")
    if not b:
        return ROOT
    chunks = blocks.split_bt(b, check=False)
    a, _ = core(chunks[0])
    if a != ROOT and chunks[0] == a:
        return attach(a, blocks.pack_bt(chunks[1:]))
    return attach(a, b)


def next_epsilon_bt(b, *, check=True):
    if check and not bt_standard(b):
        raise ValueError("需要标准 BT 项")
    if not b:
        return EPS0
    a, _ = core(blocks.split_bt(b, check=False)[0])
    return a + STRONG


@lru_cache(maxsize=8192)
def log_y(y):
    return oy.log_omega(oy.thin(y))


@lru_cache(maxsize=8192)
def epsilon_index(y):
    """输入必须已知为 ε 数。"""
    t = y
    while True:
        u = oy.epsilon(t)
        if u == y:
            return t
        if u < y or not t:
            raise ValueError("需要 ε 数")
        if t[-1] == 1:
            t = t[:-1]
        else:
            j = cross._first(lambda i, t=t: oy.epsilon(wy.step(t, i, check=False)) >= y)
            t = wy.step(t, j, check=False)


@lru_cache(maxsize=8192)
def preceding(side, t):
    """对 ε 数返回上一枚 ε 数。ε0 返回空，指标为极限返回 None。"""
    if side:
        if t == EPS0:
            return ()
        if t[-1:] == STRONG:
            return t[:-1]
        return None
    z = epsilon_index(t)
    if not z:
        return ()
    return oy.epsilon(z[:-1]) if z[-1] == 1 else None


class Compare(cross.Compare):
    """继承 P 的接口，只有 ε 指标都为非零极限时真正使用上界。"""

    def _less(self, side, s, t):
        if self.budget is not None and self.calls >= self.budget:
            raise BudgetExceeded("已到比较预算")
        self.calls += 1
        if not t:
            return False
        if not s:
            return True
        if self.known is not None:
            r = self.known(t, s) if side else self.known(s, t)
            if r is not None:
                return r > 0 if side else r < 0
        split = (blocks.split_y, blocks.split_bt)
        a = split[side](s, check=False)
        b = split[1 - side](t, check=False)
        if len(a) > 1 or len(b) > 1:
            for x, y in zip(a, b, strict=False):
                if self.less(side, x, y):
                    return True
                if self.less(1 - side, y, x):
                    return False
            return len(a) < len(b)
        logs = (log_y, log_bt)
        u = logs[side](s)
        v = logs[1 - side](t)
        if u != s or v != t:
            return self.less(side, u, v)
        p = preceding(side, s)
        q = preceding(1 - side, t)
        if p is not None and q is not None:
            return self.less(side, p, q)
        if p is not None:
            return self.less(side, p, t)
        if q is not None:
            return not self.less(1 - side, q, s)
        u = cross.step(side, s, self.indices[side](s))
        if not self.less(side, u, t):
            return False
        j = cross._first(
            lambda i: not self.less(1 - side, cross.step(1 - side, t, i), u)
        )
        return not self.less(1 - side, cross.step(1 - side, t, j + 1), s)


class Trial(fan.Trial):
    """H 只在 ε 指标为正极限时尝试。未给出证明时仍是候选。"""

    def forward(self, y, *, check=True):
        y = tuple(y)
        if check and not wy.standard(y):
            raise ValueError("需要标准 Y 词")
        jobs = [y]
        while jobs:
            t = jobs[-1]
            if t in self.memo:
                jobs.pop()
                continue
            self._count()
            try:
                parts = blocks.split_y(t, check=False)
                if self.local and t <= bridge.Y_MAX:
                    out = bridge.to_BT(t, check=False)
                elif len(parts) > 1:
                    out = blocks.pack_bt(self.memo[p] for p in parts)
                elif (a := log_y(t)) != t:
                    out = exp_bt(self.memo[a], check=False)
                elif (a := preceding(0, t)) is not None:
                    out = next_epsilon_bt(self.memo[a], check=False)
                else:
                    out = fan.reconstruct(t, self.memo.__getitem__, check=False).b
                    if not is_epsilon(out) or preceding(1, out) is not None:
                        raise fan.Inconsistent("候选未保持 ε 极限点类型")
            except KeyError as missing:
                jobs.append(missing.args[0])
                continue
            self.memo[t] = out
            jobs.pop()
        return self.memo[y]

    def backward(self, b, *, check=True):
        if check and not bt_standard(b):
            raise ValueError("需要标准 BT 项")
        if not b:
            return ()
        if self.local and b <= bridge.BT_MAX:
            return bridge.from_BT(b, check=False)
        return bridge._locate(
            fan.layer_upper(b),
            b,
            lambda t, n: wy.step(t, n, check=False),
            lambda t: self.forward(t, check=False),
        )


def sharp(d):
    if d < 2:
        raise ValueError("要求 d≥2")
    a = ((), WEAK * d)
    return a + (WEAK, ((2, ()),) * d, ((2, ()),)), (1,) + tuple(
        1 << k for k in range(1, d + 1)
    ) + (3,)


def test():
    for d in range(2, 8):
        b, y = sharp(d)
        assert bt_standard(b) and wy.standard(y)
        assert exp_bt(log_bt(b)) == b
        assert next_epsilon_bt(b) > b
        for n in range(6):
            z = bt_step(b, n)
            assert exp_bt(log_bt(z)) == z
            assert wy.step(y, n + 1) == (1,) + y[1:-1] * (n + 2)
        print(show_bt(b), y)


if __name__ == "__main__":
    test()
