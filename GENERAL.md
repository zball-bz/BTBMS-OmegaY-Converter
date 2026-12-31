# 通用双向换算与分篇复核索引

设 \(M=(0)(1^{(2,2)(3)})\)。输入为无提取弱岩浆 ω-Y 标准词，或严格小于 \(M\) 的 BTBMS 标准表。要配对的是**在整个标准序中，严格前段的序型相同**的两项。这里没有采用同下标真支相等作为定义。

[论文主稿](PROOF.md)给出这一范围内的有限语法算法、互逆、终止和严格保序的逐步论证。以两侧已有良序性和原生操作的性质为基础。证明稿仍待独立复核，未作 Lean 形式化。主稿中每章的进一步引理及程序均用相对链接指出。理解算法可以先看主稿第 1.3 节的完整例子。

## 1. 最短复算路径

Python 3.10 或以上，只需标准库。展开研究包后在本目录用 `python3 convert.py`。单文件版把它换成 `python3 BTBMS-omegaY.pyz`。

~~~bash
python3 convert.py general '1,4,5,2,6,9,17,13,5,16,26,61,54,82,93' --json
python3 convert.py general-bt '(0)(1^(2,2)(2,1),1^(2))(2^(3,2))' --json
python3 convert.py general '1,4,6,7,8'
python3 convert.py general-bt '(0)(1^(2,2)(2,1),1^(2,2)(2))(2^(3,3)(3,1),2^(3,3),2^(3,2,2))'
~~~

前两条是同一项。输出的 `roundtrip` 表示本次往返已通过；`exact` 在这两个命令中保持 false，`proof_status` 为 draft，表示证据状态。用于机器传递时读 `bt` 或 `y`。在这两个通用命令中，`--compact` 的重复计数只供阅读。自然数支号从 0 开始，BT 圆括号用一基，内部代码用零基。非标准 Y 可先 `normalize-y`。

~~~python
from experimental.graded_letters import predict, invert
from low.native_bt import parse_bt, show_bt

y = (1, 4, 6, 7, 8)
b = predict(y)
assert invert(b) == y
print(show_bt(b))
u = parse_bt("(0)(1^(2,2)(2,1),1^(2))(2^(3,2))")
assert predict(invert(u)) == u
~~~

### 对指定的一项另作核查

`general` 和 `general-bt` 都可以加 `--audit`。正向把主稿第 3 节的普通运算改为在 2、3 的位置直接分解。反向把首字母直接投回，另用[只按严格记录补接](experimental/graded_record_write.md)的程序，最后再一次取值。还从原 Y 的实事件和从 BT 的实际收费路径分别取得[不能同时改名的位置](experimental/grade_gap_paths.md)。二者共用的内部实头转换不在这些替换中。

~~~bash
python3 convert.py general '1,5,24' --audit --json
python3 convert.py general-bt '(0)(1^(2,2)(2,1),1^(2))(2^(3,2))' --audit --json
~~~

在 JSON 的 `checks` 中，`records` 是 Y 严格记录的次数（补 0、1），`amounts` 是 BT 的实际正级，`barriers` 是不能同时拉开的次数分界。`record_heads` 为这次单独重写的自返头数，`record_positions` 为相应各头位置数合计。`--audit` 更费时间，仍不能用有限项验证代替全称命题的证明。可参照[证据范围](STATUS.md)、[第 3 节外层复核](experimental/OUTER_REVIEW.md)和[外层实现](experimental/outer_alternative.md)。

### 任意高次数及多层真支

