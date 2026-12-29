"""BTBMS 与无提取弱 ω-Y。默认使用已有独立纸面推导的闭初段。

    python3 convert.py general '1,4,6,7,8' --json
    python3 convert.py general-bt '(0)(1^(2,2)(2,1),1^(2))(2^(3,2))'
    python3 convert.py pair-y '1,1000002,2000004,2000004'
    python3 convert.py pair-bt '(0)(1^(2,2){1000000}(2,1),1^(2))(2^(3,2))'
    python3 convert.py chain 'M[2][1][1]'
    python3 convert.py chain '128/1*128' --compact --at=-1
    python3 convert.py chain 'K[3;2]/Y3'
    python3 convert.py chain-bt '(0)(1^(2,2){2}(2,1^(5,5)(5,1)))'
    python3 convert.py orbit '1000000/B1/Y0' --polynomial
    python3 convert.py orbit-bt '(0)(1^(2,2){1001})/Y1/B0'
    python3 convert.py family-y '1,4,5,2,6,9,17,13,5,16,26,61,54,82,93' --polynomial
    python3 convert.py family-bt '(0)(1^(2,2){7},1^(2,2){3})' --at 12,13
    python3 convert.py compact-y '1,1000002,2000004,2000004'
    python3 convert.py compact-bt '(0)(1^(2,2){1000000}(2,1),1^(2))(2^(3,2))'
    python3 convert.py bell '3,2,1/bt/2' --compact
    python3 convert.py bell-bt 'Bell[3,2,1]/bt/2'
    python3 convert.py group-y '1,4,17,77,366,1794,8962'
    python3 convert.py three '1,5,23' --compact
    python3 convert.py fork '2/1,1,0,2/0,0,1/0,0+' --compact
    python3 convert.py anchor '3,1@3' --compact
    python3 convert.py raw-branch 1,1,1
    python3 convert.py pocket '1@3' --compact
    python3 convert.py pocket 1
    python3 convert.py shared-pocket '1@2'
    python3 convert.py flat '3,2/2,0/1,1'
    python3 convert.py bare-profile '1/3,2'
    python3 convert.py bare-row '3,2@1/3'
    python3 convert.py marks '4,3@2,1,0/0,0'
    python3 convert.py relay '4,3@2/1/1,0' --compact
    python3 convert.py relay '3,2@2/1,1,0' --compact
    python3 convert.py active '5,3@2/1' --compact
    python3 convert.py tag '3,2/3,1,1,0' --compact
    python3 convert.py gate 1 --compact
    python3 convert.py ledge 2 --compact
    python3 convert.py stack '7,5/4,4/4,0' --compact
    python3 convert.py anchor '7,5,2,2,0' --compact
    python3 convert.py root '99,2,1' --compact
    python3 convert.py locate-y '1,5,31,32,2,7,38,69,75' --compact
    python3 convert.py walk '2,1,1,2,2'
    python3 convert.py y '1,5,33,280' --kernel --json
    python3 convert.py y '1,4,2,6,4,9,14,16,4,8,4' --roundtrip
    python3 convert.py y '1,3,4,2,5,8,10' --roundtrip
    python3 convert.py bt '(0)(1^(2,1),1^(2))' --candidate --branches 3
    python3 convert.py y '1,4,5,2,6,9,13,6' --candidate --roundtrip
    python3 convert.py bt '(0)(1^(2,2)(2))(2^(3))(3^(4,4)(4))' --candidate
    python3 convert.py bt '(0)(1^(2,2))(2^(3,1))(2^(4,1))' --rows --json
    python3 convert.py reduce-y '1,2,4,7,9' --json
    python3 convert.py embed '1,4,6'
    python3 convert.py normalize-y '1,2,5,7,10,5'
    python3 convert.py direct '(0)(1^(2))(2^(3))'
    python3 convert.py direct '(0)(1^(2,1),1^(2))' --candidate

--rows 单独运行结构公式。--candidate 启用扩大初段的研究算法。共尾嵌入的三个命令单独输出，
不把它们当作等秩换算。只依赖 Python 标准库。
"""

from __future__ import annotations

import argparse
import json
from functools import lru_cache
from collections.abc import Callable
from dataclasses import dataclass

