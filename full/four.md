# 全部四位标准词的双向公式表

在本稿中，“对应”指在两边**整个**标准域内等秩。高位证明是用已有构造层、首切和反模型引理进行的纸面研究推导。最需要再审的是[实际触发和首改善](../experimental/paid_boundary.md)及[零次的静态问答](../experimental/zero_table.md)。不把下文有限程序的成功冒充等秩证明。

## 1. 入口

给 \(1,a,b,c\) 写
\[
             N=\binom{a+2}3,\qquad D=a-2,\qquad H=N-a+1.
\]
\(a\ge1,\ 1\le b\le N\)。先由下面各行求出的最大末数 \(T(a,b)\) 判 \(1\le c\le T(a,b)\)。[程序](four.py)的 Four(a,b,c).form() 直接给压缩的 BT 表。所有公式在真实各位置以零基父号写，程序打印改为一基。

下段 \(c\le b+1\) 全按[四位下段](four_words.md)。以下只列高于该段时的规则，但各行上限包含下段。先取第一条适用的条件。

| 输入 | \(T(a,b)\) | 算法与证明 |
|---|---|---|
| \(b<a\) | \(\binom{b+2}3-b+a\) | [不增前缀后任加一位](../experimental/descending_row.md) |
| \(b=a\) | \(b\) | 同上，紧邻返回已限制住下一位 |
| \(b=a+1\) | \(2a+1\)，\(a=2\) 时是 4 | [第一紧邻行](../experimental/tip_row.md) |
| \(a=2,b=4\) | 8 | [低段](../theory/README.md)；末数 6、7、8 在 \((0)(1,1)\) 以后分别接 \((2,1),(2,2)\) 或改第二列为 \((1,1,1)\) |
| \(a+2\le b<H\) | 下节式 (1) | [第三位正出价](../experimental/paid_four.md)，[反向](../experimental/paid_lower.md) |
| \(b=H\) | \(P_D(4)\mathbf1\) 的第 4 项 | [第一复制点整行](../experimental/ridge_line.md)及[任意多份](plateau.md) |
| \(H<b\le N\) | 下节式 (2) | [直接用户](../experimental/direct_user.md)及第 3 节 |

\(a=1\) 时只有 \(b=c=1\)。\(P_D\) 的公式在[共同质量矩阵](chain_mass.md)。用这些整数算法不必把双宿主的连续纯列逐列写开。

## 2. 两段最高末数

在 \(a+2\le b<H\) 时，从[三位表](../experimental/three.md)只用带余除法及二分得 \(i,j,k\)。位置 \(p,g,z\) 是 0、1、2。记 \(P_i=(p,i)\)，\(\eta=P_j\) 或 \(P_j(g,k)\)，取决于 \(k=j\) 或 \(k<j\)。前三列为 \(()\)、\((P_D)\)、\((P_i,\eta)\)。最大允许的第四列为
\[
     (P_i,\eta,\tau),\qquad
          \tau=\begin{cases}
                      (z,D)& i<D,\\
                      \eta[g\mapsto z]&i=D .
                 \end{cases}                                      \tag{1}
\]
用[原生质量](weak_y.py)或[整数段](polynomial_y.md)取其末值。原始第四列的最右最高号及其接缝由[实际查价](raw_steps.py)直接给出。

当 \(b=H+1+t\)，\(0\le t\le D\)，前三列末行为 \((P_D,(g,t))\)。第四列上界是
\[
                          (P_D,(g,t),(z,t)).                     \tag{2}
\]
\(t<D\) 时把第三位加一，按 \(g\) 取支，产生本列后又产生这一上界。\(t=D\) 时仍在第二位的同次复制段内，下一预测就是 (2)。\(t=0\) 亦成立。每一行都由降低最后一个整数取得全部较小正值。

## 3. 上段的读写顺序

**有旧根。** 用 (1)。若 \(i<D\) 且第四格在 \(z\) 已是自由号，按[次数主线](../experimental/spine.md)写；若 \(i=D\) 且在 \(z\) 把自付提高到早 \(\eta\) 以上，按[第二次自付](../experimental/fork_rows.md)及[最高组](../experimental/crest_fork.md)写。其它全部在[计价稿](../experimental/paid_four.md)式 (1)–(5) 中。反向所用的是[对同一父的分段界](../experimental/paid_profile.md)、[末切的实际转移](../experimental/paid_boundary.md)、[同额和变额两种交接](../experimental/paid_handoff.md)及[依控制位置分类](../experimental/paid_lower.md)。三位表里以 \(J_k\) 结束的一枚未用叶，在这里有了正出边，要恢复为实字 \(K_{k-1}(g)\) 和它的实际余串。特别需要这一改变的早例子是 \(1,4,11,13\)。

