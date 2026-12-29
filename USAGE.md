# BTBMS 与弱 ω-Y 的双向换算

研究对象是无抽取、弱岩浆规则下的标准 ω-Y 和严格小于 \(M=(0)(1^{(2,2)(3)})\) 的标准 BTBMS。两件输入对应，指它们在各自**整个**标准序中的严格前段序型相同。

[完成范围、证明依赖与已修正的反例](STATUS.md)汇总了程序能力以及需要独立核对的位置。

**通用入口是 `general`、`general-bt`。** 这套算法对任意标准输入按有限的实际父号和地址递归，没有预设次数、层数或词长上限。[完整论文](PROOF.md)给出互逆、严格保序和终止的纸面证明稿，未经过独立审定或 Lean 形式化。数学推导与代码仍应复核。正文后面给出两侧真支的显式对应、几类压缩算法和实际反例。熟悉术语或查具体实现时，可直接用[算法和复核索引](GENERAL.md)。

~~~bash
python3 convert.py general '1,4,5,2,6,9,17,13,5,16,26,61,54,82,93' --json
python3 convert.py general-bt '(0)(1^(2,2)(2,1),1^(2))(2^(3,2))' --json
python3 convert.py trace-y '1,3,10,11,2,5,15,24,51'
python3 convert.py trace-bt '(0)(1^(2,2),1^(2),1)'
~~~

通用命令每次实查两个端点各自的标准性及字面往返。给 `general` 或 `general-bt` 加 `--audit`，还会用[另一套 Y 外层](experimental/outer_alternative.md)拆普通幂和、反投首锚，并在末低位只按记录复写；另外分别从 Y 事件和 BT 物理路径核查次数分界。这些方法共用实头换算。`trace-y` 与 `trace-bt` 另显示相对强词、升层字母、每个自返调用中的祖先格与各次物理表。单文件版把 `python3 convert.py` 换成 `python3 BTBMS-omegaY.pyz` 即可。结构化输出中 `roundtrip` 说明本次往返是否相同，`proof_status: draft` 表示论文的审定状态。为与较早逐族立证的路径保持区分，通用命令现仍给 `exact: false`。这是软件中的证据分类，程序输出一项具体的对应，没有给出近似名次。

**用有限表独立复算短词。** 研究包中另有[任意数位、长度至多四的严格保序证书](experimental/record_edges.md)。用 `python3 -B -m experimental.record_short y '1,5,24'` 或 `python3 -B -m experimental.record_short bt '(0)(1^(2,2){2}(2,1),1^(2,2){2},1)(2^(3,3){2}(3,1),2^(3,3){2},1)'` 读两端。短表的反向只在其像上有效。单文件程序不内置这份数据，可用 `pair-y`、`pair-bt` 或通用命令。

**不展开重复的双宿主。** `pair-y`、`pair-bt` 可用于任意标准输入。只保留次数是否相邻，求出一个小代表的配对，再在所有层上还原。输入和输出都可以用 `(z,z){d}` 表示附高开头的连续 \(d\) 枚双宿主。父号包括这些真实的占位列。`family-y`、`family-bt` 还能从任一端给出整族的 BT 通式及独立的非负整数参数。加 `--minimal` 按[标记判据](experimental/grade_minimal.md)求同一改名规则的最少代表。加 `--polynomial` 求全部 Y 数字的二项式通式，加 `--at` 可直接取另一组参数。见[二格算法](experimental/grade_pair.md)、[共同参数与数位多项式](experimental/record_family.md)。

~~~bash
python3 convert.py pair-y '1,1000002,2000004,2000004'
python3 convert.py pair-bt '(0)(1^(2,2){1000000}(2,1),1^(2))(2^(3,2))'
python3 convert.py family-bt '(0)(1^(2,2){7}(2,1),1^(2))(2^(3,2))' --polynomial
python3 convert.py family-bt '(0)(1^(2,2){7},1^(2,2){3})' --at 12,13
~~~

**从极限向下。** `chain` 给出[连续 BT 真支](experimental/branch_chain.md)和[降到裸端后的两侧真支](experimental/branch_tail.md)。例如从 \(M[128]\) 再连续取 128 次第 1 支，Y 长度为 \(2^{131}+1\)。`--compact --at=-1` 直接求末位，省掉前面全部数字。`orbit` 则允许每一步重新选择在哪个系统取支，见[有限深度的整体平移](experimental/branch_window.md)。