from experimental import (
    cold_shared,
    coordinates,
    kernel,
    strata,
    ladder,
    mixed_shared,
    multi_jump,
    post_jump,
    reduction,
    reverse_closed,
    reverse_multi,
    reverse_open,
    self_charge,
    shared_series,
    single_jump,
    structures,
    warm_shared,
)
from full import (
    calibrated,
    digits,
    groups,
    metapair,
    outer_grade,
    ringcap,
    tower,
    triple_mixed,
    two_contacts,
    wood,
)
from full import embedding as emb
from full import weak_y as wy
from full.fan import BudgetExceeded, Inconsistent, cover
from full.normal_y import normalize
from low import bridge as low


@dataclass(frozen=True)
class Method:
    key: str
    label: str
    source_max: tuple | None
    target_max: tuple
    forward: Callable
    inverse: Callable


@lru_cache(maxsize=2048)
def _first_inverse(b):
    """直接树和相应的极限可直接读出，跳过低段反向的逐数搜索。"""
    from experimental import direct_bounds, direct_words
    t=direct_words.read(b,True)
    if t is not None:return t.y()
    if len(b)>=3 and b[1] and b[1][0][1]:
        from experimental.marked_flat import Pattern
        q=Pattern.read(True,0,b)
        if q:
            y=q.convert(_first_inverse).y()
            if y<=low.Y_MAX and low.to_BT(y)==b:return y
        from experimental.marked_trees import Family
        f=Family.read(True,0,b)
        if f:
            y=f.convert(_first_inverse).y()
            if y<=low.Y_MAX and low.to_BT(y)==b:return y
        from experimental.varying_tree import Node
        z=Node.read(True,0,b)
        if z:
            y=z.convert(_first_inverse).y()
            if y<=low.Y_MAX and low.to_BT(y)==b:return y
    if calibrated.barriers.is_direct_limit(True,b):
        q=direct_bounds.supremum(direct_bounds.bounds(b,True,check=False))
        if q.b==b:return q.y
    return low.from_BT(b)


PAPER = Method(
    "paper", "独立纸面推导的闭初段", low.Y_MAX, low.BT_MAX, low.to_BT, _first_inverse
)
GROUPS = Method(
    "groups",
    "整组回填与静态行表的纸面推导段",
    groups.Y_TOP,
    groups.BT_TOP,
    groups.to_BT,
    groups.from_BT,
)
CONTACTS = Method(
    "contacts",
    "外层两行接触的纸面推导段",
    two_contacts.Y_TOP,
    two_contacts.BT_TOP,
    two_contacts.to_BT,
    two_contacts.from_BT,
)
LEVELS = Method(
    "relative",
    "相对高度与重复旧名的纸面推导段",
    metapair.Y_TOP,
    metapair.BT_TOP,
    metapair.to_BT,
    metapair.from_BT,
)
TOWER = Method(
    "tower",
    "任意有限层两行外名的纸面推导段",
    tower.Y_TOP,
    tower.BT_TOP,
    tower.to_BT,
    tower.from_BT,
)
TRIPLES = Method(
    "triples",
    "三裸尾与早名的纸面推导段",
    triple_mixed.Y_TOP,
    triple_mixed.BT_TOP,
    triple_mixed.to_BT,
    triple_mixed.from_BT,
)
DIGITS = Method(
    "digits",
    "重复第二行回款的纸面推导段",
    digits.Y_TOP,
    digits.BT_TOP,
    digits.to_BT,
    digits.from_BT,
)
WOOD = Method(
    "wood",
    "三裸同名树的纸面推导段",
    wood.Y_TOP,
    wood.BT_TOP,
    wood.to_BT,
    wood.from_BT,
)
RING = Method(
    "ring",
    "三行整对与普通子树的纸面推导段",
    ringcap.Y_TOP,
    ringcap.BT_TOP,
    ringcap.to_BT,
    ringcap.from_BT,
)
OUTER = Method(
    "outer",
    "三行回款与旧名的纸面推导段，待复核",
    outer_grade.Y_TOP,
    outer_grade.BT_TOP,
    outer_grade.to_BT,
    outer_grade.from_BT,
)
DERIVED = (PAPER, GROUPS, CONTACTS, LEVELS, TOWER, TRIPLES, DIGITS, WOOD, RING, OUTER)
UNSHARED = Method(
    "ladder",
    "研究候选，单一高父",
    ladder.Y_TOP,
    ladder.B_TOP,
    ladder.predict,
    ladder.invert_digits,
)
SHARED = Method(
    "shared",
    "研究候选，允许共享高叶",
    cold_shared.Y_TOP,
    cold_shared.B_TOP,
    cold_shared.predict,
    cold_shared.invert_digits,
)
WARM = Method(
    "warm",
    "研究候选，允许共享点带普通孩子",
    warm_shared.Y_TOP,
    warm_shared.B_TOP,
    warm_shared.predict,
    warm_shared.invert,
)
SERIES = Method(
    "series",
    "研究候选，允许连续共享副列",
    shared_series.Y_OPEN,
    shared_series.B_OPEN,
    shared_series.predict,
    shared_series.invert,
)
MIXED = Method(
    "mixed",
    "研究候选，允许共享点的孩子回到早父",
    mixed_shared.Y_SELF,
    mixed_shared.B_SELF,
    mixed_shared.predict,
    mixed_shared.invert,
)
SELF = Method(
    "self",
    "研究候选，含双宿主高度及共享点的两种付款",
    self_charge.Y_TOP,
    self_charge.B_TOP,
    self_charge.predict,
    self_charge.invert,
)
SINGLE = Method(
    "single",
    "研究候选，单个顶端高事件，允许多个上父",
    single_jump.Y_TOP,
    single_jump.B_TOP,
    single_jump.predict,
    single_jump.invert,
)
POST = Method(
    "post",
    "研究候选，单个高事件后可有普通行",
    post_jump.Y_TOP,
    post_jump.B_TOP,
    post_jump.predict,
    post_jump.invert,
)
MULTI = Method(
    "multi",
    "研究候选，每列可有多枚一次高事件",
    multi_jump.Y_TOP,
    multi_jump.B_TOP,
    multi_jump.predict,
    multi_jump.invert,
)
METHODS = (*DERIVED, UNSHARED, SHARED, WARM, SERIES, MIXED, SELF, SINGLE, POST, MULTI)


