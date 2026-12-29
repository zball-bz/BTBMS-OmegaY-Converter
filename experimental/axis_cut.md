# 固定最高次数后再收一轴及一族可能的等秩端点

沿用[次数表](../full/grades.md)、[列内最高组引理](pure_degree.md)和[签发路径式](issue_paths.md)。本稿是进一步的降维论证。只问端点等式时，可按[纯序型推导](semantic_endpoint.md)绕开新编译器的有效性问题。需要改动的关键源码调用点见[引用定位](source_sites.md)。最后的等秩端点还依赖[标准包取并](standard_rows.md)这一项较强改写，依赖关系见第 4 节。下面引用的文件名取自 [3211 证明](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/tree/main/Proof)。

固定 \(d\ge1\) 及有限弱降指数串 \(\Lambda\)，首项为 \(d\)。删去末项后还含 \(m\) 个 \(d\)。只考虑 \(b\le T(\Lambda)\)。所有这些词都严格小于 \(M_d\)，故可用[程序生成稿](decoder_programs.md)中层号为 \(d\) 的验史、投影、比较程序。

## 1. 把真实最高组的限制带入非标准模型

不能仅知道标准输入满足列内最高组引理，就在任意模型中调用它。对投影到的**实际词码** \(w\) 增设如下测试 \(B_{d,m}(w)\)。记 [R5WHistoryViews.index](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WHistoryViews.lean) 列出的每一层为 \((b,s)\)，其中 \(s\) 已含全部祖先前缀。对所有 \(b\le t<|s|\) 取 \(c=s[t]\)。对每个 \(k\le|c|\) 及 \(i<k\) 作检验。若 \(i\) 在前 \(k\) 个槽里由 [R5WPricesScan.keep](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WPricesScan.lean) 保留，要求
\[
 \mathrm{compare}(v_i,\mathrm{cap}(t,d))
 \quad\lor\quad
 \big(v_i=\mathrm{cap}(t,d)\land
             \mathrm{count}(c,k,i)<\bar m\big).
\]
\(v_i\) 是原槽的高度码，\(\mathrm{count}\) 为在 \(i\) **以前**保留的槽数，\(\mathrm{cap}(t,d)\) 为宿主 \(t\) 的 \(L_d\)。这些都是数模型内有界量词、已编出的同一比较程序、原始递归计数及列读取，故按 Raw.PR 规则可以一致编译。标准模型中所有待译实词都通过，理由是[列内最高组引理](pure_degree.md)。展开时被省去的双宿主列自身只有两枚裸槽，因 \(d>0\) 不会违反该测试。

把原有的声明域再限制为历史号非零而投影值通过 \(B_{d,m}\)。标准词 \(b\le T(\Lambda)\) 都有这样的号，因它们都是真严格后裔。比较关系保留，线序性只要取限制。未通过的点均不必为其求译像。模型内的两次转接要跟着收缩。

* [Decoder.project](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeStrict.lean) 的 bad 只取新域，故任一 active 的投影词都满足 \(B_{d,m}\)。同纤维里取最小失败见证的论证仍给严格下降的**词**轨道。
* [R5WSeedOld.old_words](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WSeedOld.lean) 会重选一条旧图，不能假定它恰好经过原输入的点。将 vertices 取得的旧集同 \(B_{d,m}\) 的旧测试相交，这可由 BareRun.named 及头部的分离作成。此后原来反驳极小性并重建旧图的过程只在这个交集上作。仍得可接受的真严格降列 \((w_i)\)，每个 \(w_i\) 都是原来标记过的词且通过附加测试。

原有的历史登记和母项重选只使用原来的 D 及其三项认证，附加条件作为 \((w_i)\) 的性质另存。它没有对根 \(M_d\) 和到达各终点前的全部中间词提出要求。R5WModelReviewModel.replace/from_real 与 R5WReselectRequest.request 在最后一步均保留所选的这条实词列，故可以这样传递。

## 2. 有效的首价格至多 \(m+1\) 种

