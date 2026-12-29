"""有限树型及末列型的合并查找。只接受同一算法正反回读并通过原生检查的项。"""

from __future__ import annotations

from functools import lru_cache

from full import blocks,calibrated as ca,barriers
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent

from . import (
    closed_forests,
    root_family, root_reentry, root_release, root_ancestry, kernel, strata,
    j_open_trees,
    j_open_lists,
    j_open_heads,
    j_nested_names,
    j_recursive_names,
    j_following_names,
    j_branching_names,
    j_crossing_names,
    j_high_returned,
    j_many_names,
    j_multiple_prices,
    j_grade_words,
    j_grade_caps,
    diagonal,
    first_name,
    j_degree_two_path,
    j_unary,
    j_name_return,
    j_sibling_series,
    j_single_trees,
    j_layered_trees,
    j_grade_closed,
    j_grade_names,
    j_mixed_names,
    j_named_child,
    j_named_column,
    j_named_forest,
    j_named_relative,
    j_path_words,
    j_power_path,
    j_relative_powers,
    j_suffix,
    j_two_names,
    multi_jump,
    ordinary_tail,
    reduction,
    three_fans,
)
from . import mixed_parents as mp
from .graded_trees import Outside


def _tail_y(y):
    return j_suffix.predict(y, base=mp.predict)


def _tail_b(b):
    return j_suffix.invert(b, base=mp.invert)


ROUTES = (
    ("diagonal", diagonal.predict, diagonal.invert),
    ("root_family",root_family.to_bt,root_family.to_y),
    ("reentry",root_reentry.to_bt,root_reentry.to_y),
    ("release",root_release.to_bt,root_release.to_y),
    ("ancestry",root_ancestry.to_bt,root_ancestry.to_y),
    ("strata",strata.predict,strata.invert),
    ("kernel",kernel.predict,kernel.invert),
    ("parents", mp.predict, mp.invert),
    ("first_name", first_name.predict, first_name.invert),
    ("closed", closed_forests.predict, closed_forests.invert),
    ("three_fans", three_fans.predict, three_fans.invert),
    ("mixed_names", j_mixed_names.predict, j_mixed_names.invert),
    ("named_child", j_named_child.predict, j_named_child.invert),
    ("named_forest", j_named_forest.predict, j_named_forest.invert),
    ("named_column", j_named_column.predict, j_named_column.invert),
    ("named_relative", j_named_relative.predict, j_named_relative.invert),
    ("relative_powers", j_relative_powers.predict, j_relative_powers.invert),
    ("two_names", j_two_names.predict, j_two_names.invert),
    ("name_path", j_power_path.predict, j_power_path.invert),
    ("degree_two_path", j_degree_two_path.predict, j_degree_two_path.invert),
    ("path_words", j_path_words.predict, j_path_words.invert),
    ("name_return",j_name_return.predict,j_name_return.invert),
    ("sibling_series",j_sibling_series.predict,j_sibling_series.invert),
    ("unary",j_unary.predict,j_unary.invert),
    ("single_trees",j_single_trees.predict,j_single_trees.invert),
    ("layered_trees",j_layered_trees.predict,j_layered_trees.invert),
    ("open_trees",j_open_trees.predict,j_open_trees.invert),
    ("open_lists",j_open_lists.predict,j_open_lists.invert),
    ("open_heads",j_open_heads.predict,j_open_heads.invert),
    ("nested_names",j_nested_names.predict,j_nested_names.invert),
    ("recursive_names",j_recursive_names.predict,j_recursive_names.invert),
    ("following_names",j_following_names.predict,j_following_names.invert),
    ("branching_names",j_branching_names.predict,j_branching_names.invert),
    ("crossing_names",j_crossing_names.predict,j_crossing_names.invert),
    ("high_returned",j_high_returned.predict,j_high_returned.invert),
    ("many_names",j_many_names.predict,j_many_names.invert),
    ("multiple_prices",j_multiple_prices.predict,j_multiple_prices.invert),
    ("grade_words",j_grade_words.predict,j_grade_words.invert),
    ("grade_caps",j_grade_caps.predict,j_grade_caps.invert),
    ("suffix", _tail_y, _tail_b),
    ("names", j_grade_names.predict, j_grade_names.invert),
    ("closed_tail", j_grade_closed.predict, j_grade_closed.invert),
)