STRUCTURE = Method(
    "structure",
    "研究候选，按分量和实地址直接编解码",
    None,
    emb.LIMIT,
    structures.predict,
    structures.invert,
)


ROWS = Method(
    "rows",
    "研究候选，独立的行父读写",
    None,
    emb.LIMIT,
    structures.by_y_rows,
    structures.by_bt_rows,
)


def _initial(bt, t):
    for method in DERIVED:
        if t <= (method.target_max if bt else method.source_max):
            return (method.inverse if bt else method.forward)(t)
    return None


@lru_cache(maxsize=512)
def _derive(bt,t):
    return calibrated.translate(bt,t,known=_initial)


def _y(t):
    return _derive(False,t)[0]


def _bt(t):
    return _derive(True,t)[0]


CALIBRATED = Method(
    "calibrated","高位公式及递归换算，纸面推导待复核",
    None,emb.LIMIT,_y,_bt,
)
HEADS = Method(
    "heads","双裸首段换算候选，完整前段秩未证",
    None,emb.LIMIT,strata.predict,strata.invert,
)


KERNEL=Method("kernel","在自返实头上配对，跨侧自然性和等秩待证",None,emb.LIMIT,kernel.predict,kernel.invert)


def method_for(side, term, candidate=False):
    if side not in ("y", "bt"):
        raise ValueError("只接受 y 或 bt")
    bt=side=="bt"
    if bt and term>=emb.LIMIT:
        raise ValueError("需要严格低于总上界的输入")
    for method in (METHODS if candidate else DERIVED):
        if term <= (method.target_max if bt else method.source_max):
            return method
    try:
        _derive(bt,term)
        return CALIBRATED
    except structures.Outside:
        if candidate:
            return STRUCTURE
    raise ValueError("这个高前缀尚无独立等秩推导。可用 locate-y 或 locate-bt 定位，或用 general 和 general-bt 试算。")


def native_check(y, b):
    if not wy.standard(y):
        raise ValueError("ω-Y 词没有通过标准性判据")
    if not emb.bt_standard(b):
        raise ValueError("需要严格低于 (0)(1^(2,2)(3)) 的标准 BTBMS 项")


