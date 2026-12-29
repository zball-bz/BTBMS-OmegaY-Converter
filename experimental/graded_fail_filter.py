"""用真正超出一步的原生预报，反查低接前的哪道物理条件首先拒绝。"""

from collections import Counter

from full import template_self as ts
from low.native_bt import show_bt

from . import graded_first_failure as ff
from . import graded_gate as gate
from . import graded_letters as g
from . import graded_static as ph
from . import physical_direct as direct
from . import physical_exits as exits
from . import physical_reverse_checks as physical
from .graded_ledger import Invalid
from .graded_origin import Trace
from .graded_scope import Scope


def check(h, q, z, st, examples):
    t = Trace(h)
    if z not in t.T or q > 2 and q not in t.T:
        return "other"
    why = Counter()
    ff.phase(t, q, z, why)
    issue = next(iter(why))
    try:
        raw = g.yread(h)
        Scope().apply(raw)
    except Invalid as e:
        return "ledger " + str(e.args[0])
    if g.ywrite(raw) != h:
        return "not serialized"
    typed = tuple(g.get(False).tree(r, 0) for r in raw)
    high = g._decode(g.bwrite(typed))
    U = ((),) + ph.low(high[1:], True)
    assert ((),) + ph.low(U[1:]) == high
    if issue == "direct":
        try:
            direct.scan(U, Counter(), stage="post", ready=True)
        except AssertionError as e:
            if not e.args or e.args[0][0] not in (
                "incompatible",
                "pure limit",
                "highest",
                "lift",
            ):
                raise
            st["direct " + e.args[0][0]] += 1
        else:
            raise AssertionError(("missing direct", h, q, z, show_bt(U)))
    else:
        assert issue in ("inherited", "late")
        try:
            exits.inspect(U, "post", Counter())
        except ArithmeticError as e:
            if e.args[0][0] != "nondecreasing return":
                raise
            st["body " + e.args[0][2]] += 1
        else:
            raise AssertionError(("missing body", h, q, z, show_bt(U)))
    try:
        physical.scan(U, Counter())
    except physical.Outside as e:
        reason = e.args[0]
        key = reason[0] if isinstance(reason, tuple) else reason
        st["class " + issue] += 1
        examples.setdefault((issue, key), (h, q, z, show_bt(U)))
        if issue == "direct" and why.get("private"):
            st["private " + key] += 1
        return "physical " + key
    raise AssertionError(("passed", h, q, z, why, show_bt(U), show_bt(high)))


def audit(first=10, n=120, seed=592, verbose=0):
    st = Counter()
    examples = {}
    for h in gate.samples(first, n, seed):
        if ts.leaves(False, h):
            continue
        for q, z, trial in ff.trial(h):
            if ff.short_control(trial, q, z) or ts.leaves(False, trial):
                continue
            try:
                mark = check(trial, q, z, st, examples)
                st[mark] += 1
            except Exception:
                print("trial", trial, q, z, flush=True)
                raise
    if verbose:
        for key, t in sorted(examples.items()):
            print(key, t)
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