@lru_cache(maxsize=1024)
def _one(side, t, rows_only):
    low = t <= (multi_jump.Y_TOP if side == "y" else multi_jump.B_TOP)
    routes = (
        (("multi", multi_jump.predict, multi_jump.invert),)
        if low and not rows_only
        else ROUTES
    )
    if side=="y" and len(t)==8 and t[1]>=4 and t==barriers.y_point(t[1]-3):
        raise Outside("该八位词已有更高的秩下界，旧外推失效。请用 locate-y 查看界。")
    if side=="y" and len(t)>1 and t[1]>=4:
        v=barriers.v_point(t[1]-3)
        if t==v:
            raise Outside("六位词有单独的等秩稿，旧根价被排除。请用默认方向或 locate-y。")
    scans={"single_trees","layered_trees","open_trees","open_lists","open_heads","nested_names","recursive_names","following_names","many_names"}
    for key, f, g in routes:
        if key in scans:
            raw=f
            def f(u):
                if len(u)>1 and u[1]>80:raise Outside("仅显式试算有限的低阶规则")
                return raw(u,max_nodes=min(sum(u),max(8,2*len(u))))

        if rows_only and key in {"strata","kernel"}:continue
        try:
            if side == "y":
                y = t
                b = f(y)
                if g(b) != t:
                    continue
            else:
                b = t
                y = g(b)
                if f(y) != t:
                    continue
            if not bt_standard(b) or not wy.standard(y) or not ca.compatible(y,b):
                continue
            if low != (b <= multi_jump.B_TOP) or low != (y <= multi_jump.Y_TOP):
                continue
            if (
                len(blocks.split_y(y, check=False)) != 1
                or len(blocks.split_bt(b, check=False)) != 1
            ):
                continue
        except (ValueError, IndexError, KeyError, ArithmeticError, StopIteration):
            # 不能由这项规则解释，尝试下一个有明确语法条件的子族。
            continue
        return y, b, key

    def smaller(z):
        if not z < t:
            raise Outside("参数没有严格下降")
        split, pack = (
            (blocks.split_y, blocks.pack_bt)
            if side == "y"
            else (blocks.split_bt, blocks.pack_y)
        )
        return pack(_one(side, w, rows_only)[int(side == "y")] for w in split(z))

    if rows_only or not low:
        try:
            v, _, _ = ordinary_tail.translate(side == "bt", t, smaller)
            a, b = (v, t) if side == "bt" else (t, v)
            if low == (b <= multi_jump.B_TOP) and low == (a <= multi_jump.Y_TOP):
                return a, b, "ordinary_tail"
        except (ValueError, KeyError, IndexError, ArithmeticError, StopIteration):
            pass
    if not rows_only and not low and reduction.form(side == "bt", t).op != "point":

        def resolve(z):
            if not z < t:
                raise Inconsistent("递归分解未降低")
            return _one(side, z, False)[int(side == "y")]

        v, _ = reduction.derive(side == "bt", t, resolve)
        return (t, v, "degree") if side == "y" else (v, t, "degree")
    raise Outside("这一分量尚无通过往返校验的结构公式。不能据此断定没有同秩项。")


def pair(side, t, *, rows_only=False):
    if side not in ("y", "bt"):
        raise ValueError("方向须为 y 或 bt")
    chunks = (blocks.split_y if side == "y" else blocks.split_bt)(tuple(t))
    pieces = []
    for c in chunks:
        y, b, key = _one(side, c, rows_only)
        if side == "y":
            if _one("bt", b, rows_only)[:2] != (y, b):
                raise Inconsistent("另一方向的首个可用公式不一致")
        elif _one("y", y, rows_only)[:2] != (y, b):
            raise Inconsistent("另一方向的首个可用公式不一致")
        pieces.append((y, b, key))
    y = blocks.pack_y(a for a, _, _ in pieces)
    b = blocks.pack_bt(a for _, a, _ in pieces)
    if not wy.standard(y) or not bt_standard(b):
        raise Inconsistent("各分量接合后不是标准项")
    if not ca.compatible(y,b):raise Inconsistent("分量接合没有通过高位秩界")
    return y, b, tuple(key for _, _, key in pieces)


def predict(y):
    return pair("y", y)[1]


def invert(b):
    return pair("bt", b)[0]


def by_y_rows(y):
    return pair("y", y, rows_only=True)[1]


def by_bt_rows(b):
    return pair("bt", b, rows_only=True)[0]


def witness(b, keys):
    """直接树码可给出归约前的原词，末段法可能有多次归约，故不拼造中间词。"""
    emit = {
        "first_name": first_name.raw,
        "closed": closed_forests.raw,
        "parents": mp.raw,
    }
    out = []
    for part, k in zip(blocks.split_bt(b, check=False), keys, strict=True):
        if k not in emit:
            return None
        out.extend(emit[k](part))
    return tuple(out)