def pair(side, term, *, candidate=False, roundtrip=False):
    """term 为解析后的元组。返回 (标准 Y 词, BT 表, 使用的方法)。"""
    if side == "y":
        term = tuple(term)
        if not wy.standard(term):
            raise ValueError("输入不是标准 ω-Y 词")
    elif side == "bt":
        if term >= emb.LIMIT:
            raise ValueError("BT 上端点不在域内")
    method = method_for(side, term, candidate)
    if side == "y":
        y = term
        b = method.forward(y)
    else:
        b = term
        y = method.inverse(b)
    native_check(y, b)
    if method not in DERIVED and not calibrated.compatible(y,b):
        raise Inconsistent("违反已有的高位分界，拒绝返回候选")
    if method_for("y", y, candidate) != method_for("bt", b, candidate):
        raise Inconsistent("结果落入另一档，候选未通过区间检验")
    if side == "bt" or roundtrip:
        ok = method.forward(y) == b if side == "bt" else method.inverse(b) == y
        if not ok:
            raise Inconsistent("往返复算不一致")
    return y, b, method


def branches(y, b, method, limit):
    """支号按完整份数。取覆盖每一枚子项候选值的最小真实 BT 支号。"""
    if not y:
        raise ValueError("空式没有更小的标准项")
    if y[-1] == 1:
        raise ValueError("这是后继项，直接前驱在两边分别删去最后的 1 和空列")
    prev = None
    for n in range(limit + 1):
        sub = wy.step(y, n, check=False)
        try:
            child = method.forward(sub)
        except ValueError as err:
            if method not in (STRUCTURE, ROWS, CALIBRATED, HEADS, KERNEL):
                raise
            yield {"index": n, "y": low.show_y(sub), "bt": None, "reason": str(err)}
            continue
        native_check(sub, child)
        if not calibrated.compatible(sub,child):
            raise Inconsistent(f"第 {n} 支候选与高位秩界冲突")
        if not child < b or (prev is not None and prev >= child):
            raise Inconsistent(f"第 {n} 支不符合严格序")
        k, bound = cover(b, child)
        yield {
            "index": n,
            "y": low.show_y(sub),
            "bt": low.show_bt(child),
            "least_cover": k,
            "exact": bound == child,
        }
        prev = child


def reduce_term(side, text, candidate):
    is_bt = side == "bt"
    show = low.show_bt if is_bt else low.show_y
    src = (low.parse_bt if is_bt else low.parse_y)(text)
    anchors = reduction.basis(is_bt, src)
    known = {}
    proof = []
    failed = []
    for t in anchors:
        try:
            y, b, m = pair(side, t, candidate=candidate, roundtrip=True)
        except (ValueError, BudgetExceeded, ArithmeticError, RecursionError) as e:
            failed.append({"source": show(t), "reason": str(e)})
            continue
        known[t] = y if is_bt else b
        proof.append({"y": low.show_y(y), "bt": low.show_bt(b), "method": m.key})
    data = {
        "mode": "reduce",
        "input": show(src),
        "status": "共同不动点分解，纸面论证待复核",
        "basis": proof,
        "missing": failed,
    }
    if failed:
        data["result"] = "未决，仍有 " + str(len(failed)) + " 个基点需要标定"
        return data
    target, _ = reduction.derive(is_bt, src, known.__getitem__)
    y, b = (target, src) if is_bt else (src, target)
    native_check(y, b)
    if not calibrated.compatible(y,b):
        raise Inconsistent("分解后与高位分界冲突")
    data.update(y=low.show_y(y), bt=low.show_bt(b), roundtrip=True)
    data["result"] = data["y"] if is_bt else data["bt"]
    data["note"] = (
        "只在列出的基点使用外部配对。其余步骤依赖等级分解引理。"
        if proof
        else "无需另给基点。此项仅使用两边的和、幂及等级运算。"
    )
    return data