只需管付费源中的实际切口。由 [R5WReselectRequest.picked](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WReselectRequest.lean)，每个 Occ 都在预执行的初选表中。按 [R5WCrossStepPrior.layer_of](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCrossStepPrior.lean)，其载入地址 \(z\) 所读的列恰为某个实词 \(w_j\) 的登记层 \(s\) 中下标 \(\mathrm{phys}(z)\) 的列。它在该层起点及以后，且严格小于层长，参见 [R5WCrossStepAudit.all_logged](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCrossStepAudit.lean) 对同一层的读取。因此第 1 节的测试适用于本次所有真正用到的前缀。无需对旧域内任意伪造地址作此假设。

在 R5WPricesSlice.Audit.split 的正规词中，任何非底位置 \(j\) 由一个 keep 的槽 \(i\) 给出，并有 count \(=j\)。其高度若按比较严格低于 cap，则由 R5WPricesRoot.weight_lt 及 R5WPricesCaps.cap_equal，付出的实际字母也严格低于第 \(d\) 组。若高度码等于 cap，则由同一 cap_equal 其字母就是第 \(d\) 组的固定下界，而且 \(j<\bar m\)。正规词弱降，首组从零起，故第 \(d\) 组的尾表恰是某个固定字母重复 \(j'\) 次，其中 \(0\le j'\le m\)，随后全为底。即使输入的行长和其他各组均为非标准长度，该断言也成立。

由 [R5WPricesGroups.Archive.rep](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WPricesGroups.lean) 及 Book 的行单射，首坐标只有至多 \(m+1\) 个值。再经 R5WLogicRank.Prices.rank 所得的首个价格坐标也只有这么多种。无需这些价格自身是标准有限序数。将它们在旧头部的实际序中排成一个外部有限名单即可，每一项都能作有界公式的固定参数。

## 3. 保留逻辑切口，只改物理时刻

令原始每个切口的地址仍为
\[
            (j;\alpha_0,\dots,\alpha_d;\delta).
\]
这里 \(j=0,1,2,3,4\)，末位是左右标记。再附上[三相签发时钟](issue_paths.md)的相位 \(u\)。实际包使用 \(d\) 个序数坐标和 \(m+5\) 个外部有限行，位置是
\[
 \big(\ell;\alpha_1,\ldots,\alpha_{d-1},
             \mathrm{pack}(\alpha_d,\delta,u)\big).
\]
pack 为三次 side。行号 \(\ell\) 分四类。

1. 最初、纯裸、中央三个原行分别保留 0、1、2。两枚单点的坐标全零，纯裸切口的价格坐标全为同一内部自然数的转写。因此只删最左坐标不损失任何比较，包括 \(d=1\)。
2. 原第 3 行即付费项，使用 3 加上 \(\alpha_0\) 在名单里的从零起序位，范围为 3 到 \(m+3\)。
3. 末行使用 \(m+4\)。
4. 对不属于实际事件集的任意候选地址，为使读码式处处可写，付费行可以用严格早于候选首价的名单长度，再截到 \(m\)。只在真正事件间使用严格性和单射性。

在实际切口上显然严格保序。名单有限，又有第 2 节原来的各坐标的读法，因此 stamp_def 和 chart.tick_def 都可以用有限析取写出。R5WChartGrid.search 在任意参数上可以使用这个处处有定义的公式。恢复一枚事件时，via 只比较两枚真正事件的时刻，故只用到受限单射。逻辑表的五行、原价格向量、原来对非标准自然数的裸切口、所有事件比较与极限取样均未合并。

原来的五行物理定理 [R5WRegisterGrid.five](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WRegisterGrid.lean) 可照样用于任意外部固定的正行数。把 Data 的行号上界 4 换成 \(m+4\)，行的有限分解用同一文件的 rows 引理，它对任意数成立。matchRow 的读取仍是有限析取。较晚的调度按 R5WClockGrid.fresh 直接取所需行数。相位变化只作用在旧序数坐标的最后一个，仍可用相同的 Low 计算。完整运行图及它在更晚位置的可用性由原来的 Layout.extend 和 finish 得到。此处的模型参数可以取 \(\texttt{Thin.Model true}\ (d-1)\)。

