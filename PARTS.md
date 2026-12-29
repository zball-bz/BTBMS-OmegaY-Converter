# 可直接套用的新增换算

整域候选的[最新说明](GENERAL.md)单独列出未决前提。下文侧重可独立推导的子族，另见[多次退父](full/return_rows.md)。

本页补充[主要结论](RESULTS.md)。讨论严格小于 \(M=(0)(1^{(2,2)(3)})\) 的标准 BT 与标准弱岩浆 ω-Y，采用无抽取规则。**所有等秩结论均为待独立核查的纸面推导。** 下面列出的范围不限制次数的上限；程序仍受整数和显式表长所限。

[同根多列和第二层的新结果](experimental/latest_sections.md)补充以下各节。包括一枚外名以后的序数次重复、不同次数和两处弱尾，以及用一整列串接根表的公式。目前的连续段为[第一枚双宿主及以下的全部标准项](experimental/delta_letters.md)。任意高度的[完整四位表](full/four.md)和[常前段](experimental/constant_path.md)也已接入两个默认方向。更一般的[严格递增词](experimental/positive_triangle.md)有单独的试算入口。

## 从短词入手

**每个合法四位词都有解。** 取 \(N=\binom{a+2}3,\ H=N-a+1\)。先用[总表](full/four.md)按第三数 \(b\) 与 \(a,H\) 的关系判行，再按地址读出末数。以前的单行规则仍给出直接写法和其中的局部解释。上端可以直接用 `four '5,34,*'` 查询。四位以后的延伸可见[低段串](full/lower_row.md)、[重复的两列组](full/lower_batch.md)和[带整额重复的前缀](full/plateau_head.md)。


