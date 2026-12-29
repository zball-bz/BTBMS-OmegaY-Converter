"""带旧号的末次复制。标记前缀始终按所属的原用户计算。"""

from dataclasses import dataclass

from experimental import charged_tip_lane as lane
from experimental import lifted_cover as lc


@dataclass(frozen=True)
class Ticket(lc.Part):
    ticket: int = 0


class Frame(lc.Frame):
    def __init__(self, y, d, B, f, U, lev, full, conf):
        super().__init__(y, d, B, f, U, lev, full)
        self.conf = conf

    def asnew(self, y, B, f, U):
        return Frame(y, self.d, B, f, U, self.lev, self.full, self.conf)

    def ticket(self, i):
        return getattr(self.U[i], "ticket", 0)

    def check(self, cert=False):
        X = tuple(range(len(self.U)))
        lane.verify(
            self.S.a,
            X,
            *self.conf,
            self.ticket,
            lambda i: self.U[i].M if self.U[i] else (),
        )
        return super().check(cert)

    def price(self, x, i, h, s=None):
        z = lane.fee(self.S.a, *self.conf, x, h, self.ticket)
        if z is not None:
            p = h[0][1]
            return self.basis(self.owner(p)) + lane.compact(z, self.f)
        return super().price(x, i, h, s)