* [二格重标](experimental/grade_pair.md)只在一个代表上实际运行全域程序。`pair-bt` 可反读 `(z,z){d}` 的短写，`pair-y` 反向输出同样语法。另有[整张祖先表](experimental/grade_gap.md)上的 `compact-y`、`compact-bt` 用于交叉核对。前一对一定重新生成所有非记录格，后一对分别用差 2 和差 4。
* [共同代表](experimental/record_family.md)从任一输入求出整族。`family-y`、`family-bt` 默认给全部 BT 级和真实父号通式。`--at 2,3` 在二参数时再验另一对，`--polynomial` 计算 Y 的全部二项式系数。这两项可以一起用。长词的完整多项式可能很长。
* [连续 BT 取支](experimental/branch_chain.md)覆盖 \(M[d]\) 再取不超过 \(d\) 次原生支，后续每个支号可独立为任意自然数。若再取一支，末纯价降为零，公式接入[裸端与普通森林](experimental/branch_tail.md)。`chain` 从支号、`chain-y` 从整词、`chain-bt` 从整表求同一对。`--compact` 只展开指定的 Y 数字并检验参数，`--at 0,5,-1` 给零基位置 0、5、末位。可反读 `P[3^1,2^1;1]`、`K[3;2]/B3` 和 `J[3;2](0)(1)` 等参数式，详见[输入语法](experimental/branch_chain.md) §9。
* [混合路径的统一公式](experimental/branch_window.md)适用于任意实项。`orbit '8/B1/Y0'` 代表 \(M[8]\) 起先在 BT 侧取第 1 支，再在 Y 侧取第 0 支。改为 `orbit-bt` 或 `orbit-y` 就从斜线前的具体项出发。每步均配对，不假设两端基本列同号。加 `--polynomial` 给末词的通式。`--json` 给每一步的实表和词。

~~~python
from experimental.branch_chain import Chain
from experimental.grade_gap import parse_bt
from experimental.record_family import Family
from experimental.branch_window import branches, least

line = Chain.path(8, 1, 1, 1, 1, 1, 1, 1, 1)
assert line.size == 2049 and line.y()[-1] == line.digit(line.size - 1)
f, x = Family.from_bt(parse_bt("(0)(1^(2,2){7},1^(2,2){3})"))
assert x == (0, 2) and f.polynomial()(x) == f.y(x)
d, thresholds, trace = least(branches("B0/B0/B0"))
assert d == 4
~~~

`family-y` 和 `family-bt` 加 `--minimal` 时，两边分别从[实际标记](experimental/grade_gap_marks.md)与[高档以后的路径](experimental/grade_gap_paths.md)求出最少共同代表。这个“最少”以两侧使用同一保序次数改名为前提。每一侧各自使用不同的改名时另有[两类实级的公式](experimental/grade_gap_colours.md)。允许在 BT 改变槽数时，[从一份密形状出发的算法](experimental/bt_conjugate.md)还可一次求出原型。

### 怎么看中间表

`trace-y`、`trace-bt` 对应原来的两种方向。两者调用相同的通用算法，再记录实际经过的 ε 码及自返实头。JSON 的 `epsilon_terms` 给出相对强词和双裸块列。`self_returns` 是实际进入的自返请求，其中每一张 `stages` 都记录主稿 (4.1) 的 \(B_0,B_1,U,T\)，按正逆两次核对。标号 `B0` 指自返实头在 BT 的退冠形，在一项有多次递归或多根时，未必是整项。各地址中的数字按前置 1、2 后的零基位置读。输出表中的父号依社区写法从 1 起。

~~~bash
python3 convert.py trace-y '1,3,10,11,2,5,15,24,51' --json
python3 convert.py trace-bt '(0)(1^(2,2),1^(2),1)'
~~~

### 大项的参数式

[任意多笔闭件](experimental/closed_column.md)能直接计算数字和反读。写法为 `C[次数/次数@独立森林/…]`。可使用任意已经配对的较小普通森林，纯件和普通有限数不用递归。若要求展开式，直接使用 `column-y` 且不加 `--compact`。

[两端真支的短写](experimental/bell_family.md)用非增正整数串，不限长度。由 Y 或 BT 输入确定同一份参数，末档为 `base`、`top`、`bt/支号` 或 `y/支号`。例如

~~~bash
python3 convert.py bell '2/bt/0'
python3 convert.py bell-y '1,4,5,2,6,11,4,10,17,25,29,9,25,42,60,73,106,139,153' --compact
python3 convert.py bell-bt 'Bell[2]/bt/0'
~~~