def compute(op, text, *, audit=False, minimal=False, polynomial=False, at=None, candidate=False, roundtrip=False, through=None, rows=False, heads=False, compact=False, use_kernel=False):
    """统一文本接口。result 是显示字符串，其余键说明用途及证据范围。"""
    if audit and op not in ("general","general-bt"):
        raise ValueError("--audit 用于 general 或 general-bt 的逐项复核")
    if minimal and op not in ("family-y","family-bt"):
        raise ValueError("--minimal 只在 family-y 或 family-bt 使用")
    if op in ("chain","chain-y","chain-bt"):
        if polynomial:
            raise ValueError("--polynomial 适用于 family 和 orbit 系列")
        from experimental.chain_route import report
        return report(op,text,compact=compact,at=at)
    if op in ("orbit","orbit-bt","orbit-y"):
        if at is not None:
            raise ValueError("--at 适用于 family 和 chain 系列")
        from experimental.branch_window import report
        return report(op,text,polynomial=polynomial)
    if op in ("family-y","family-bt"):
        from experimental.record_family import report
        return report(op,text,polynomial=polynomial,at=at,minimal=minimal)
    if polynomial or at is not None:
        raise ValueError("--polynomial 适用于 family 和 orbit 系列，--at 适用于 family 和 chain 系列")
    if op in ("pair-y","pair-bt"):
        from experimental.grade_pair import convert
        return convert(op,text)
    if op in ("compact-y","compact-bt"):
        from experimental.grade_gap import report
        return report(op,text)
    if op in ("trace-y","trace-bt"):
        from experimental.bridge_trace import report
        return report(op,text)
    if op in ("column-y","column-bt"):
        from experimental.closed_column import report
        return report(op,text,compact)
    if op in ("bell","bell-y","bell-bt"):
        from experimental.bell_family import report
        return report(op,text,compact)
    if op in ("cut-y","cut-bt"):
        from full.refined import report
        return report(op,text)
    if op in ("general","general-bt","no2","no2-bt","tree-y","tree-bt","open-y","open-bt","group-y","group-bt","serial","serial-bt","rising","rising-bt","four","four-bt","four-low","plateau","ridge-row","descending-row","copy-row","middle","packets","tip-row","fork-forest","tip-path","spine","fan-return","fork-tail","crest","crest-levels","early","fan","mix","nested","fork","one-list","fork-row","fusion","three","stack-fee","many","same-high","whole","pure","single-bare","flat","bare-profile","bare-row","shared-pocket","pocket","marks","relay","raw-branch","active","tag","gate","anchor","locate-bt","locate-y","root","stack","unstack","ledge","walk"):
        ans=coordinates.report(op,text,compact=compact)
        if audit:
            from experimental.outer_alternative import audit as crosscheck
            from experimental.grade_gap import parse_bt as read_packed
            from full.grades import decode as expand_table
            y=low.parse_y(ans["y"])
            b=expand_table(read_packed(ans["bt"]),check=True)
            ans["checks"]=crosscheck(y,b)
            ans["note"]="另核普通幂和、首锚回投、严格记录反写与两端次数分界。两种实现共用实头换算，逐项复核不代替全域等秩证明。"
        return ans
    if (use_kernel or heads) and (rows or candidate or op not in ("y","bt")):
        raise ValueError("--heads 单独用于 y 或 bt")
    if rows and op not in ("y", "bt"):
        raise ValueError("--rows 只用于 y 和 bt")
    if op in ("reduce-bt", "reduce-y"):
        return reduce_term(op[7:], text, candidate)
    if op == "direct":
        bt = low.parse_bt(text)
        closed = bt <= reverse_closed.BOUND
        if bt > reverse_multi.B_TOP:
            raise ValueError("超出直接编译段。")
        if not closed and not candidate:
            raise ValueError(
                "直接编译超出闭高度段。可以用 bt 命令，或加 --candidate 试验外名编译。"
            )
        compiler = (
            reverse_closed
            if closed
            else reverse_open
            if bt <= reverse_open.POST_BOUND
            else reverse_multi
        )
        raw = compiler.compile_bt(bt)
        result = normalize(raw)
        native_check(result, bt)
        if not calibrated.compatible(result,bt):
            raise Inconsistent("直接编译候选与高位分界冲突")
        if closed and result > reverse_closed.ENDPOINT:
            raise Inconsistent("原始词的标准代表超过闭高度上界")
        if not closed:
            method = method_for("bt", bt, True)
            if method_for("y", result, True) != method or method.forward(result) != bt:
                raise Inconsistent("外名编译器给出的词未能回到输入")
        return {
            "mode": op,
            "status": "从闭高度 BT 直接构造弱 ω-Y"
            if closed
            else "研究候选，从含外名的 BT 直接构造弱 ω-Y，已回读",
            "bt": low.show_bt(bt),
            "raw_y": low.show_y(raw),
            "result": low.show_y(result),
        }
    if op == "normalize-y":
        original = low.parse_y(text)
        y = normalize(original)
        if not wy.standard(y):
            raise Inconsistent("标准化结果未通过原生判定")
        return {
            "mode": op,
            "status": "弱 ω-Y 原生秩标准化",
            "y": low.show_y(original),
            "result": low.show_y(y),
        }
    if op in ("embed", "left"):
        y = low.parse_y(text)
        b = (emb.embed if op == "embed" else emb.left)(y)
        native_check(y, b)
        if op == "embed" and emb.inverse(b, check=False) != y:
            raise Inconsistent("嵌入的像上逆失败")
        return {
            "mode": op,
            "status": "全域保序嵌入" if op == "embed" else "全域嵌入的左极限",
            "y": low.show_y(y),
            "result": low.show_bt(b),
            "note": "结果只描述嵌入，通常有秩差。",
        }
    if op == "ceiling":
        b = low.parse_bt(text)
        y = emb.ceiling(b)
        exact = emb.embed(y, check=False) == b
        return {
            "mode": op,
            "status": "全域嵌入的最小覆盖词",
            "bt": low.show_bt(b),
            "in_image": exact,
            "result": low.show_y(y),
            "note": ("目标在嵌入像内。" if exact else "目标落在嵌入的空隙中。")
            + "这个检验不判定跨系统等秩。",
        }
    if op not in ("y", "bt"):
        raise ValueError("未知操作")
    term = low.parse_y(text) if op == "y" else low.parse_bt(text)
    if use_kernel:
        target,trace=kernel.describe(op=="bt",term)
        y,b=(term,target)if op=="y" else (target,term)
        mode=KERNEL
    elif heads:
        target,trace=strata.convert_heads(term,op=="bt")
        y,b=(term,target)if op=="y" else (target,term)
        mode=HEADS
    elif rows:
        y, b, keys = structures.pair(op, term, rows_only=True)
        mode = ROWS
    else:
        y, b, mode = pair(op, term, candidate=candidate, roundtrip=roundtrip)
    if mode in (HEADS,ROWS,KERNEL) and not calibrated.compatible(y,b):
        raise Inconsistent("候选没有通过高位分界校验")
    ans = {
        "mode": mode.key,
        "status": mode.label,
        "y": low.show_y(y),
        "bt": low.show_bt(b),
    }
    ans["result"] = ans["bt"] if op == "y" else ans["y"]
    if roundtrip:
        ans["roundtrip"] = True
    if mode == CALIBRATED:
        ans["steps"]=_derive(op=="bt",term)[1]
        ans["roundtrip"]=True
        ans["note"]="对角及复制点的标定依赖反射证明稿。区间内的一般输入仍有未解决的情形。"
    elif mode in (HEADS,KERNEL):
        ans["heads"]=trace
        ans["roundtrip"]=True
    elif mode in (STRUCTURE, ROWS):
        ans["routes"] = keys if rows else structures.pair(op, term)[2]
        if rows:
            u = structures.witness(b, keys)
            if u is not None:
                if normalize(u) != y:
                    raise Inconsistent("分量原始词整体归约结果不同")
                ans["raw_y"] = low.show_y(u)
        ans["roundtrip"] = True
        ans["note"] = (
            "本例两端标准且能往返。结构公式只处理部分项，完整序中的等秩性仍待证明。"
        )
    elif mode not in DERIVED:
        ans["note"] = (
            "已核对两端的标准性。等秩论证仍在复核，往返和有限支比较只作数值证据。"
        )
    if through is not None:
        if type(through) is not int or through < 0:
            raise ValueError("支号需为非负整数")
        ans["branches"] = list(branches(y, b, mode, through))
    return ans


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "op",
        choices=[
            "y",
            "bt",
            "chain","chain-y","chain-bt","orbit","orbit-bt","orbit-y","family-y","family-bt","pair-y","pair-bt","compact-y","compact-bt","trace-y","trace-bt","column-y","column-bt","bell","bell-y","bell-bt","general","general-bt","no2","no2-bt","tree-y","tree-bt","open-y","open-bt","group-y","group-bt","serial","serial-bt","rising","rising-bt","four","four-bt","four-low","plateau","ridge-row","descending-row","copy-row","middle","packets","tip-row","fork-forest","tip-path","spine","fan-return","fork-tail","crest","crest-levels","early","fan","mix","nested","fork","one-list","fork-row","fusion","three","stack-fee","many","same-high","whole","pure","single-bare","flat","bare-profile","bare-row","shared-pocket","pocket","marks","relay","raw-branch","active","tag","gate","anchor","root","stack","unstack","ledge","walk","locate-bt","locate-y","cut-bt","cut-y",
            "reduce-y",
            "reduce-bt",
            "direct",
            "normalize-y",
            "embed",
            "left",
            "ceiling",
        ],
        help="general 和 general-bt 直接换算任意标准输入，纸面证明稿待复核。pair-y、pair-bt 只保留次数是否相邻。family-y、family-bt 还输出同族参数和 BT 通式。orbit 从 M 的指定支号出发，orbit-y、orbit-bt 从给定项出发。每步如 B1/Y0。chain 读取连续 BT 支号或参数式，chain-y 和 chain-bt 反读整词整表，--compact --at=-1 只求末位。compact-y 和 compact-bt 以实际祖先格按次数间隙压缩，可反读 (2,2){n}。trace-y、trace-bt 另列逐层的相对词、祖先格与中间表。column-y 和 column-bt 用整数矩阵读取闭附高单列，参数式如 C[1/0@(0)/0]。bell 给出倍增族如 3,2,1/bt/2，bell-y 与 bell-bt 从整词或整表反读。大项请用 --compact。no2 和 no2-bt 专用三类附高直接读写不含 2 的词。tree-y 和 tree-bt 按分支读取不含 2 的词。open-y 和 open-bt 保留两层背景。group-y 和 group-bt 读取同列多次退父的两端。serial 和 serial-bt 使用至 1,4 的试验字母算法。rising 输入严格递增 Y 词，rising-bt 识别其候选像。four 使用 a,b,c 或 1,a,b,c，* 取本行末数上限，four-bt 反读四位词公式。输出注明证据。four-low 使用 a,b,c 或 1,a,b,c，末数 * 取不超过 b+1 的最大合法值。plateau 使用 单次数@正复制数/末数，* 取上端。ridge-row 使用 a,c 或 1,a,H,c，末数 * 取上端。descending-row 使用带起首 1 的完整词，末数 * 取上端。copy-row 使用 主串@复制数/末数，+ 和 * 取两端。middle 使用 主串@复制数/第二串/末父 或 主串@复制数/活动档/第二串/末父。packets 接受 d,外名列数,普通叶数，可在最后加 *。flat 用斜杠分开各行次数串，末星号取同胞极限。pocket 接受档号 d 或 d@支号。marks 接受 公共头@标叶档串/普通次数串，也可用 /b次数 表示末裸同胞。relay 接受 次数串@复制数/第二次数串，可用末尾 - 取负号版本。active 接受 次数串@复制数/活动次数，tag 接受 档号,标记数/次数串，gate 接受档号。anchor 接受弱降次数串，可接 @份数。stack 用斜杠分行，unstack 反读标准 Y。root 接受从 M 开始的原生支号串。walk 继续追踪返回以后的真实下降。locate-y 与 locate-bt 输出对角区间。cut-y 与 cut-bt 还按高点和静态表细分。y 和 bt 是输入方向，direct 直接构造原像，normalize-y 处理非标准词。reduce-y 与 reduce-bt 剥离可算的等级。另三项用于全域嵌入、左极限及最小覆盖。",
    )
    parser.add_argument(
        "term", help="以逗号分隔的 ω-Y 词，或网页一基父号的 BT 森林。空式用 ∅。"
    )
    route = parser.add_mutually_exclusive_group()
    route.add_argument("--kernel",action="store_true",help="递归化到自返实头并单独检查其余未决输入")
    route.add_argument("--heads", action="store_true", help="单独核算递归首段配对候选")
    parser.add_argument("--compact",action="store_true",help="用重复列简写输出 BT 式。bell 和 column 命令以可反读的参数式代替整个 BT 表")
    route.add_argument(
        "--rows",
        action="store_true",
        help="跳过连续初段的方法，按实地址和父式直接往返，可用时输出规范化前的原词",
    )
    route.add_argument(
        "--candidate",
        action="store_true",
        help="启用研究候选，至 1,4 为连续试验段，再高按可识别的结构处理",
    )
    parser.add_argument(
        "--roundtrip", action="store_true", help="把结果按相反方向再算一次"
    )
    parser.add_argument(
        "--branches", metavar="N", type=int, help="对极限项复算第 0 至 N 支"
    )
    parser.add_argument("--audit",action="store_true",help="用另一套 Y 外层运算、严格记录反写及两侧分界判据复核 general 和 general-bt")
    parser.add_argument("--minimal",action="store_true",help="与 family-y 或 family-bt 合用，在同一换名规则下只保留不得拆开的相邻次数")
    parser.add_argument("--polynomial",action="store_true",help="与 family 或 orbit 系列合用，求 Y 各数的二项式通式，长词的系数表可能很大")
    parser.add_argument("--at",metavar="X1,X2,...",help="在 family 系列中另给参数值，在 chain 系列中按零基下标取数字，以逗号分隔")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    opts = parser.parse_args(argv)
    if opts.compact and opts.op not in ("chain","chain-y","chain-bt","orbit","orbit-bt","orbit-y","family-y","family-bt","pair-y","pair-bt","compact-y","compact-bt","column-y","column-bt","bell","bell-y","bell-bt","general","general-bt","no2","no2-bt","tree-y","tree-bt","open-y","open-bt","group-y","group-bt","serial","serial-bt","rising","rising-bt","four","four-bt","four-low","plateau","ridge-row","descending-row","copy-row","middle","packets","tip-row","fork-forest","tip-path","spine","fan-return","fork-tail","crest","crest-levels","early","fan","mix","nested","fork","one-list","fork-row","fusion","three","stack-fee","many","same-high","whole","pure","single-bare","flat","bare-profile","bare-row","shared-pocket","pocket","marks","relay","raw-branch","active","tag","gate","anchor","root","stack","unstack","ledge","locate-bt","locate-y"):
        parser.error("--compact 只用于分界公式与定位命令")
    if opts.op not in ("y", "bt") and (
        opts.branches is not None
        or (opts.candidate and opts.op not in ("direct", "reduce-y", "reduce-bt"))
        or (opts.roundtrip and opts.op not in (
            "chain","chain-y","chain-bt","orbit","orbit-bt","orbit-y","family-y","family-bt","pair-y","pair-bt","compact-y","compact-bt","trace-y","trace-bt","column-y","column-bt","bell","bell-y","bell-bt","general","general-bt","no2","no2-bt","group-y","group-bt","tree-y","tree-bt","open-y",
            "open-bt","serial","serial-bt","rising","rising-bt"))
        or opts.rows or opts.heads or opts.kernel
    ):
        parser.error("取支选项只用于 y 或 bt，候选选项还可用于直接编译和等级分解")
    try:
        ans = compute(
            opts.op,
            opts.term, polynomial=opts.polynomial, at=opts.at, minimal=opts.minimal, audit=opts.audit,
            candidate=opts.candidate,
            roundtrip=opts.roundtrip,
            through=opts.branches,
            rows=opts.rows, heads=opts.heads, compact=opts.compact,use_kernel=opts.kernel,
        )
    except (ValueError, BudgetExceeded, RecursionError, ArithmeticError) as exc:
        parser.error(str(exc))
    if opts.json:
        try:
            output = json.dumps(ans, ensure_ascii=False, indent=2)
        except ValueError:
            from low.plain_y import _show_integer
            def bounded(v):
                if isinstance(v, dict):
                    return {k: bounded(t) for k, t in v.items()}
                if isinstance(v, (list, tuple)):
                    return [bounded(t) for t in v]
                return _show_integer(v) if type(v) is int and v.bit_length()>2000 else v
            output = json.dumps(bounded(ans), ensure_ascii=False, indent=2)
        print(output)
        return
    print(ans["status"])
    if "notation" in ans:
        print(ans["notation"])
    if "raw_y" in ans:
        print("标准化前", ans["raw_y"])
    for a in ans.get("basis", ()):
        print("基点", a["y"], "↔", a["bt"], "(" + a["method"] + ")")
    for u in ans.get("missing", ()):
        print("未定基点", u["source"], u["reason"])
    print(ans["result"])
    if ans.get("roundtrip"):
        print("往返复算一致")
    if ans.get("note"):
        print(ans["note"])
    for row in ans.get("branches", ()):
        if row["bt"] is None:
            print(f"Y[{row['index']}]  {row['y']}  未决。{row['reason']}")
            continue
        cmp = "=" if row["exact"] else "<"
        print(
            f"Y[{row['index']}]  {row['y']}  →  {row['bt']}  {cmp}  B[{row['least_cover']}]"
        )


if __name__ == "__main__":
    main()