~~~bash
python3 convert.py chain 'M[2][1][1]'
python3 convert.py chain-bt '(0)(1^(2,2){2}(2,1^(5,5)(5,1)))'
python3 convert.py chain '128/1*128' --compact --at=-1
python3 convert.py chain 'K[3;2]/Y3'
python3 convert.py orbit '1000000/B1/Y0' --polynomial
~~~

**其它长表与大次数。** [单个非空外列中的独立闭件](experimental/closed_column.md)可以用整数矩阵与普通森林逐笔换算。另一批[倍增表](experimental/bell_family.md)的外列数可达 \(5\cdot2^{d-1}\)，允许直接反读参数、计算任一真支和按位置取列。两种短写都可以反读。

~~~bash
python3 convert.py column-bt 'C[3@(0)(1)/2/1@(0)(1,1)/0]'
python3 convert.py column-y '1,6,7,2,8,11,12,10,16,42,67,68,70,66,180' --compact
python3 convert.py bell '3,2,1/bt/2' --compact
python3 convert.py bell-bt 'Bell[3,2,1]/bt/2'
~~~

**证明与检验的范围。** 只想复算全域算法，按上述四个通用命令及论文阅读即可。其余目录还保留了研究过程中的早期猜测、被推翻的公式和专门的独立算法。后文的主命令 `y`、`bt` 指较早按族证明的部分算法，单独使用时遇到未覆盖的输入会报出。全域推导不以这些猜测为前提。

**不含 2 的整批原词。** 新的[短算法](experimental/high_slice.md)直接用整数对做双向换算，不限制首数后的档次、长度或分叉。用 `no2`、`no2-bt` 与通用版交叉计算。

**早期分段法的连续区间。** 从空项一直到
\[
            (1,3,8,9,2,5,13,21,25)
            \quad\longleftrightarrow\quad (0)(1^{(2,2)})
\]
之间的每个标准输入都有双向算法。见[这一段的构造与依赖](experimental/delta_letters.md)，特别要复核[开价内部的移动](experimental/delta_letters_order.md)。上端就是 \(M[0]\)。

**更高处。** [四位表](full/four.md)给出全部合法 \(1,a,b,c\) 的两向公式，\(a\) 没有上限。除短词外，还有[任意长的常前段](experimental/constant_path.md)、[同根多列和较高附高](experimental/latest_sections.md)、[短词之后的高位组合](PARTS.md)以及[各对角区间](RESULTS.md)。[程序分区](full/calibrated.md)说明怎样把规则叠加。较早的猜测、试验和反例也保留在这里。

**任意多次换父。** [新公式](full/return_rows.md)给同一个末列在多个早号上各写一串独立费用。早号可不相邻，换父后可以再次升高次数。另有[常前段后改变末列](experimental/terminal_transfer.md)、[紧邻末数](experimental/tip_same.md)及[逐次下降到零](experimental/indexed_tip.md)的条件性反向。

另有[严格递增词的统一候选](experimental/positive_triangle.md)，允许多次改变旧格。专用命令 `rising` 和 `rising-bt` 只作试算。文中列出了由真实取支检出的旧式反例及修订，避免从往返成功直接推断等秩。

## 快速选用