上述两类短写的 `roundtrip` 在公式模式中只表示参数式和整词的复算，不声称已生成很大的整表。通用版仍用普通的完整输入，两端都直接生成其每一列。

### 不含 2 的原词有一条更短的双向路线

[三类附高](experimental/high_slice.md)直接从原词算，内部价格只用两个整数表示。可有任意多处分叉、换父及重复。反向只识别这批词的像。它与通用版各自实现了实际的移位和读账。两条命令用的是同一项。

~~~bash
python3 convert.py no2 '1,3,4,7,9,7' --json
python3 convert.py no2-bt '(0)(1^(2,1),1)(2^(3,1))(3^(4,3),3)(4^(5,1),3^(5))' --json
~~~

## 2. 按什么顺序读

1. **先除去普通序数运算。** 读独立根和 \(\omega\) 幂，递归到 ε 叶。Y 的 ε 叶取[相对强词](experimental/strong_crown.md)。在两侧读[双裸字母](full/double_code.md)。在实头上执行[升层](full/template_self.md)。只有升一层恰好原样返回的实头才需要新的配对。每个实头只用有限多个普通 ε 名，将它们按次序暂编成 \(0,\ldots,k-1\)。
2. **从 Y 读出中间表。** 把地址相同低位的实际发出者按底祖先链登记。若一组由 \(H=I(q,t)\) 发出，它在自己的低位可以带一笔次数 \(t-1\) 的高度。先留 \(t-1\) 个双宿主列，后面写本次真正使用的私段，饱和时写到 \([z,q]\)。一枚高位后还有其它要求时，完整的这一层按 \(L_t=[z,z]^t\) 收取。最后一枚未付满的高位要带走**剩余的每个真实父**及各自付款。一个低位被反复用到时，退出的一笔可向紧邻的发出者借价。见[真实事件](experimental/graded_events.md)和[分档算法 §§3–4](experimental/graded_letters.md)。
3. **从 BT 得到同类表。** [实际列算法](experimental/graded_static.py)只读当前的 BT 真实父号和高度。先按实际槽的累计判断第一个未满位置，在父列先办最高档。再从子树回到父根，每处一次性收本地累计词及虚拟纯界，按**全词**降序开出保护段，最后处理一裸低接。倒过来先撤低接，在各根按全词升序收回，再撤最高档。公式见[主稿 §§6–7](experimental/graded_letters.md)。早期原型的全局轮次和临时 Y 行表留作独立比较。
4. **从中间表写目标。** 由 Y 写 BT 时，按相反次序收回上述临时列。由 BT 写 Y 时，对所有同父段按真实地址递增枚举。若剩余首件 \(h=L_bT\)，当前的最高可用次从 \(b+[T\ne\varnothing]\) 开始，再用位置本身的上限截住。依次试低位及各个 \(L_j\)，直到恰付或读到末行结余。到一个新父 \(q\) 后选定地址 \(a\)，较早格 \(i<q\) 都按[有限截断](full/address_cut.md)写 \(\operatorname{cut}_i(A_q(i),a)\)。费用内部再用同一办法。所需早号、同胞顺序和普通 ε 名在各自层内处理。
5. **还原外层。** 把临时下标换成较小 ε 叶的对应，合回双裸码、普通和与幂。最后跑一次对侧的实际算法。入口在 [graded_letters.py](experimental/graded_letters.py) 的 `predict` 和 `invert`。

完整证明的次序见[主稿](PROOF.md)第 4 至 11 节，边界和算法的对照见[逐笔公式](experimental/graded_letters.md)。从字母还原到标准序的充分条件由[自返归约](full/template_self.md)说明。主稿只用其中的充分性及明确的反算法。

### 复核时要单独查的条件

