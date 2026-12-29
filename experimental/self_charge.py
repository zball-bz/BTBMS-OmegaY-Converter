"""双宿主高度以后的共享行试验。参见 self_charge.md。"""

from __future__ import annotations

from full import embedding
from full import weak_y as wy
from full.fan import Inconsistent
from low.native_bt import bt_step, parse_bt

from .canonical_scope import fields
from .mixed_shared import Y_SELF, Mixed, _need
from .self_rows import cap, normalize, scope

Y_DIRECT = Y_SELF + (4, 9, 22, 35, 41, 34)
Y_TOP = Y_DIRECT[:-1] + (35,)
B_DIRECT = parse_bt("(0)(1^(2,2))(2^(3,2),1)")
B_TOP = parse_bt("(0)(1^(2,2))(2^(3,2),2)")


class SelfPrice(Mixed):
    limit = Y_TOP + (1,)

    def _chains(self):
        super()._chains()
        self.self_price = set()
        self.saturated = set()
        for x, q in self.shared.items():
            z = x + 1
            if (
                z < self.after[x]
                and z + 1 < self.end[z]
                and self.parents[z + 1][1:2] == (q,)
            ):
                self.self_price.add(x)
                if self.end[z] < self.after[x]:
                    self.saturated.add(x)
        targets = set(self.links.values())
        self.hidden.clear()
        for i in reversed(range(self.N)):
            preserve = i in self.self_price and (i in self.links or i in self.saturated)
            follow = self.live[self.after.get(i, i + 1)]
            if i in targets and self.end[i] <= follow and not preserve:
                self.hidden.add(i)
                self.live[i] = follow
            else:
                self.live[i] = i

    def _payload(self, x):
        if x in self.extras:
            return self.extras[x]
        p = self.mark[x]
        if x in self.shared:
            q = self.shared[x]
            charge = ((q, self.shared_price(x)),)
            if x in self.saturated:
                charge += ((q, ()),)
        else:
            charge = ((p, ()),)
        if x in self.links:
            z = self.links[x]
            if z in self.self_price:
                charge = ((p, cap(self.N)),)
            elif z in self.shared:
                charge = ((p, self.shared_price(z)),) + self._payload(z)[1:]
            else:
                charge += self._payload(z)
        self.extras[x] = charge
        return charge

    def shared_price(self, x):
        if x in self.self_price:
            return self.K(self.shared[x])
        if x in self.prices:
            return self.prices[x]
        _need(x not in self.working, "共享价形成循环")
        self.working.add(x)
        body = []
        positive = False
        z = x + 1
        p = self.shared[x]
        while z < self.after[x]:
            t = self.end[z]
            k = z + 1
            if k == t:
                body.append(((self.N, ()),))
            else:
                positive = True
                if len(self.parents[k]) > 1:
                    _need(self.parents[k][1] <= p, "共享混合孩子的第二父越过共享上父")
                    charge = self.column(k, skip=1)
                    head = ((self.N, ()),) + self._attach(
                        charge, self.N + 1 + len(body), {}
                    )
                    tail = self.emit(z, t, offset=len(body), omit=self.folded_leaf(k))
                    body.append(head)
                    body.extend(tail[1:])
                else:
                    body.extend(self.emit(z, t, offset=len(body)))
            z = t
        if not positive:
            body.append(((self.N, ()),))
        h = scope(tuple(body), self.N)
        _need(all(a <= p or a >= self.N for a in fields(h)), "共享价含未开放的早名")
        self.prices[x] = h
        self.working.remove(x)
        return h


def predict(y, *, check=True):
    if tuple(y) > Y_TOP:
        raise ValueError("超出本段候选范围")
    result = normalize(SelfPrice(y, check=check).raw())
    if check and not embedding.bt_standard(result):
        raise Inconsistent("候选像不是原生标准式")
    return result


def invert(t, *, check=True):
    from full.normal_y import normalize as canonical

    from .reverse_open import compile_bt

    y = canonical(compile_bt(t, check=check))
    if check and predict(y) != t:
        raise Inconsistent("原生标准化以后没有通过候选回读")
    return y


def verify_branch(n):
    _need(type(n) is int and n >= 1, "必须取正下标")
    for y, t in ((Y_DIRECT, B_DIRECT), (Y_TOP, B_TOP)):
        _need(predict(y) == t and invert(t) == y, "端点不符")
        u = wy.step(y, n)
        v = bt_step(t, n)
        _need(predict(u) == v and invert(v) == u, "正支不符")