| 输入形状 | 公式与程序 |
|---|---|
| 全部目标域 | [全域证明稿](PROOF.md)，`general`、`general-bt` |
| 任意大的双宿主次数 | [二格代表法](experimental/grade_pair.md)，`pair-y`、`pair-bt` |
| 参数和多项式 | [两侧共同分族](experimental/record_family.md)，`family-y`、`family-bt` |
| 从端点取一串支号，允许按位置求数 | [直接解码](experimental/branch_chain.md)，`chain`、`chain-y`、`chain-bt` |
| 逐步切换 B、Y 取真支 | [混合路径](experimental/branch_window.md)，`orbit`、`orbit-y`、`orbit-bt` |
| 逐步显示同一算法 | [调用记录](experimental/bridge_trace.py)，`trace-y`、`trace-bt` |
| 空根后一个非空列，各费用无外部父 | [闭件公式](experimental/closed_column.md)，`column-y`、`column-bt` |
| 任意非增正次数串的倍增族及正反向真支 | [参数式](experimental/bell_family.md)，`bell`、`bell-y`、`bell-bt` |
| 单列多次退到早父 | [多父组](full/return_rows.md)，`group-y`、`group-bt` 或主命令 |
| 用另一算法复核分叉和低层背景 | [底树版](experimental/branching.md)，`tree-y`、`tree-bt` 及 `open-y`、`open-bt` |
| [当前覆盖的连续初段](experimental/delta_letters.md)及其在更高前缀后的应用 | 主命令 `y`、`bt`，以及[组合规则](full/calibrated.md) |
| 不同次数的同根列，各有自己的高度材料和同层弱区 | [混合次数](experimental/mixed_roots.md)和[末裸列](experimental/root_stairs.md)，单档可用 `packets` |
| 同一外名在高度内再次出现 | [内层旧名根](experimental/deep_heads.md)、[第二层对角](experimental/second_diagonal.md)及[区间](full/second_intervals.md) |
| 全部三位标准词，及这些母项在 Y 侧的一步展开 | [完整三位表](experimental/three.md)，`three a,b` |
| 全部四位词 `1,a,b,c` | [全部分段](full/four.md)，`four a,b,c`、`four-bt`，也可用主命令 |
| 每列在前一列后附一个正格 | [常前段和多次换根](experimental/header_lower.md)，直接用 `y` 或 `bt` |
| 全部严格递增词的候选 | [补余、截断、投影](experimental/positive_triangle.md)，`rising` 和 `rising-bt` |
| 四位词 `1,a,a+1,c` 的全部合法末数 | [六段公式](experimental/tip_row.md)，`tip-row a,c` |
| 同一高点后重复任意多个 `a+1` | [重复列](experimental/repeated_tip.md)，直接用 `y` 或 `bt` |
| 同一主点上重新分叉，或在新主点逐次降档 | [重复开组](experimental/fork_forest.md)及[主线](experimental/spine.md)，`fork-forest`、`spine` |
| 使用更早的多对地址 | [地址读法](experimental/fan.md)、[回落](experimental/fan_return.md)和[向前组回落](experimental/fan_drop.md)，`fan`、`fan-return` |
| 总极限的一切真支及对应高点后的闭材料 | [任意纯高行](experimental/pure_rows.md)及[多层材料](experimental/m_payload.md)，`pure`、`whole` |

## 直接使用

在本目录运行 Python 3.10 或以上版本。仅需标准库。BT 输入用一基父号，空列写作 `(0)`，空项可用 ∅。Y 输入用逗号分隔，必要时先运行 `normalize-y`。取支下标从 0 开始。

~~~bash
python3 convert.py y '1,4,17,18,2,6,23,40' --roundtrip
python3 convert.py bt '(0)(1^(2,2)(2,2))(2^(3,3)(3,2),2^(3,3),2)' --roundtrip
python3 convert.py bt '(0)(1^(2,2)(2,2))' --branches 3 --roundtrip
python3 convert.py four '4,11,13'
python3 convert.py four-bt '(0)(1^(2,2)(2,2),1)(2^(3,3)(3,3),1)'
python3 convert.py y '1,4,16,66,154' --roundtrip
python3 convert.py locate-y '1,4,6,7,8'
python3 convert.py cut-y '1,4,6,7,8' --json
python3 convert.py rising '1,3,8,18,38' --json
python3 convert.py normalize-y '1,2,6,10'
~~~

前两次输出应相互复原。第三次给出 \(M[1]\) 的对应和 Y 端头三次正取支。当前的[完整纯高行公式](experimental/pure_rows.md)给出
\[
       (0)(1^{(2,2)(2,2)})\quad\longleftrightarrow\quad
                  (1,4,17,18,2,6,23,38,43).
\]
左端任意多列、每列任意多笔弱降纯高向紧前号付款，同样有显式解。再对右端取[任意第一层真支](experimental/m_multi.md)也能准确换算。两个系统中取相同支号可能取到不同的秩。

## 高位例子

