# 跨源码改写的定位记录

本页供复核[签发](issue_paths.md)、[最高组](axis_cut.md)及[标准包](standard_rows.md)。文件位置以 [3211 仓库](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/tree/main/Proof)的 Proof 目录与 [WO-PTO 版本](https://github.com/Phyrion1343/WO-PTO-Lean/tree/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap)的 OneYTruth/Gap 目录为准。

[引用定位脚本](source_sites.py) 取两个目录的上级源码根路径为参数。它验证 3211 上游清单中 OneYTruth.Gap 的文件摘要，然后打印几个特定检索式及所在声明。检查的三个入口是 R5WReselectReviewBody、R5WReselectSend 及 R5WCodeCofinal。其导入闭包含 694 个 3211 侧的证明文件。文本检索用于说明要改什么位置，不能把它当作 Lean 声明的依赖证明或推断某个改动已通过核验。

## 1. 包号

|位置|操作|局部理由|
|---|---|---|
|R4ReverseRecursion 第 29、37 行|先覆盖实物，再取晚包|覆盖号 \(j\) 标准时晚包号 \(4j+42\) 标准|
|同文件第 60 行|collect|第 0 号|
|R5WLogicBare 第 23、55、77 行，R5WLogicBuild 第 166 行|读出头部后继或全行|第 0 号|
|R5WChartStage 第 18 行，R5WModelReviewRun 第 63、81 行，R5WRegister 第 44 行|固定物理表|第 4 号。若最高组再压入行号，改为 \(m+4\)|
|R5WClockGrid 第 46、55 行|fresh|从覆盖号 \(j\) 取 \(4j+40+r+1\)，其中 \(r\) 是给定外部行数|
|上游 PacketTail 第 46、51 行|一般单行晚包|从覆盖号 \(j\) 取 \(4j+41\)|

GOneGrid 与 GOneTables 确实在**模块导入**闭包内。这里不依据模块名断言它们不存在。须区别其具体用途。GOneGrid.tail 在原一维理论上接收任意内部自然数，不能以外部标准包直接替代。GOneTables.tables、GOneTransfer.pair_of_read 把它用于一维理论的另外一个下界。当前改写取的是 R5WClockGrid.fresh 与 GOneGridTail.before_tail。后者对一份已经给出的包和给定的界成立。它本身不调用 GOneGrid.tail。即使签发改写后物理维数只剩 1，所需日程的行数也始终是外部标准数。

原证明把不带算术名字的模型改为带名模型时，R5WLogicBare 第 19、51 行、R5WLogicSample 第 19 行及 R5WReselect.safe 的 Eliminate.expanded 要相应改为对每个已给的包分别使用 TestExtension。保持原载体和全部奇数号关系。R5WCodeSound.standard_wf 的完整模型取法仍可用于**标准数域**上的旧良序性。对于限制过的声明域，直接取子序的良序性，不用先证明新的模型类也有一个标准实例。

## 2. 签发的严格先后与单射

原时钟中发行点的严格号见 R5WClockRun.issue_schedule、R5WDescentGrid.gridIssue 及 R5WRegisterEquations.mother_prior。前两个独立结论不在新的执行中使用。母项读取在第三个结论中先于签发的论证，须由路径等式替换。mother_prior 的直接调用分别是 R5WRegisterEquations.kept_eq 和 R5WSelectionRun.Covers.run。后者的规则输入已经在本次签发前截断，必须按[签发 §4](issue_paths.md)再次说明两侧的路径读法相同。原义的 issueAbove 保留，涉及的严格号属于旧名字本身。

压缩最高一组时，时刻只保证在实用地址上单射。R5WChartGrid.events、stamped 和 via 都只需要这件事。另须注意下列几处。

* R5WChartDue.bare_read 第 60–61 行先写了任意地址 \(x\) 的单射结论。改成按 Longer 测试结果分支。真时只比较实际的空价事件，假时只比较 first。此时两次应用的地址均为实际地址。
* 同文件 paid_read 第 74 行、R5WLateRead.ev 第 103 行、R5WSelectionRead.paid_test 第 120 行及 read 第 133 行，都是两枚实有事件的比较。对于根本没有对应付费行的任意输入，不能调用一个全域的 stamp_inj。
* R5WChartPrefix 的 Common 需要共同事件上同一读口。它的来源 R5WChartBare.shared 取空的付费源与某一份真实价簿。它们只会在 0、1、2、4 行共用事件。因此允许改变第 3 行内名单。R5WReselectFull.full 的 refill 使用**同一个事件源**，并未重新计算名单。

## 3. 跨有限段的偏移

只有在先取图再取更大段时，NameSpace.moveUp 才能覆盖 NameCollapse.supply 与 ranked 使用的全部评分范围。NameLengths.finite_multiple 的有限倍数、NameMargins 的中间槽及 NameLargeSum 的两次抬头均取外部标准上界。NameWide.wide_product 虽含任意内部自然数，但 widen 只改最后一个序数位置。对所有这些函数的越界输入不要在原小段内赋予不存在的地址，可先按原头部上完整的数坐标计算关系，再在被使用的区间内读出目标层。

另外，分段公式中的 \(Q_v(s,x)\) 读作 [AuxQuery.query](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxQuery.lean) 所实现的 Joint.row，替换相应的行号并保持同一虚参数。该式在**所有等价的带点图代表中存在量化**，不能对代表 \(x\) 任取一份图便改为裸调用。第一行秩关系的公式亦须保留原来的最小性合取。对早行的查询无需同一行的守卫，对当前行仍用严格较早键守卫。