**两个直接根。** 用 (2)。写 \(H_p=P_D,\ J=H_p(g,0)\)，再取第四列 \((u,v,h)\) 和其最右最高号 \(s\)。

* 当 \(t>0\)，先截出[最后一数的局部同构](copied_digit.md)，使用 \(\Theta=(D,t)\)，复制数为 0。该段最高以后还有 \(t+1\) 个末数，令第一个的号码为 0，依次用对角点 \((D,t,r),0\le r\le t\)。\(t=0\) 时最高末数本来就是 \((D,0,0)\)。
* 余下 \(s=p\)，按 \(h<J\) 与否用[低费根复位](../experimental/direct_shadow_root.md)或[第一根重开](../experimental/direct_pivot.md)。
* \(s=g\)，若 \(h<J\) 用[双根的旧低格](../experimental/direct_shadow.md)。其余若 \(v\le H_p\)，用[第二根复位](../experimental/direct_gate.md)，先在位置 \(g\) 取 \(v\) 的严格前驱。若 \(v>H_p\)，按 \(h=H_p\) 或 \(h<H_p\) 用[第一整价](../experimental/direct_hot.md)或[直接真延长](../experimental/direct_seam.md)。后一种取 \(h\) 里紧接 \(H_p\) 的 \(g\) 次数，无该对就用 \(D\)，是否还有 \(z\) 的自付末次也按实际地址读入。
* \(s=z\)，把 \(h\) 改为在 \(z\) 的严格前驱，以 \((g,t)\) 为第二根控制价，用上一项相应的相邻上端。这里的取上确界已分别由完整同胞或末次同号重复给出。
* 以上各式在 \(t=0\) 时按[末次零](../experimental/direct_zero.md)和[一次静态见证](../experimental/direct_zero_lower.md)处理。一种等价的整数实现是用形式参数 1 写各列，把原来整额以后一笔本地 \(K_0\) 加裸的地方删去该 \(K_0\)。实际第四列读数、地址前驱和 Y 端取支的参数仍然是 0。

例如 \(1,4,18,88\) 对应 \((0)(1^{(2,2)(2,2)},1)(2^{(3,3)(3,3)},1)\)。其它三个较高的演算入口为

~~~bash
python3 convert.py four '4,11,13'
python3 convert.py four '4,19,97'
python3 convert.py four '5,34,*' --compact
python3 convert.py four-bt '(0)(1^(2,2)(2,2),1)(2^(3,3)(3,3),1)'
~~~

## 4. 反向及验证

给定压缩 BT 表，从第二列首字 \((d,R)\) 读 \(a=d+2+[R\ne\varnothing]\)，若第二列空则 \(a=1\)。在该 \(a\) 下用三位表取不大于输入的最后一个 \(b\)。然后在 \(1,\dots,T(a,b)\) 中二分 \(c\)。每一步只比较压缩列，最后逐字重新作完整比较。不相等时该式不配四位词，仍可能配任意其它长度的词。可按这一规则反读，因为若各行两向论文成立，完整序的秩相等推出全部四位像的严格顺序。至于**单独**判断读写公式的字面碰撞，下列计算没有在符号上取秩作比较。

~~~bash
for a in 1 2 3 4 5 6 7
do
    python3 -m full.four_checks "$a" 1
done
python3 -m full.four_checks large 6
python3 -m full.four_checks large 15
~~~

[枚举程序](four_checks.py)检验每行上端和再加一的标准性，逐个检查输入、输出的原生标准性、在整张表中严格递增、两向反读及与默认程序的一致性。程序没有把默认程序当作独立的数学来源。取 \(a=1,\ldots,7\) 有 210 行，各有 1、16、136、789、3,497、12,680、39,376 个输入，合计 56,495 个。两个大次数参数各另做 69 次压缩核对。任意 \(a\) 的 \(c\le b+1\) 段还有[单独的大数检验](four_words.md)。

即使四位全表成立，也没有因此解决所有输入。例如 \(1,4,6,7,8\) 和 \(1,4,6,7,9\) 使用此处没有涉及的更多次早价。对严格递增词的更一般尝试见[正三角算法](../experimental/positive_triangle.md)。