| 标准 ω-Y | BTBMS | 推导 |
|---|---|---|
| `1,4,11,13` | `(0)(1^(2,2)(2,1),1^(2,2),1)(2^(3,3)(3,1),2^(3,2),2)(3^(4,4)(4,1),1)` | [末两位的激活](experimental/paid_four.md) |
| `1,4,17,60` | `(0)(1^(2,2)(2,2))(2^(3,3)(3,2),2^(3,3),2)(3^(4,4)(4,2),2)` | [四位全表](full/four.md) |
| `1,3,4,2,5,8,10,4,9,14,17,8,17,26,31` | `(0)(1^(2,1))(1,1,1)(3^(4,3))` | [外片转换](experimental/outer.md) |
| `1,4,5,2,6,9,11,4,10,15,18,9,25,40,46,23` | `(0)(1^(2,2)(2,1))(1^(3,3),1)` | [混合根表后的对角列](experimental/root_diagonal.md) |
| `1,4,17,18,2,6,23,38,40,45,59` | `(0)(1^(2,2)(2,1^(4,4)(4,1))(4^(5,5)(5,1),4^(5,5),4))` | [第二层收费](experimental/second_diagonal.md) |
| `1,3,4,2,5,8,10,4,9,14,17,8,16` | `(0)(1^(2,1))(1,1,1)(3,3,3,3)` | [连续初段](experimental/frame.md) |
| `1,3,6` | `(0)(1^(2,1),1)(2^(3,1),2)` | [同一外名](experimental/low_fork.md) |
| `1,3,8,9,2,5,13,21,25` | `(0)(1^(2,2))` | [零档](experimental/m_zero.md) |
| `1,4` | `(0)(1^(2,2)(2))` | [对角首点](experimental/seed_spectrum.md) |
| `1,4,2,6,4,10,8` | `(0)(1^(2,2)(2))(1,1,1)` | [孤立高叶与全零段](experimental/marked_zero.md) |
| `1,4,3,11,10` | `(0)(1^(2,2)(2))(1^(3,3),1^(3))` | [带标对角](experimental/marked_choice.md) |
| `1,4,4` | `(0)(1^(2,2)(2))(1^(3,3)(3))` | [任意多个同值](experimental/dormant_lower.md) |
| `1,4,5` | `(0)(1^(2,2)(2))(2)` | [重复串上确界](experimental/dormant.md) |
| `1,4,5,2,6,9` | `(0)(1^(2,2)(2)(2))` | [闭材料第一枚](experimental/active_zero.md) |
| `1,4,5,2,6,9,11` | `(0)(1^(2,2)(2,1))` | [单笔外名](experimental/pocket_lower.md) |
| `1,4,5,2,6,9,16,31` | `(0)(1^(2,2)(2,1),1,1,1)` | [末裸](experimental/zero_relay.md) |
| `1,4,5,2,6,9,20` | `(0)(1^(2,2)(2,1),1^(2,2))(2^(3,3)(3,1),2^(3,3)(3))` | [原始支](experimental/v_pair_branches.md) |
| `1,4,5,2,6,10` | `(0)(1^(2,2)(2,1),1^(2,2),1)` | [六位词](experimental/v_exact.md) |
| `1,4,17` | `(0)(1^(2,2)(2,1),1^(2,2)(2))` | [第一复制点](experimental/ridge.md) |
| `1,4,17,18,2,6,23,38,40` | `(0)(1^(2,2)(2,1),1^(2,2)(2,1))` | [两笔外名](experimental/shared_lower.md) |
| `1,4,17,18,2,6,23,38,43` | `(0)(1^(2,2)(2,2))` | [三列组](experimental/m_groups.md) |
| `1,4,17,18,2,6,23,38,42,59,74` | `(0)(1^(2,2)(2,1^(4,4)(4,1),1^(4,4)(4)(4)))` | [第一支](experimental/m_exact.md) |
| `1,4,17,77,78,2,6,23,100,174,192` | `(0)(1^(2,2)(2,2))(2^(3,3)(3,3))` | [多列](experimental/pure_upper.md) |
| `1,4,17,18,2,6,23,40` | `(0)(1^(2,2)(2,2))(2^(3,3)(3,2),2^(3,3),2)` | [八位词](experimental/a_exact.md) |
| `1,5,34,312,313,2,7,41,353,665` | `(0)(1^(2,2)(2,2)(2,2),1^(2,2)(2,2))(2^(3,3)(3,3)(3,3),2^(3,3)(3,2),2^(3,3),2)` | [多个次数、多个复制点](experimental/active_points.md) |

## 由参数直接生成

~~~bash
python3 convert.py packets 0,2,1
python3 convert.py y 1,4,17,18,2,6,23,38,41,51,87 --roundtrip
python3 convert.py three 4,11 --compact
python3 convert.py tip-row 3,4 --compact
python3 convert.py tip-path '2/2,1/3,1' --compact
python3 convert.py spine '3,1,2/2,1,1,1/1,0,0' --compact
python3 convert.py fork-forest '1/1,1,1/0,0@2,1' --compact
python3 convert.py fork-forest '1/1,1,1/0,0*' --compact
python3 convert.py fan-return '1/0,1/0,0=1' --compact
python3 convert.py fan '2/0,3+2/0,3.1,2+1/0,3.1,2.2,1+0' --compact
python3 convert.py pure 1
python3 convert.py whole '3,2@2/2' --compact
python3 convert.py single-bare 0
python3 convert.py flat '3,2/2,0/1,1' --compact
python3 convert.py pocket '1@3'
python3 convert.py shared-pocket 1
python3 convert.py bare-row '3,2@1/3'
python3 convert.py relay '3,2@2/1,1,0'
python3 convert.py y '1,4,17,77' --branches 3
python3 convert.py anchor '3,1@3' --compact
python3 convert.py tag '2,2/2,1,0' --compact
python3 convert.py active '5,3@2/1' --compact
python3 convert.py raw-branch '1,1,1'
python3 convert.py gate 1
python3 convert.py ledge 1
~~~