* BT 从[原生同出口](experimental/physical_kernel.md)开始。[本根清单与顺序](experimental/physical_order.md)给出两向清单的有限性、直接门的顺序和投影界。[固定性](experimental/physical_fixed.md) §9、[纯价上界](experimental/physical_pure.md)及[一裸](experimental/graded_one.md)、[两裸](experimental/graded_two.md)分别处理已办档和边界。
* [物理判据](experimental/physical_calibration.md)解释为什么能在移位阶段完全省去 Y 行。[逐父分配](experimental/graded_preledger.md)把实列读成实际收费行，[低接](experimental/graded_turn.md)分离私发出、共享、低次和提前换父。[装配条件](experimental/graded_admission.md)列出由此反装真实 Y 所需的 A 至 F。
* Y 从[真地址行](experimental/graded_letters_rows.md)到[发出和首子](experimental/graded_launch.md)及[第一子投影](experimental/graded_projection.md)。[原生复制和截点](experimental/graded_copycut.md)与[第一个失败](experimental/graded_first_failure.md)分别研究必要和充分的高位返回上界。另有[带末款比较](experimental/graded_tag_order.md)及[首次使用一枚叶](experimental/graded_last_atom.md)。
* 实头的递归用[压缩后的本侧良序](experimental/graded_descent.md)。[首次出口](experimental/graded_support.md)检查内部头对总头的上界，[末位引理](experimental/graded_switch.md)处理两裸列与新弱名的切换。[末位量](experimental/graded_tail.md)追踪差三与最终的普通叶。
* 在[同额路径](experimental/physical_weak_exit.md)上，[正向整棵界](experimental/physical_exits.md)和[从 Y 反查](experimental/graded_old_limit.md)都检验了原实行与晚名。反向用[先撤保护](experimental/physical_inverse.md)、[再撤最高档](experimental/physical_top_inverse.md)。另有[一层的首次投影](experimental/physical_projection.md)、[非公用保留区](experimental/physical_passive.md)、[较高纯价起点](experimental/physical_block.md)。
* 经过低接时，[由真 Y 到未低接表](experimental/graded_low_surface.md)和[最初两行](experimental/graded_small_surface.md)考察输入资格。[由未低接表到真实行](experimental/graded_old_bridge.md)及[保护截点的传递](experimental/graded_surface_cut.md)考察反向装配以后的上界。
* [两侧同时归纳](experimental/graded_joint.md)给出了足以使用对侧严格初段的条件。主稿 §§11.4–11.5 只在保留对照头全部旧名字的同一表上判断候选，另见[严格号](experimental/graded_provisional.md)、[真实请求的下降](experimental/graded_call_order.md)和[省掉旧名的反例](experimental/graded_provisional_cases.md)。

另有[原生 BT 逐字判定](low/stream_bt.md)及[跨侧的正、负输入](experimental/bridge_audit.md)。两份前缀程序验证的范围包括未通过外根的候选和含多个独立根的真表。精确的纸面结论仍须按主稿和分篇逐项审核。

## 3. 三组独立的高位检验

| 目的 | 例子或范围 | 依据 |
|---|---|---|
| 不用一般算法推导一族高位项 | 任意多次转回早父，允许换父后次数上升 | [公式](full/return_rows.md)、[正向](full/return_upper.md)、[反向](full/return_lower.md) |
| 检查多次改变旧行、末次为零的旧号 | `1,6,41,309,2505,21441,21442` | [早号复用](experimental/slice_tip.md)、[本号与紧邻延长](experimental/indexed_tip.md) |
| 用底树另行计算，不做分档移位 | 不含 2 的词或满足额外条件的相对头 | [分支计算](experimental/branching.md)、[真支检查](experimental/positive_branches.md) |

在有纸面覆盖时可另用 `y`、`bt`。这条路线在超出已解域时会明确给出未覆盖信息。`locate-y`、`cut-y` 以及反向的两个命令可给出由既有推导得到的分界。

## 4. 如何找真反例

五类局部错误已在[回归测试](test_general.py)固定。

* 在 `(0)(1^(2,2))(2,2,2)(1^(4,1),1,1)(4^(5,1),4,1)` 及其删末列前缀处，早期的移位会把同形真实末列也删去。现行移位只撤末路的最低强制项，并在同一处按实际列补回。两项还原的 Y 词相差最后一枚 38。
* 相对头 `4,10,33,31,106,181,192` 曾被误读成 `4,10,33,31,52,63`。判断共用一件费用时，现在同时要求去掉 \(\Delta\) 前缀的余体不超过该档本位开界。整个价格在较高总界以下仍不足够。

