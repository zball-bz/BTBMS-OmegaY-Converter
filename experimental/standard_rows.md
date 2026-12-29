# 把首个自然数坐标移出递归键

需要复核的代码位置另列于[引用定位](source_sites.md)。本稿研究比[十五列上界](max_fair.md)再低一档的可能性。策略是只对**外部标准的有限块号**要求给出时钟证书，保持块内的所有非标准数不动。此处与四带构造分开评估。引用的文件来自 [3211 证明](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/tree/main/Proof)及 [WO-PTO 的 Gap 目录](https://github.com/Phyrion1343/WO-PTO-Lean/tree/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap)。

令 \(n\ge0\)，\(i=n+1\)，\(h=i+1=n+2\)。上游的 \(\texttt{Thin.Model true i}\) 对每个**内部**自然数 \(j\) 供应含 \(h\) 个序数坐标的包，并要求这些包覆盖全域。其全部时相可压入一个内部自然数加 \(h\) 个序数坐标。原来的递归键因此长 \(h+1\)。考虑下列两项。

1. 3211 的验史和归纳只需要外部标准包的供应和覆盖。
2. 在任意多个有限递归符号都可用的辅助模型中，用长 \(h\) 的键实现一个只供应外部标准包的模型。

两项均成立时，由紧致性只需有限多行。于是反向标记界降至 \(D_Y(\omega^h\cdot c_n+9)\)，其中 \(c_n\) 是第一次搜到的有限证明给出的可算正整数。以下不假设模型自然数都是标准的。

## 1. 标准包版本的下游接口

保留原 [Universe](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Theory.lean) 的 HeadData、头部选择、遗传可数性、可构造性及外部没有从 \(\omega\) 到头部高度的满射。仅改两项。

* 供应对每个外部自然数 \(j\) 要求编号为 \(\bar j\) 的原 Packet。
* 覆盖仍针对外部模型的每个对象，见证包的编号要求为某个 \(\bar j\)。

\(\bar j\) 由模型中的零和后继迭代给出。原始包的所有字义保持不变，包括其全部层、全语法深度的真值、全部赋值及区间。下面核对使用供应的地方。

* [PacketExtract](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/PacketExtract.lean) 的 extract 对一份具体包成立，covered 可保留所获的标准号，all 仅在标准号调用。R4ReverseRecursion.collect 使用数零。R5WLogicBare 的 bare_defined、bare_trace、first_layer 和 R5WLogicBuild 使用数零。R5WChartStage.grid、R5WRegister 及 R5WModelReviewRun 用第 4 号。
* 在 [R5WClockGrid.fresh](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WClockGrid.lean) 中，先把参数的外部有限集装进一项，按覆盖选 \(\bar j\)。[Check.Cut](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Layout.lean) 的四个算术参数必为 \(\overline4,\overline{40},\overline{4j},\overline{4j+40}\)。这是两个有限序和积图的外部有限计算，或由图的唯一性与直接构造的有限图比较。再取 \(r+1\) 个后继，其中 \(r\) 是外部给定的有限行数。所需包仍有标准号。R4ReverseRecursion.fresh_row 同理，只多取两次后继。这里 \(r\) 可以任意大，但调用处都没有以某个内部自然数作为行数上限。
* [TestExtension.extend](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/TestExtension.lean) 只改正偶数号的测试。保留底层关系、头部、自然数及每个具体包的定义，因其只用零号和奇数号关系。故消除和补充测试可以直接在相同的标准包结构上做。此时免去原证明为取得整个 Universe 先使用的 model_iff。与测试程序有关的 arithmetic、BareRun.Named、RankTransfer.Placement 保留同一数域。
* 要避免借用 [GOneGrid.tail](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/GOneGrid.lean)，因为它在一维可要求任意内部长度。3211 的这一路使用的是 R5WClockGrid 的有限行调度。即使进一步用[三相签发式](issue_paths.md)及[首组压缩](axis_cut.md)把坐标维数降至 1，也仅取外部有限行。R4ReverseRecursion 引用的 GOneGridTail 中的 before_tail 只读已经给出的具体包。
* 最后 [RankTransfer.back](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/RankTransfer.lean) 可省去最外层的语句解释。给已有的线序和域内归纳，直接用 Declared.induction、minima、Placement.lift。其数据是原来的 HeadData、数测试的算术和头部嵌入。没有声称减弱供应可以保持所有由原理论证明的句子。

## 2. 每个外部有限前缀的时钟

原时相（[HeadStage](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/HeadStage.lean)）有形式
\[
        (j,\ a_1,\ldots,a_h,\ d,e)\in
          \mathbb N^H\times (O_H)^h\times\mathbb N^H\times\mathbb N^H.
\]
这里 \(H\) 是原头部，\(O_H\) 是它内部的序数。按原来的 compressed 把末尾两数压入最后一个序数坐标。对 \(j=\bar u\)，原来的完整排名键写为
\[
              (\gamma_u,t_1,\ldots,t_h).
\]
\(\gamma_u\) 仅由第一个数决定，因累积从零开始，它是有限序数 \(\bar u\) 的秩。保留 Ranking 作为首个递归符号。它的谓词只在对角键上要求秩等式，按 [AuxRank](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxRank.lean) 直接改用长 \(h\) 的对角键。固定虚参数后，\(\gamma_u\) 可以用有限集合公式描述。取冯·诺伊曼有限序数 \(u\) 的集合式，再施用同一个秩公式即可。也可由实际的 \(0+\bar u\) 的有限序图得到。所用秩关于 \(\bar u\) 严格增加，由原来的成员严格性。

在此后依次引入符号 \(Q_0,Q_1,\ldots\)，每个符号只依赖更早的符号及自身较早的键。固定 [ScriptTime.timed](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/ScriptTime.lean) 对原始调度给出的一个公式 \(q\)。在第 \(u\) 行，用 \(q\) 处理 \((\gamma_u,t)\)，将每次旧表询问 \(J((a,s),x)\) 换为
\[
              \bigvee_{v=0}^{u}\big(a=\gamma_v\land Q_v(s,x)\big).
\]
公式 \(Q_v(s,x)\) 保留 [AuxQuery.query](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxQuery.lean) 的存在量词，按 Joint.row 在同一对象的所有等价代表中取见证，不只检查某个指定的代表。\(Q_u\) 的访问仍由新签名的严格先前守卫控制。其余符号按原公式翻译。若要精确模拟所有非法键，还可为各项合取 \(\gamma_v\le s_1\) 及尾键合格性。这里只需核对真实时相的键。原来的虚参数 \(d\) 用同一枚，不需增加实参。约束变量置于保留的 \(h\) 个序数位以后。原子取秩、成员、相等、旧表读取等的翻译按 [AuxCompile](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxCompile.lean) 逐项实施，旧符号的编号换成相应的 \(Q_v\)。

证明只用原 Timed 对**任意询问关系**的等式。取该关系为上面的有限析取。在实有时相 \((j',t')\) 处，若 \(j'<\bar u\)，则 \(j'=\bar v\) 且 \(v<u\)，由对应的早行读取。若 \(j'=\bar u\)，则需要且只需要 \(t'<t\)。若 \(j'>\bar u\)，对应的第一坐标严格大于 \(\gamma_u\)，析取必假。最后这一步也包括非标准块号。于是所得关系在所有标准块上严格满足原来的过程等式，且求值时涉及的两个内部语法深度完全没有截短。对任何固定标准 \(b\)，这些关系在块号 \(<b\) 的部分有一条有界定义，因为 [ScriptReads](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/ScriptReads.lean) 对每行取打包的秩参量和读取图即可，最后只用有限析取。这里不要求整条标准块切口在原模型中可定义。

各段的拼接及界内时钟的构造见下文。

## 3. 有限行的紧致性

先不要求求出到底需要多少个 \(Q_u\)。取一个可数的三类一阶语言，含一枚排名符号和上节全部 \(Q_u\)。公理只用有限词，理解、归纳、有界性等模式允许带上任意**有限多个**这些符号。若每段有限签名都没有对负 \(I_P\) 的驳斥，则由一阶完备性和紧致性，存在满足所有这些公理和负 \(I_P\) 的同一正规化模型。理由是任意有限多个公理及目标只用到有限号，取其中最大号起的一个完整初段即可。在这个同一模型中，所有块 \(Q_u\) 与同一个头部相联系。即使各个小语言中的先验模型彼此不相容，此处也不需硬拼它们。

反过来，若能用该无限语言的模型得到 §1 的标准包结构及原来的数域嵌入，就排除了负 \(I_P\)。因而确有有限签名见证。程序交错搜索所有长 \(h\) 的有限签名和有限驳斥树即可。它不用先判断什么号已经足够，也不必恢复证明中那一枚通过紧致性得出的模型。有限签名的符号数为 \(r\ge 1\) 时，沿用[直接 MAX](max_fair.md)的价格，把第零行与真假共带，各后续行单独一带，公开与序数预算共一带，数值和主预算共一带。因此 \(R=r+2\) 足够，起点对角串取 \(r+3\) 个 \(h\) 和九个 0。

## 4. 固定外块数的名字模型

以下专门核对第二项需要的模型构造。取 §3 中假设存在的辅助模型。分类沿用 [SetTreeInterpret](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/SetTreeInterpret.lean)。若发生 SecondCase，则 [SetTreeCases 中的 secondPromote](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/SetTreeCases.lean) 的解来自该情形本身的集合递归，可以直接对原来的过程取得**完整**模型。这里用的是 SecondCase.Data.solves 与原过程的 Elementary.step，没有在辅助模型中读取长 \(h+1\) 的给定递归符号。故已得矛盾。

现处于 Tall 情形。数算术、集合树对象、其可构造的旧头部、以及用来读这些旧对象的秩函数，全部固定一次。每个有限签名上的类模型可分别使用原 classHead 构造。旧对象始终是同一个 \(\mathrm L\) 的成员，保留相同的隶属和同一秩。若用的有限扩展不同，仅类的范围扩充，比较旧对象时按 [AuxClassCopy](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxClassCopy.lean) 的 copy 等同。秩只看首行的可达式，固定同一虚参数后由最小性唯一。任何一次读取至多涉及有限行，故使用足够大的有限签名即可。下文简写共同的旧头部为 \(H\)。

对固定外部 \(b\ge3\)，只取地址
\[
          I_b=\left\{(j,t):j<\bar b,\ t\in (O_H)^h\right\}.
\]
按原字典序排列，附随的两个内部数深度不加限制。须在每一个这样的**可定义**初段内作名字商，不能先对外标准的非定义切口使用所有有界读回命题。

### 4.1 有限前缀的可读性

把 §2 的表在 \(I_b\) 之外补假。它有一份在当前头部外域的有界读法。具体地，首坐标小于 \(\bar b\) 可写为与 \(\bar0,\ldots,\overline{b-1}\) 相等的有限析取。固定相应一项后，[ScriptClass.joint_class](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/ScriptClass.lean) 把该行 \(Q_j\) 的**尾**秩坐标及对象参数包装为一个类，ScriptReads.bundle_def 只打包完整时钟中后 \(h\) 位。各位保留原先对 \(\bar j\) 的累积。由有限析取即得整段的 ReadsPhase。这里查询的地址仍可取全域参数，若首位未通过有限检验则给假。类可以在更大的有限签名重新形成，它们在旧对象上读取的关系不变。

对 \(p\) 在本段内的查询，其真前驱全部在本段内，故补假以后的表在这些 \(p\) 上仍满足完整调度公式。它们按[NameSchedule 的三次读取](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameSchedule.lean)给出语法求值、成员候选和两名相等。这有三项需要核对。

* 候选 \(s\) 满足 child \(s,t\) 时必有 \(\mathrm{stage}(s)<\mathrm{stage}(t)\)。早段由 initial 条件，晚段由 LateChild 的第一个条件。
* same \(s,t\) 在两名较晚地址的最后一行读取，故它所需的两边候选表均已到齐，比较候选对所需的地址更早。对于本段内的两名，量化候选时舍弃本段外名字不影响结果。
* [NameEval.EvalBody](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameEval.lean) 要求 ListOf，故两种关系原子读到的名字均早于当前地址。存在分支对加入值也显式要求更早。否定和合取只递降内部公式深度，根本不改所在外块。因而 [NameScheduledEval.computes](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameScheduledEval.lean) 的求值式对本段仍精确，包括非标准深度的输入。

### 4.2 商、头部与每个地址的历史

按 Names.System 比较并取商，记为 \(U_b\)。这里的下标集合换为 \(I_b\) 后，所需的各项读回分为以下几种。

1. **量化一个地址及取最小地址。** [NamePlace.some_index](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NamePlace.lean) 的数部分用小于 \(\bar b\) 的有界量化，序数部分未改。[HistoryLeast.least_address](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/HistoryLeast.lean) 对加上首坐标限制的原谓词取最小值，或先在有限首位中取首个非空项再用 least_vec。所有「首次失败」都只在这个可定义段内使用。因此未要求 \(O_H\) 外在良基。
2. **名字量化。** 名字的码是地址加旧对象，按 NameCode.pack。把段外码同其他无效码一样读成一个固定旧名。可读性见上一节，所以 Eq 和 Mem 在码上仍有有界定义。每个商类有段内代表，因而 [Coding](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameQueries.lean) 的满射及通过代表量化的两条规则仍成立。于是 LateQuery 中的最早代表、最早成员和各层的读回成立。这里的满射仅指 \(U_b\)，从未声称其值域是全部标准外块的并。
3. **头部与晚层。** EarlyCut 划出所有 baseDigit 的末界时只用到第 0 块和第 1 块起点。EarlyTags 的成员载体及高度分别是该初段全体对象与其中的序数，\(\omega\) 及底层模型按旧头部确定。LateDefine 和 NameLateGeneration 只读取进入当前层前的代表及当前层的求值表，见 4.1。应用 EarlyTable.new_model 即得 \(U_b\) 的 HeadData。此处的下一地址总存在，因 advance 只换末坐标。NameNoEnum 把任何满射证书拉回旧头部外域，只需本段的 Coding 与原来的无满射性。因此 \(U_b\) 也无该满射。旧域的可构造性、选择和遗传可数性在同一旧复制上成立。
4. **逐层的历史证书。** [HistoryClock](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/HistoryClock.lean) 的 advance、start、table、finish 都只改末序数坐标，故不会离开 \(I_b\)。极限切口以下的所有地址都在本段。HistoryNameOrd 和 HistorySystem 的层、序数及其递推于是保持。NameBudget.no_first 对本段的可读失败谓词用第 1 条，早层后继仍由旧构造史的绝对性给出，晚层由上述求值表给出。[EarlyPresent.available](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/EarlyPresent.lean) 便给每个 \(I_b\) 内地址到该处为止的完整历史证书。特别注意这一步尚未作所有时钟的算术图。

若 \(b<b'\)，两段在较早名字上的 same 和 child 完全一致。把旧代表直接送去新段，得到 \(U_b\to U_{b'}\) 的单射，保持相等和隶属。新段中属于旧对象的任一对象都能取为该旧名的一个候选，故有旧代表。于是它是末端扩张。首段的三个标记对象由它们的全部成员确定，各段一致。以上给出带同一旧头部的有向系统。

## 5. 为什么算术证书要允许更换有限段

把上面各商按旧代表的单射作并，得到 \(U_*\)。它在每个 \(U_b\) 上都是传递的末端扩张。此处先给出不涉及包的性质，再为每个外部标准号分别作包。不能假设 \(U_*\) 自己有一份对全域的 Coding。

### 5.1 底层公理

每一个有限参数表都已在某个 \(U_b\) 中。外域 [Basic true](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Outer.lean) 的分离只允许有界公式。传递性逐个保留这些公式，旧集合的全部成员也都已有代表，故分离、配对、并、外延和正则性等在 \(U_*\) 中成立。旧头部具有的替换模式并不要求整个 \(U_*\) 另行满足无界替换。最小归纳集的全称条件对任一给定集合在包含它的段内验证。自然数、旧载体和旧高度在每段相同。若并域有从 \(\omega\) 到旧高度的满射图，它在某段中已是一幅这样的图，因为两端的元素和图的全部条目都没有变。头部复制及 Placement 取同一个早段上的那份。故 §1 所需非包条件成立。

### 5.2 先取参数，再留足偏移量

外部固定的某个小段不一定能在**自己里面**对任意晚到参数实施任意长地址计分。例如 [NameCollapse.ranked](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameCollapse.lean) 先取包含关系图 \(w,r\) 的层 \(a\)，再把读分地址 \(j\) 换成
\[
       \texttt{moveUp}(a,j)
        = (a_0+1+j_0,\ \mathrm{tail}(j)).
\]
这里 0 下标为首数坐标。这一步可能超过当前段。以下是所需的局部计分规则。

给定 \(w,r\in U_*\)，设有关图上每个元素在某个固定外部上界 \(l\) 以前有地址评分。只要求评分关系在任意足够大的 \(U_b\) 中按其 Coding 可读，保持严格号。先选 \(a\) 容纳 \(w,r\)，再取
\[
                        b>a_0+1+l+2.
\]
此处 \(a_0\) 是一个标准块号。只认严格早于 \(\mathrm{gate}(\bar l)\) 的评分地址。现在对这些地址和上界本身施行 moveUp，连同 start、table 和 finish 的所有值仍在 \(I_b\)。[NameSpace.Input.shifts](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameSpace.lean) 中的首位加法在此是有限标准数的加法。它在合法输入上可用有限析取定义，非法输入可置固定零点。

在 NameCollapse.supply 中，首次失败只对上述评分范围找。任一更早的所需前驱评分都有该范围内的见证。原来的取最小、合并已算部分和 scan 于是逐项成立。最终一份完整的图在同一 \(U_b\) 内取得。若按 NameOp.operation 求某个加乘图，先在任一足够的段内作有序对域及其边图，再对这两件实物选 \(a,b\)。不用在选好 \(b\) 以后才猜两个对象出现得有多晚。原有序对域和边图在更大段中仍是原来两件，因为直积及不交并所用元素都来自已给集合，配对本身唯一。旧参数在新段的 \(C_b\) 上均可用一个常值代表，故评分公式可在新段重新读。

对得到的序同构图，单值、完备性、满射、保序反序只谈域内元素及图中条目，在后续扩张中仍成立。下一个操作可以再次换到更大段。这里是反复用有限多次局部计分，没有对全域上任意可定义类作替换。

### 5.3 固定标准包号的全部上界

给外部 \(j\)，记 \(L=4j+40\)，旧头部高度记为 \(\kappa\)。用原 [NameLayouts.layouts](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameLayouts.lean) 的构造。下列数字都是**地址第一位**的外部上界，不是关于内部序数的外部良基性断言。

|计算|足够的地址首位范围|
|---|---|
|有限数 \(j+1,4j,L\)、后文的外部有限倍数|直接写有限图即可|
|[NameFoldPower](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameFoldPower.lean) 对 \(\kappa,\kappa+1\) 做至多 \(h\) 次幂|每步的外侧标志只有 0、1|
|[NameLengths](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameLengths.lean) 的有限倍 \(q\)|标志与乘数位置合并为 \(2q\) 个可能值。用 \(q=j+1\) 和 \(q=L\)|
|[NameMargins](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameMargins.lean) 的三个留槽位置|全在标准数 \(L\) 以下，故本身也是标准数|
|[NameWide](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameWide.lean) 乘入整个内部 \(\omega\)|把任意内部数吸进最后一个序数坐标，首坐标不变|
|[NameLargeSum](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameLargeSum.lean) 中的两次起点位移|在先前上界上至多加 2|

说明评分的可读性为何在每个更大段都可重取。幂的折叠从旧序数坐标的成员及相等比较开始，有限次扩充只用前面已制成的运算图的条目。在任何大段中，它们是已给的参数。有限倍的读法只再读取一个标准大小的数表。其余几项则从 \(\texttt{idx}\) 的图、一个门前的位置及末坐标的内部算术或首坐标的有限位移生成。前者在该段内由 NameBudget.ord_query 给出，后两种只用旧头部的可读比较和运算。当指令只在某个门以前使用时，图的定义也只须在对应门以前检验，越界变量舍去。例如 raise 要用后继首位，须先确认在固定门以前，所需门和它再加 2 的门都已进入本段。各段的层与 idx 在旧地址上相同，因该层内的名字和成员完全一致，序数迹由外延唯一。

逐次使用 5.2 后即可在某个共同较大段里取得
\[
                 d=(\kappa+1)^h(j+1),\qquad c=\kappa^h L
\]
的实际算术图及原来所需的间隔界。这里的等式按 Thin.Index 的图解释。取从 \(d\) 的格点图开始的布局时，时钟的两个端点不是逐个求完再收成新集合。原来的 NameTick、NameTickEnd 及 NameLayouts.ticks 使用已给的两张全图按有界定义切片，故同时提供每一个区间和最后的全图。这个区别对于非标准数上的全定义尤其重要。

### 5.4 供应与覆盖

现在对每个标准 \(j\)，在存在布局的同一大段中用 4.2 的历史证书，得第 \(\bar j\) 号包。给任一 \(U_*\) 中的对象，取它的一个名字 \(y\)，令 \(j\) 为该名字的地址首位。它是标准数。在更大的段作此号包，按 [NameCut.cutoff](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/NameCut.lean)，该地址严格在截止点以下。在这项比较中只扫描不晚于给定地址的位置，故首位也不超过 \(\bar j\)。于是第 \(\bar j\) 号包覆盖该对象。

还须从大段把**同一份**包送到并域。序数运算及网格图的核对只用域内的条目。网格量化的任一合法顶点都是旧坐标按给定有限深度配对所得，必有旧代表。历史的局部真值核对不能简单当作有界公式。此处用 [Truth.history_absolute](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/HistoryAbsolute.lean)，其前提是两端的 HeadData、保持隶属且像向下封闭的嵌入、共同的 \(\omega\)。这些已在 5.1 建立。其中 [Parse.well_preimage](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/ParseAbsolute.lean) 保证连并域内合乎语法的非标准公式也有旧代表。这样逐一得到所需的标准号供应与标准号覆盖。

## 6. 条件结论与需要复核的范围

从上述模型分解到计算只剩一个有限接口。对每个 \(n\) 按 [decoder_programs](decoder_programs.md) 和 [finite_audit §5](finite_audit.md) 固定测试 \(P_n\)。令
\[
 c_n=3+\text{下述第一次成功的签名的行数}.
\]
所用搜索为[有限证明搜索](auxiliary_input.md)，把键长设为 \(n+2\)，改用[反向编译](reverse_compiler.md)的直接归纳式，其余参数连同有限签名、证明树一同枚举。**每次搜到一份合法证明**，无论本文模型拼接最后是否成立，均可应用同一份编译器和 [MAX 构造](max_fair.md) 得到全部 \(b\le M_n\) 的下降历史标号，首标号为
\[
                          W_n=D_Y(\omega^{n+2}c_n+9).
\]
各 \(W_n\) 随 \(n\) 严格增加，且各是 \(\varepsilon\) 数，所以原生序数插入使整层的最大像也恰为 \(W_n\)。搜索无须检验某个公理以后是否还被需要。

**若接受 §§1、4、5 的源论证改写**，则每个这样的搜索都停机。反设无有限证明，按 §3 得同一辅助模型，由 §§2、4、5 的任一分支，得到完整 Thin 模型或标准包结构及 Placement。对后一分支应用 §1 的下游论证。给定程序的模型内归纳得以从原头部传回，违背负 \(I_P\)。

这一步比[十五列构造](max_fair.md)引入的新论证多得多。尚需独立逐处复核把全域的名字与层界定理换成 \(I_b\) 后的正当性，及 3211 的深层证明中没有隐含使用非标准包的地方。尤其是 NameCollapse.ranked 的偏移要在取得参数之后才选择大段。不能在固定尾块上假设任意偏移总仍留在该段。故这里把**降低一档且每层可搜索成功**保留为附条件的加强，与前面的固定十五列界分开。