* `packets d,m,l` 表示跟在同一空根后的 m 枚外名列和 l 枚同档普通叶。两种极限读法见[同根表](experimental/root_packets.md)。
* `pure d` 直接生成总上界的第 d 支。更一般的 `whole Λ@r` 给出非空弱降正次数串 Λ 的 r 列完整付款，r 至少为 1。末附 `/n` 取 Y 第 n 支。每一层都能[再装入较早词](experimental/m_payload.md)。
* `single-bare d` 给出[一枚外名后接一裸](experimental/single_packet.md)。`y` 和 `bt` 也能识别[共享外名的非增闭材料串](experimental/shared_words.md)及其[纯次裸尾](experimental/shared_tail.md)，也支持[任意深的单根直接树](experimental/direct_lower.md)及其[下方上确界](experimental/direct_bounds.md)。
* `flat` 用斜杠分开[任意多行次数串](experimental/flat_words.md)，末附 `*` 表示最后一行的[同胞极限](full/flat_cuts.md)。
* `pocket d` 和 `shared-pocket d` 给出一笔和两笔外名的位置，末附 `@n` 取第 n 条 Y 支。内部装入可解材料的项也可以直接用 `y` 或 `bt` 换算，见[闭高度](full/closed_fees.md)。
* `bare-row` 接 `Λ@r/m`，末裸数 m 至少为 2，可用 `*` 取上确界。`relay` 接 `Λ@r/Γ` 或 `Λ@r/k/Γ`，给出复制区间内的第二次数串，正末次还可在末尾附 `-` 取负号版。
* `anchor` 接弱降的次数串。`@r` 可省，默认 0。正的 \(r\) 指下一末零对角点的第 \(r\) 支。
* `tag` 接 `d,r/Λ`。在各主点后放 \(r\) 个标叶，次数为 \(d+1\)。省去斜杠和 \(\Lambda\) 就是同数重复族。
* `active` 接 `Λ@r/k`。末次 \(e\ge2\)，活动次数 \(1\le k<e\)。省去 `/k` 取 \(e-1\)。六位和八位词分别是单次数时 \(r=0,1\) 的例子。
* `raw-branch` 接 `d,k,j`，给出六位式**标准化之前**的正支及其标准对应。`gate` 和 `ledge` 分别给出该档最高的六位、八位分界。

`--compact` 用 `(x,x){n}` 表示高度内同一列连写 \(n\) 次。这种输出适合次数远大于能直接写出的表长时阅读。普通 `bt` 输入仍用逐列写法。`--json` 返回结构化结果。`--branches n` 对 Y 的原生标准支作独立比较，遇到未解支会说明情况。标准化与取支一般不交换。

## 证据强度与文件

* 默认 `y`、`bt` 只调用有独立推导的规则。若程序说尚无推导，可以用 `locate-y` 或 `locate-bt`。报告的区间覆盖所有标准输入。另可用 [cut-y 和 cut-bt](full/refined.md) 计算高点截断并求交。高位和若干低位的长证明尚待复核。
* `--candidate`、`--heads`、`--kernel`、`--rows` 是研究用的语法方案。在有已知分界时会检查冲突。试算某些多层树有搜索限制。成功回读只说明本例两侧标准并能往返。
* `root`、`stack`、`unstack` 和 `walk` 用来研究根部真支和嵌套子序。若旧方案与目前的完整秩界冲突，直接输出严格不等式。`embed`、`left`、`ceiling` 给[全域嵌入](full/embedding.md)的相关量，不能用它们代替等秩换算。
* [连续初段入口](theory/README.md)、[外层高度](full/outer_grade.md)和[次行祖先](experimental/frame.md)列出低段的分层证明。高段各篇分置在 `experimental`，文件夹名本身不作证据等级。特别应把较早的 `high_roots` 等猜测与新的局部等式区分。
* 可运行 `python3 -B -m unittest`。更大的真表下降测试见各篇最后一节。没有要求安装 Lean 或重建任何外部仓库。

