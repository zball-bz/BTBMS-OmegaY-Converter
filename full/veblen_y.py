"""弱 ω-Y 内的 Veblen 二元函数和 Γ 枚举。证明见 veblen_y.md。

所有入口接受合法原始词。默认输出标准词；raw=True 时保留施工中的原始词。
"""
from __future__ import annotations

from . import ordinal_y as oy
from . import normal_y as ny
from . import weak_y as wy

Word = tuple[int, ...]
OMEGA = (1, 2)
GAMMA_BLOCK = (4, 6, 8)


def _base(s):
    s = tuple(s)
    if s[:2] != OMEGA or any(type(x) is not int or x < 4 for x in s[2:]):
        raise ValueError("起点应以 1,2 开始，此后每位至少为 4")
    return s


def _finish(word, raw):
    return word if raw else ny.normalize(word)


def _copy(t: Word, d: int) -> Word:
    return tuple(i + d for i in t)


def _replace(s: Word, block: Word, u: Word) -> Word:
    out = list(s)
    for i in u:
        if i == 1:
            out.extend(block)
        else:
            out.append(i + 3)
    return tuple(out)


def _block(g: Word) -> Word:
    """参数 g 为非零下标的任意原始代表。"""
    t = oy.thin(tuple(g))
    if not t:
        raise ValueError("这里需要非零 Veblen 等级")
    if all(x == 1 for x in t):
        t = t[1:]
    return (4,) + _copy(t, 5)


def next_value(s: Word, g: Word, *, raw=False) -> Word:
    """对正等级 g，取严格大于 ρ(s) 的最小 φ_{ρ(g)} 值。"""
    return _finish(_base(s) + _block(g), raw)


def phi(g: Word, b: Word, *, raw=False) -> Word:
    """φ_{ρ(g)}(ρ(b))，其中 φ₀(β)=ω^β。"""
    if not g:
        return _finish(oy.power(OMEGA, tuple(b)), raw)
    block = _block(g)
    return _finish(_replace(OMEGA + block, block, oy.thin(tuple(b))), raw)


def next_gamma(s: Word, *, raw=False) -> Word:
    """对规定形状的起点取严格较大的最小 Γ 数。"""
    return _finish(_base(s) + GAMMA_BLOCK, raw)


def gamma(b: Word, *, raw=False) -> Word:
    """Γ_{ρ(b)}，从 Γ₀ 开始枚举 γ↦φ_γ(0) 的固定点。"""
    return _finish(_replace(OMEGA + GAMMA_BLOCK, GAMMA_BLOCK, oy.thin(tuple(b))), raw)


def _check(s, t, u, n):
    """在实际 Y 分支上逐项复核，允许非标准 s、t、u。"""
    def step(x, i):
        return wy.step(x, i, check=False)

    def block(v):
        return (4,) + _copy(v, 5)

    def need(predicate):
        if not predicate:
            raise AssertionError((s, t, u, n))

    w = s + block(t)
    if not t:
        z = s
        for _ in range(n):
            z = oy.power(s, z)
    elif t[-1] == 1:
        c = block(t[:-1])
        z = s + c
        for _ in range(n):
            z = _replace(s, c, z)
    else:
        z = s + block(step(t, n))
    need(step(w, n) == z)
    for c in (block(t), GAMMA_BLOCK):
        v = _replace(s, c, u)
        if not u:
            need(v == s)
        elif u[-1] == 1:
            need(v == _replace(s, c, u[:-1]) + c)
        else:
            need(step(v, n) == _replace(s, c, step(u, n)))

    z = s + (4, 6)
    for _ in range(n):
        z = s + block(z)
    need(step(s + GAMMA_BLOCK, n) == z)


def replay(count=256):
    """固定随机种子，覆盖 0、后继、极限三类下标和自变量。"""
    from random import Random
    rng = Random(12546)

    def word():
        return oy.thin((1,) + tuple(rng.randrange(1, 10) for _ in range(rng.randrange(5))))

    for i in range(count):
        s = OMEGA + tuple(rng.randrange(4, 12) for _ in range(rng.randrange(4)))
        t = ((), word() + (1,), word() + (1, 2))[i % 3]
        u = ((), word() + (1,), word() + (1, 2))[(i // 3) % 3]
        for n in range(4):
            _check(s, t, u, n)
    print(f"{count} 组，{4 * count} 组支号检验通过")


if __name__ == "__main__":
    replay()