* [任意三位词](experimental/three.md)完整覆盖 \(1,a,b\)，\(1\le b\le\binom{a+2}3\)，正反两个方向都可在压缩表上用整数二分。还可求每个三位母项的[第一层 Y 支](experimental/three.md#4-真支)，所用的是 Y 取支。比如 \((1,3,5)[n]\) 各位是开头为 1、3 的斐波那契型数列，长度 \(2+2n\)。其 BT 像可用[同次各组](experimental/fork_series.md)写出。\(n=1\) 时为 \((0)(1^{(2,1)},1)(2^{(3,1)})(3^{(4,1)},3^{(4)})\)。
* [四位词的一整行](experimental/tip_row.md)给 \(1,a,a+1,c\) 的全部情形。\(a\ge3\) 时 \(1\le c\le2a+1\)，\(a=2\) 时只到 4。前面三位相同，末位从 2 加到 3 时，BT 的第一非空列就要变。证明分别用[重新回根](experimental/tip_again.md)和[同值重复](experimental/repeated_tip.md)。后者还允许 \(a+1\) 在高点以后重复任意多次。
* [同根开新组](experimental/fork_forest.md)的式 (1) 另给一批四位词 \(1,a,b,c\) 在 \(3\le c\le a\) 的像。必须检查前面三位的分支类型。

| 标准 ω-Y | BTBMS（一基印法） |
|---|---|
| \(1,3,4,3\) | \((0)(1^{(2,1)},1)(2^{(3)})\) |
| \(1,3,4,4\) | \((0)(1^{(2,1)},1)(2^{(3,1)})(2)\) |
| \(1,3,4,5\) | \((0)(1^{(2,1)},1)(2^{(3,1)})(3)\) |
| \(1,3,4,6\) | \((0)(1^{(2,1)},1)(2^{(3,1)})(3^{(4,1)},3)\) |
| \(1,3,4,7\) | \((0)(1^{(2,1)},1)(2^{(3,1)})(3^{(4,1)},3^{(4)})\) |
| \(1,3,5,3\) | \((0)(1^{(2,1)},1)(2^{(3,1)},1)(1^{(4)})\) |

## 任意长的分叉

在两边用同一张参数表。以下公式内用零基父号。\(L_i=[x,x]^i,\ K_i(p)=L_i[x,p]\) 各为一枚高度；宿主 \(x\) 总随当前列变化。\(L_0\) 代表裸。用 \(\nu\) 表示每添一枚高度都先去掉严格更小的旧尾。

1. [主线](experimental/spine.md)是一串次数不增的分组或单数指令，支持任意多个不同次数，内层保留以前用过的外名。同次新组的 \(K_i(p')\) 胜过旧 \(K_i(p)\)，旧号被 \(\nu\) 擦去。下降到低次 \(j<i\) 时，旧 \(K_i(p)\) 则会在低次每一列的第一父上保留。这个区别在两侧都能有限反读。推导分为[同段、跨段的直接价格](experimental/spine_upper.md)和[反方向的旧名确认](experimental/spine_lower.md)。
2. [同一根重新分叉](experimental/fork_forest.md)允许前组完全结束后从相同的根开始。可重复同一组，或使用按参数下降的多组和普通叶。须保留到达末位后才打开的部分。其[反向比较](experimental/fork_forest_lower.md)比较整张剩余表，另用一个内部自然数表示还可重复的组数。
3. [任意长度的同根地址](experimental/fan.md)允许多对地址，既可在更晚处下降一层，又可引用原来在所用地址以外的早组末号。[降低主点的最后一格](experimental/fan_return.md)另覆盖一批控制从主点换到高点的情形，并给出若干真支的比较。仍有不能这样处理的地址，尤其是返回后还须复制更低部分时。
4. [早费用](experimental/early_prices.md)允许高点向后来者付给定纯头中的任一整价。[三点一组的情形](experimental/tip_again.md)则允许在前面有独立结束的高点组，这时早头可低于下一组的最高次数。两种接法的 BT 结果不同。

例如
\[
 (1,5,15,47,192,1087,7800)
 \ \longleftrightarrow\
 []\,[0^{A L_0}]\,[1^{K_2(0)L_1},0^{L_2}]\,
 [2^B]\,[3^{B K_0(3)L_0}]\,[4^{B K_0(3)},3] ,
\]
其中 \(A=K_2(0)L_2,\ B=A K_1(2)L_1L_1\)。同父的串指数是连续若干个槽。最后一列内的 \(K_2(0),K_1(2),K_0(3)\) 都能从输入的 Y 表恢复。命令如下。
 
~~~bash
python3 convert.py three 4,11 --compact
python3 convert.py tip-row 3,4 --compact
python3 convert.py y 1,3,4,4 --roundtrip
python3 convert.py bt '(0)(1^(2,1),1)(2^(3,1))(2)' --roundtrip
python3 convert.py tip-path '2/2,1/3,1' --compact
python3 convert.py spine '3,1,2/2,1,1,1/1,0,0' --compact
python3 convert.py fork-forest '1/1,1,1/0,0@2,1' --compact
python3 convert.py fan '2/0,3+2/0,3.1,2+1/0,3.1,2.2,1+0' --compact
python3 convert.py fan-return '2/0,2+1/0,2.1,1+0=2' --compact
python3 convert.py y 1,5,15,47,192,1087,7800 --roundtrip
~~~

## 在已有高点后接入低层材料

[双裸字母](full/double_code.md)将一件 ε 项按根块切割。可在已知的高前缀后面接入一批较低字母，其所用普通 ε 叶只需递归解一次。依据是[自然性区间引理](full/template_natural.md)第 4 节。用 \(\varepsilon_i\) 作待重标的名字时，算法先把它们缩成连续有限编号，换侧后再装入真实对应项，次序只对实际出现的有限叶表作比较。

* [普通行的整片改写](experimental/color_normal.md)配合[无标记的任意行数](experimental/pure_front.md)，把自然双射推广到 \(b_Y=(4,9)\) 以前。
* [含普通序数行的改写](experimental/color_forest.md)给出[闭高度以前的所有双裸字母](experimental/closed_front.md)，上端 \(D_Y=(4,9,14,16)\)。
* [闭高度以后的区间](experimental/open_front.md)再给出到 \(F_Y=(4,9,14,17,8)\) 的闭字母段。这张表的作用包括在任意可解高前缀后面使用这些低字母，故其中真正装入的 ε 数并不要求低于 \(F_Y\) 对应的实际点。

* 继续经[含早名](experimental/outer.md)、[复合行](experimental/eta138.md)和[共享叶](experimental/cold_letters.md)，到[第一枚双宿主](experimental/delta_letters.md)为止。最后一篇使用的实际端点和相对字母要区分开，后者为 \((4,9,22,35,41)\)。

## 如何判断哪些还没有结果

先用标准输入调用转换器。仅当输入被双向规则接受时才读等号。未命中可用 `locate-y` 或 `locate-bt` 读严格界。驱动程序的候选开关会试未证的式子，报告中的结论不依赖它们。不能从若干严格保序、共尾的参数族或同一组输入的成功往返推出全域结论。
