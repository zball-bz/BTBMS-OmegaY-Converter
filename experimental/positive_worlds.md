# 有限带中的复制只须携带已经知道的正边

本篇处理[反向应答法](fair_labels.md)中容易误读的一项计算要求。所用的无限关系可以只半判定。「查询它在当前有限集上的所有真值」并不是有限算法。下面给出可执行的正边版本的基本操作。其余调用如何仅使用这些正边见[有限记录核对](finite_audit.md)。

取键长 \(k>0\)、带数 \(r>0\)，载体 \(X\) 取[固定有限带公正序](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/FairOrder.lean)。它是自然数上的可判定线序。取 [FairReflect](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/FairReflect.lean) 的正图，按 [Saturation](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Saturation.lean) 先与所有低带满价边求交，再在每个键上取非空路径闭包。所得 \(R\) 是强表。它在给定键上的正例可枚举，因为原图边有出现阶段，所取低带只有有限多个，路径也只有有限条边。无须知道原图上一个负例是否永远不变。

## 1. 有限记录

区域 \(w\) 按 [CompTable.World](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompTable.lean) 的有限几何数据给出，点集 \(S_w\) 有限，端点 \(b_w\) 在它以上。为每个区域另存一个有限边集 \(E_w\)。只许存真实的 \(R_i(t,x,y)\) 正例，同时存出现或路径证书。允许的 \(x,y\) 在 \(S_w\cup\{b_w\}\)，键 \(t\) 的有限坐标全在 \(S_w\)，且在 \(x\) 处合格。带号和键长都固定，因而可能的记录集合有限。把已知边对合格的较低价格向下封闭，同一价取传递闭包。真实性由强表保证。

读一份旧记录的正例，可以给出后续动作的证书。没有记录的边**不得当作假边**。区域之间的保留要求只对已有记录量化，后面可以继续增补已证正例。

## 2. 反射

若有一枚实记的控制 \(R_i(q,c,b_w)\)，对 \(S_w\) 要求严格递增映射 \(f\)，像在 \(c\) 以下，\(c\) 以前不动。需要保留两类边。

1. 旧内部边连同键中的有限坐标一起按 \(f\) 搬动。
2. 以 \(b_w\) 结束且更便宜的边，左端和键按 \(f\) 搬动，右端改为 \(c\)。

两份需求均由 \(E_w\) 直接列出。并行枚举有限像点组，检查可判定的比较要求，再为全部目标边求正例证书。存在性可直接用 [supported_reflect](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompTable.lean)，因为它对比 \(E_w\) 更大的集合给出见证。枚举故必停机。新集只记录实际要求及其闭包。无需判断所选映射是否还保留了未登记的边。对 \(c\) 左侧保持恒等、其余像低于 \(c\)，所以 \(f(x)\le x\)。

## 3. 次级预留

在 [Allocation.slots](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Allocation.lean) 的前提下，给早于 \(x\) 的有限集 \(S\) 与指定长度 \(m\)，求严格递增的 \(m\) 个新点。它们要晚于 \(S\)、早于 \(x\)，按给定的次级价指向 \(x\)，相互间也有该价关系。任一旧的指向 \(x\) 的已登记边还要能把末端改为任一个新点。

同样只列出已登记的需求，并行枚举点组及全部正证书。上面的引理保证成功。这里同时取得所有 \(m\) 个点，故之后把第一个留作付款预留，把下一组作为新名字的槽时，所需的逐项关系都保留下来。


## 4. 组合和接口边界

限制到一组保留点时，取端点与键中实号都仍在允许域中的记录。两个已给的保留映射复合，第一份映射产生的所有被保留边已经是中间区域的实记，所以第二份映射能继续使用它们。若两个副本需叠合且其位置与槽符合 [CompOverlay](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompOverlay.lean) 的几何条件，则两份在新区域里仍合法的正边可以取并再闭包。给定跨越两份图的有限项额外正要求，若已由强表中的原有边和预留引理推出，亦可按同一正例枚举补入。不能在没有存在性证明时要求自动补入。

这解决了对**已给有限记录**的保留、反射、预留问题。若一个编译过程只通过这些有限接口传递正要求，并在每次打开闭包时仍只按其捕获的有限记录要求保留，就可以取公正表为底层，无须一个判定全部 \(R\) 的算法。原始 [CompGood](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompGood.lean) 的契约却对所有允许的未来场景量化，因此必须在这种有限语义中重证契约的启动、搬动和调用，不能只把公正表替换成某个固定的有限阶段。