**避免循环选择。** 先用空的付费源作预计算，不使用名单，物理末行和总行数照样取 \(m+4\) 和 \(m+5\)。此时所有出现的事件只有前面三行及末行。预执行完成后，才从实际被选的行及价簿得到第 2 节的名单，给本次真正的付费源编号。在两次运算间，第 0、1、2 行的时刻及末行完全相同，共同前缀比较仍成立。若在运行中把原表改成在基表成员上一致的另一份表，维持同一付费源及同一名单。若重选而形成另一份源，只在各自内部和共同的预付费前缀上比较图，不能无理由把两份不同名单下的任意付费位置等同。直接核对调用链时，[R5WReselectPrice](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WReselectPrice.lean) 对每份 Request 先取预执行、后选价簿。[R5WReselectFull](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WReselectFull.lean) 对修改以后的 full 作 refill，未另选价簿。R5WReselectChange、R5WReselectLate 和 R5WReselectStop 使用的 Common 均为预执行与该次已定价执行之间的共同部分。把逻辑 Common 的一项前提写成「两侧在共同逻辑事件上产生同样的三相时刻」即可，空源与付费源的每一对共同逻辑事件都在原第 0、1、2、4 行，故这项条件自动成立。

## 4. 为什么值得进一步核对

若 §1 至 §3 对原执行证明的移植成立，则固定 \(\Lambda\) 的印证程序在原完整 \(\texttt{Thin.Model true}\ (d-1)\) 上满足域内归纳。按[反向编译](reverse_compiler.md)接[四带表](max_fair.md)，给
\[
              \rho_B(T(\Lambda))\le
                \rho_Y(D_Y(\omega^{d+1}\cdot 5+9)).               \tag{3}
\]
若再接受[标准包](standard_rows.md)的降维，改取任意多有限递归行而键长仅 \(d\)，搜索所得的有限行数记为 \(r_\Lambda\)。便有
\[
              \rho_B(T(\Lambda))\le
                \rho_Y(D_Y(\omega^d(r_\Lambda+3)+9))
                <\rho_Y(1,d+3).                                 \tag{4}
\]
这里只要求每个固定串能取得某个有限行数，完全不要求在所有 \(\Lambda\) 上一致有界。

取 \(\Lambda_j=(d,\ldots,d)\) 重复 \(j\) 次。对 \(j\ge1\)，有
\[
 T(\Lambda_j)\ \le\ (\varnothing\,[\underbrace{0^{L_d},\ldots,0^{L_d}}_{j\text{ 槽}}])\
             <\ T(\Lambda_{j+1}).
\]
中间项是同一列内重复，按 \(j\) 正是 \(T(\omega^{d+1})=(0)(1^{L_d I})\) 的非空基本列族，按实际特殊步得到。因此 \(\{T(\Lambda_j)\}\) 在该点以下共尾。由 (4) 和[反向的已证不等式](cnf_upper.md) 得到下面的**条件等式**
\[
          \boxed{\quad\rho_Y(1,d+3)
                           =\rho_B((0)(1^{L_d I}))\quad}.         \tag{5}
\]
也就是说，贴近首根的 \((1,4),(1,5),\ldots\) 这族等秩锚，无须猜每个有限 \(r_\Lambda\) 的精确值。\(d=0\) 的 \((1,3)\) 可直接由低段核对。

尚未独立通过的步骤包括改动所有使用图和价簿的量化接口时，能否一直只给真正被使用的源提供有限名单，以及标准包取并中的局部计分和原下游依赖。若仅接受签发相位压缩，还有[直接的整层推导](issue_paths.md)，若再撤去这一步则有[十五列构造](max_fair.md)作备用。这里不能把 (5) 当作已无条件证明的端点，更不能由一族端点推出逐项互译。