* [旧低位重用](experimental/graded_hidden.md)曾在 87 和 90 个原子的两个真标准表上失败，现已缩到 38、36 个原子。早期试读版修正为同时记录实际累计 \(P\) 及从已列出地址重算的累计 \(C\)，重开正次 \(t\) 必须有 \(P<C\oplus L_t\)。四个实例均通过反读和标准性。

* [换栈时保留旧价](experimental/graded_frozen.md)解决了 39、74 个原子的两个真标准输入。后一例的 Y 比前一例多一段 \(710,1143,2898,9795\)。[两种重复方式](experimental/graded_repeat.py)还检查了固定旧父和另换新父，二者从第三次起分离。

* [真假换父](experimental/graded_turn.md)的 20 原子实例能直接区分末两槽相同的两种接续。最新版在 BT 侧只检查第一个非早件及其余串。原型的对应修正是只登记真实走过的换父事件。

另一组反例针对检查器本身。若将高于两裸的全部路径改成只经过严格超额的付款，[多次连续吸收](experimental/PHY_LATE.md)会跳过晚名。再添一个先行同胞，[一族坏表](experimental/PHY_TRAP.md)只差一处整棵比较就能蒙混过关。命令 `python3 -B -m experimental.phy_trap` 同时检查真正通过的邻表和应当拒绝的坏表。

反例检查次序可用输入标准性、内部表双向复原、输出标准性、严格先后、独立纸面端点、真支相对位置。特别检查同一前缀下的高位、附高内指回早父、相同列重复、真前缀与同形强制回复。大项的中间表可能远大于终项；显式行或 Python 递归栈超限时，没有完成该次判定。

## 5. 复算命令

~~~bash
python3 -B -m unittest discover
python3 -B -m experimental.graded_letters_checks examples
python3 -B -m experimental.graded_turn 6 6 3
python3 -B -m experimental.graded_static_checks 2 880 971 0 90
python3 -B -m experimental.physical_direct b 2 880 971 0 90
python3 -B -m experimental.physical_exits b 2 880 971 0 90
python3 -B -m experimental.physical_passive y 10 605 5351
python3 -B -m experimental.physical_top_width y 12 750 1432
python3 -B -m experimental.high_slice_checks all 4 10 100 62 1
python3 -B -m experimental.graded_preledger 2 880 971 0 90
python3 -B -m experimental.domain_checks clash 6
python3 -B -m experimental.domain_checks bt 1 7 1 1
python3 -B -m experimental.domain_checks bt 2 5 0 1
python3 -B -m experimental.domain_checks bt 3 4 1 1
python3 -B -m experimental.domain_checks cross 860 245 4 4 130 0
python3 -B -m experimental.domain_checks cross 940 186 6 4 115 1
~~~

[枚举器](experimental/domain_checks.py)在标准 BT 前缀上每次只添一个紧凑原子。逐一尝试新列、同列新槽、或末路任一附高中的下一个原子。用首父范围和同父非增剪枝，逐次验证原生标准性。只取一个外根。上面三行 `bt` 的起点依次为 \((0)(1^{(2,2)(2)})\)、\((0)(1^{(2,2)(2,2)})\)、\((0)(1^{(2,2)(2,2)(2,2)(2)})\)，分别最多再添 7、5、4 个原子。得到 209,752、3,522、1,322 个单根标准表，检验了反读 Y 的标准性、严格先后及写回原 BT。第一个域只加至多 6 个原子时有 38,438 项。不同枚举域可以重叠。

两行 `cross` 保留 BT 不超过 130、115 个原子的样本，各 716、639 个，和换父或逐次降行的独立公式逐字一致。被尺寸上限排除的分别为 144、301 个。测试时曾有 53 次在每项 8 秒的限制下未完成。优化同父格覆盖、相对计价和相同栈的重复查询后，在放宽试验时限的复算中，这两组保留输入均已完成。这里的尺寸和时限是抽样条件，算法未使用这两个上限。
