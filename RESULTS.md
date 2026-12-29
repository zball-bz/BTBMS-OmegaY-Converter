# 在 ω-Y 极限以下定位 BTBMS 项

整域候选的[最新说明](GENERAL.md)单独列出未决前提。下文侧重可独立推导的子族，另见[多次退父](full/return_rows.md)。

[同根多列和第二层的新结果](experimental/latest_sections.md)补充以下各节。包括一枚外名以后的序数次重复、不同次数和两处弱尾，以及用一整列串接根表的公式。目前的连续段为[第一枚双宿主及以下的全部标准项](experimental/delta_letters.md)。任意高度的[完整四位表](full/four.md)和[常前段](experimental/constant_path.md)也已接入两个默认方向。更一般的[严格递增词](experimental/positive_triangle.md)有单独的试算入口。

## 一、要计算什么

固定 \(M=(0)(1^{(2,2)(3)})\)。写 \(\rho_B(b)\) 和 \(\rho_Y(y)\) 为两套标准式中严格小于该式的所有项的序型。在当前问题中两个域的序型一致，见[已知等式](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WEquality.lean)。因此每个标准输入恰有一个答案。如何用有限算法取到它，还需要逐项的结构信息。

本次采用三个彼此独立的检验。

1. 真支使用各自定义的完整复制数。标准项比较使用各自的语法序。对非标准 Y 词，先按原始树算秩，或者使用[规范化定理](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/tree/main/omega-y/normalization)。
2. 一个具体的配对至少需要两向秩界。把若干支按相同下标画成对应表、数值正规化后得到彼此接近的形式、或在子序里保序，均不提供另一方向的秩界。
3. 最终计算只做有限表和整数运算。证明下界时使用模型、超积、良序和旧序数闭包，程序不去计算这些对象。

本目录以[原生 BT](low/native_bt.py)、[原生 Y](full/weak_y.py)为核。程序 [convert.py](convert.py) 已实现以下各双向公式，正文中的等式均按相应纸面稿理解。此前研究目录里有许多未采用的公式。下文给出会区分它们的高位结果。

**新增结论**见[独立补篇](PARTS.md)。其中的[三位表](experimental/three.md)覆盖所有合法第三项。[四位表](full/four.md)覆盖 \(1,a,b,c\) 的所有行，含每行最后一个合法数的读法。[主线](experimental/spine.md)给出了把多组叠在不同次数上时旧父号的保留规则，[重新开组](experimental/fork_forest.md)则允许直接回到同一根。第十节中的整段字母现在也扩展到[双宿主界内的整段](experimental/delta_letters.md)。

## 二、对角点和每条真支

公式内父号从 0 起，展示的 BT 数值从 1 起。令
\[
 \Delta_x=[x,x],\quad L_j=\Delta_x^j,\quad I=[x],
 \quad K_{d,p}=L_d[x,p].
\]
这里 \(x\) 在每一次出现时取该槽的真实宿主。\(L_j\) 是一个高度，里面有 \(j\) 列，\(L_0\) 为裸槽。令 \(C_\Lambda\) 表示按有限弱降自然数串 \(\Lambda\) 依次取 \(L_j\) 所得的多笔费用。\(G(\Lambda,r)\) 是空根后接 \(r\) 个普通列，每列向紧前号支付 \(C_\Lambda\)。

设 \(D(\Lambda)\) 为 \(|\Lambda|+1\) 列的 Y 祖先表，其中 \(e(i,j)=(i,\Lambda_{i+1})\ (i<j)\)，次数串下标从 1 起。令 \(T(\Lambda)\) 为 \(G(\Lambda,1)\)；若最后一个次数 \(e>0\)，将最后一笔 \(L_e\) 截到 \(L_{e-1}I\)。空串时两边都约定取一个根。

对非空 \(\Lambda=P^\frown e\)，取
\[
       t_{\Lambda,r}=D(\Lambda^\frown0)[r],\qquad r\ge0 .
\]
则
\[
 t_{\Lambda,r}\ \longleftrightarrow\
 \begin{cases}
 T(\Lambda),&r=0,\\
 G(\Lambda,r+1),&r>0,\ e=0,\\
 G(\Lambda,r-1)\,[ (r-1)^{C_P},(r-1)^{K_{e-1,r-1}},(r-1)^{L_{e-1}I}],
                         &r>0,\ e>0 .
 \end{cases}                                                       \tag{1}
\]
\(p^{C_P}\) 的意思是逐笔都付给 \(p\)，若 \(P\) 为空就整段略去。空次数串的 \(t_{\varnothing,r}\) 是 \(r+1\) 个独立根，配 \(r+1\) 个空列。

末次为正的 \(D(P^\frown e)\) 的第 \(j\) 支本身是 \(D(P^\frown(e-1)^{\times j})\)。所以 (1) 已把**每个对角点的每一条直接 Y 支**也标定。关于最低的一组单点，尤其有
\[
                  (1,e+2)\longleftrightarrow
                              (0)(1^{(2,2)^{e-1}(2)}),\quad e\ge1.
\]
随 \(e\) 增大，两侧分别共尾。

推导分见[上界和连续分区](experimental/cnf_upper.md)、[末次为正](experimental/seed_spectrum.md)、[末零](experimental/seed_successors.md)、[任意正末次复制](experimental/copies.md)和[任意末零复制](experimental/copies_zero.md)。[Point](experimental/diagonal.py) 可从两边直接认出参数。任意标准项都可以有限地给出夹住自己的相邻两个 \(t_{\Lambda,r}\) 及另一侧的对应，见[区间算法](full/calibrated.md)。

## 三、复制点之间有新的分界

取 \(e=d+1\ge2\)，给定 \(r\ge0,\ 1\le k\le d\)。把 (1) 的 Y 词写成 \(t=(t_0,\ldots,t_n)\)，从 0 起，故 \(t_0=1\)。只用加法、乘法及有限串接，令
\[
   u_i=1+\sum_{j=0}^it_j,\qquad
   z_k=2u_n-u_{n-1}-(r+1)(d-k).
\]
[活跃点推导](experimental/active_points.md)得到的整族为
\[
 \boxed{
   (t_0,\ldots,t_n,t_n+1,u_0,\ldots,u_n,z_k)
        \ \longleftrightarrow\
   G(\Lambda,r)\,[r^{C_P},r^{K_{d,r}},r^{L_k},r].
 }                                                               \tag{2}
\]
左边最初的 \(t_n+1\) 是在原有 \(t_n\) 后面**添一位**。这一点若漏掉，就不能直接作为标准词。右边最后的 \(r\) 是另付的裸槽。

**反算。** 在 BT 侧从第一非纯高和此前的纯高，或从开头连续的完整列，得到 \(\Lambda,r\)。在 (2) 的最后一列，倒数第二笔的纯次数给出 \(k\)。Y 侧先取所在的 (1) 区间，重造 \(t,u\)，用末位解 \(k\)。两向都核验整项。程序入口是 [Active](experimental/active_points.py)。

例如 \(\Lambda=(2),r=1,k=1\)。此时 \(t=(1,4,17)\)，\(u=(2,6,23)\)，故 \(z_1=40\)。式 (2) 的结果为
\[
   1,4,17,18,2,6,23,40
        \longleftrightarrow
    (0)(1^{(2,2)(2,2)})(2^{(3,3)(3,2)},2^{(3,3)},2).
\]
最初按九位词外推 \(M[1]\) 的方案因此严格过大。即使不使用 (2) 的上界，只用[八位词下界](experimental/a_exact.md)，这一排除仍然有效。

**方法中真正有用的分辨。** 六位词在正规化前是 \(X=(1,2,d+5,d+8+k)\)。它取正支后呈现多对 \(q_i,g_i\)。主点 \(q_i\) 在自己的高孩子 \(g_i\) 上付到 \((q_i,d+1)\)，向后来各对只付到 \((q_i,k)\)。\(g_i\) 向后来点仍有最低正行。这条弱出边使原来的孤立叶替换失效。[上界](experimental/ledge_ceiling.md)按哪个高孩子仍在当前底祖先链上决定是否使用早名，不能只按看见多少个高标计数。更长的情况有[实际失败轨迹](experimental/active_legacy.py)。

反向用[单点边界](experimental/v_boundary.md)。只需要保住每一次关键付款**严格以前**的择优输出，在该次付款上有资格充当候选就够了。用 [BT 末键的连续满额长度](experimental/v_exact.md)作优先值，跨过这次付款就迫使下一次的长度严格更小。在八位词情形再加一层较早的闭包，专门处理最后仍须指向的那一个父号。完整推导分别见[六位词](experimental/v_exact.md)、[两个不同次数](experimental/v_pair.md)、[八位词](experimental/a_exact.md)和[任意正前缀](experimental/active_points.md)。

**原始支和标准支的区别。** 记 \(G_j\) 为一空根接 \(j\) 个普通列，普通列向紧前父 \(p\) 支付 \(K_{d,p},L_k\)。\(X\) 的第 \(j\) 条原始支，\(j\ge1\)，与下式对应，
\[
               G_j\,[j^{K_{d,j-1}},j^{L_d I}].
\]
这严格夹在 \(G_j\) 和 \(G_{j+1}\) 之间。[每支的证明](experimental/v_pair_branches.md)对每个 \(j\) 独立比较上下界。仅用母项等秩推不出此式。

## 四、同值重复与孤立高叶

写 \(a=d+3,\ J=L_d I\)，\(d\ge0\)。有
\[
 \begin{aligned}
     (1,a^{\times s})&\longleftrightarrow
                  []\,[0^{J(1)}]\cdots[0^{J(s)}],\qquad s\ge1,\\
     (1,a,a+1)&\longleftrightarrow [\,]\,[0^{J(1)}]\,[1].
 \end{aligned}                                                     \tag{3}
\]
第一行所有标列都向最初空根付款。第二行是第一行的上确界。更一般地，在第一行与下一行重复数之间，可同时代入任何弱降次数串 \(\Gamma\)，最大次数至多为 \(d\)。Y 一侧在 \(D(\Gamma)\) 的每个位置 \(p\) 后附上 \(s\) 枚直接的 \((p,d+1)\) 孩子，末位除外。这些孩子在以后列的分量都是底。BT 一侧在第一行右端后，接 \(T(\Gamma)\) 的第二列，仍付给初始空根，并按真实宿主重编号。空 \(\Gamma\) 单独约定为第一行。公式的上下界见[重复串](experimental/dormant_lower.md)、[带标对角](experimental/dormant_diagonal.md)、[第一轮选择](experimental/marked_choice.md)和[全零尾段](experimental/marked_zero.md)。

这里的难点是，最初只能在 \(J\) 以下写有限多个 \(L_d\)，需要写几笔依赖前一轮的答复。每看到一次这种答复，就可以放弃一个旧后段，消费一枚孤立孩子，得到刚刚需要的长串。[释放构造](experimental/dormant_ports.md)把这些相互依赖的选择放到同一个模型中。与第三区别在于此处不能同时保留整片旧后段。

## 五、任意多列直接向根付款

设 \(S=(W_1,\ldots,W_l)\) 为非增的非空词表。各 \(W_i\) 都是非空弱降的自然数串，表中各行允许不同。BT 取一空根，随后每列独自使用 \(T(W_i)\) 的第二列，所有外父都是初始根。Y 端在已有位置上按下面的方法写子树，初始在根 0。

按首次数 \(e\) 从大到小分组。把较高组的所有**完整原词**记成 \(A\)，把当前组长度大于 1 的原词删去首数后记成 \(R\)。若 \(R\ne()\)，先写一枚直接付 \(e\) 的孩子，在该孩子上递归处理 \(A^\frown R\)。随后为本组每个单字词 \((e)\) 各写一枚直接叶。直接付 \(e\) 的孩子在父 \(p\) 处付 \((p,e)\)，更早部分抄父列，间隙全空。递归的总词长严格下降。最后解码整张 Y 表。逆向在同一次数下剥出第一枚非叶，核对它内部较高部分正是此前已读出的整张表，余下各词补回首次数即可。

例如
\[
 \begin{array}{l}
 (0)(1^{(2,2)(2,2)(2,2)},1^{(2,2)(2)})
       (1^{(3,3)(3,3)},1)(1^{(4,4)},1^{(4)})\\
 \hspace{1.5em}\longleftrightarrow
       (1,5,34,4,21,150,18,3,12,69,11,52,330,49,10).
 \end{array}
\]
这把上节的同值、分档高叶和末裸同胞统一了。相邻行下标的首差可在更早位置，因而反向需要检查换轮时重复使用的时钟。[原生表和上界](experimental/flat_words.md)、[分期下界](experimental/flat_lower.md)、[时钟换轮](experimental/flat_relay.md)、[同胞极限与区间](full/flat_cuts.md)分别说明。更深的树及其适用条件见第九节。

## 六、两种能递归使用的闭高度

令 \(d\ge1,\ a=d+3,\ h=1+(d+2)(d+3)(d+7)/6,\ m=d+5,\ n=m+h,\ u=n+h-2d\)。写 \(K=K_{d,0}\)。有
\[
 \begin{array}{rcl}
 R=[][0^K]&\longleftrightarrow&(1,a,a+1,2,m,d+8,d+10),\\
 R'=[][0^K,0^K]&\longleftrightarrow&(1,a,h,h+1,2,m,n,u,u+2).
 \end{array}                                                       \tag{4}
\]
这里右边都是标准词。更强的是它们之前的两种材料装入。设 \(T\) 是薄森林，表示 \(\beta\)，\(B\) 为表示 \(1+\beta\) 的标准 BT。用 \(L_d\psi(B)\) 将材料挂入 \(d\) 枚双列以后，各空根改成一枚裸宿主，内部父号按真实偏移改号。有
\[
 \begin{aligned}
   [\,][0^{L_d\psi(B)}]&\longleftrightarrow
         N\big((1,2,m)^\frown (T+d+7)\big)&&(\beta<\rho_B(R)),\\
   [\,][0^K,0^{L_d\psi(B)}]&\longleftrightarrow
         N\big((1,2,m,n)^\frown(T+u-1)\big)&&(\beta<\rho_B(R')) .
 \end{aligned}                                                       \tag{5}
\]
\(N\) 是普通同秩标准化。有限 \(\beta\) 多一枚空根，无穷 \(\beta\) 原样装入。每侧都能提取不超过输入的最大 (5) 左端点或右端点的下标。这个下标的秩严格小于输入，因而可以在它上面递归继续换算。程序和标准词的直接读法见[闭材料](full/closed_fees.md)。

(4) 中的两条真基本列都能逐支夹逼。以 \(d=1\) 的单笔为例，令 \(B_0\) 为两个空根，\(D(B)=[\,][0^{L_1\psi(B)}]\)。令 \(V_j=D^{j+1}(B_0)\)。则 Y 的第 \(j\) 支恰与 \(V_j\) 等秩，并且
\[
                         R[j]<V_j<R[j+1].
\]
关键操作是先让材料真正降到一个较小森林再加一根。在第二份中使用这最后一根，第一份中保存原来的全部右段，代价只是丢掉一个备用末位。如果直接保留到末位会增秩。[插入引理](experimental/pocket_insert.md)给出所需的修正与具体反例。[单笔上界](experimental/p_price.md)、[单笔反向](experimental/pocket_lower.md)、[两笔上界](experimental/p2_price.md)、[两笔反向](experimental/shared_lower.md)给出推导。


## 七、更靠近纯双列的分界

除了式 (2) 的主分界，可以在第二个活跃次数 \(k\) 后接任意弱降内串 \(\Gamma\)，其中 \(\max\Gamma\le k\)。BT 在式 (2) 的末裸前增加 \(C_\Gamma\)，还可在正末次时将最后一枚纯高截成相应的 \(J\) 并撤去末裸。Y 侧用[同高的第二次数串](experimental/relay_rows.md)和[较低活动档](experimental/subrelay.md)。特别是**每个正末次复制点的每条正 Y 支**都能计算。末次为一时改用[多裸稿](experimental/zero_layers.md)。例如
\[
 \begin{aligned}
  1,4,17,77 &\longleftrightarrow
       (0)(1^{(2,2)(2,2)})(2^{(3,3)(3,2)},2^{(3,3)(3)}),\\
  1,4,17,76 &\longleftrightarrow
       (0)(1^{(2,2)(2,2)})(2^{(3,3)(3,2)},2^{(3,3)},2^{(3,3)},2).
 \end{aligned}
\]
第二行是第一行 Y 的第 1 支，严格夹在对应 BT 的第 2、3 支之间。

## 八、每一笔都写满，以及其下各支在什么位置

取非空弱降正次数串 \(\Lambda=P^\frown(d+1)\)，\(r\ge1\)。\(G(\Lambda,r)\) 表示第二节定义的整行，每一列都向紧前号完整支付 \(C_\Lambda\)。取 \(T=t_{\Lambda,r}=(T_0,\ldots,T_n)\)，计算
\[
 a_i=1+\sum_{h=0}^i T_h,\qquad
 z=2a_n-a_{n-1}-(r+1)d,\qquad b=z+1+T_{n-1}.
\]
则
\[
 \boxed{G(\Lambda,r)\quad\longleftrightarrow\quad
                (T_0,\ldots,T_n,T_n+1,a_0,\ldots,a_n,z,b).}           \tag{6}
\]
例如
\[
 \begin{array}{l}
 (0)(1^{(2,2)})\leftrightarrow 1,3,8,9,2,5,13,21,25,\\
 (0)(1^{(2,2)(2,2)})\leftrightarrow 1,4,17,18,2,6,23,38,43,\\
 (0)(1^{(2,2)(2,2)})(2^{(3,3)(3,3)})
          \leftrightarrow 1,4,17,77,78,2,6,23,100,174,192 .
 \end{array}
\]
特别地，用户所给上端 \(M\) 的**每一条** BT 支都已定位。把 \(\Lambda=(d+1),r=1\) 代入即可。此时还可以免去对角表计算。式 (4) 的两笔外名词把最后一个数 \(u+2\) 换成 \(u+d+4\)，就是 \(M[d]\) 的标准代表。该式包括 \(d=0\)。

**真支之间的差。** 记 (6) 右边为 \(X\)，\(s=r-1\)，\(L=L_d\)，\(K_s=L[x,s]\)。给高度词 \(U\) 作一层包装 \(\Phi_s(U)=L[x,s^{C_P},s^U]\)。这里第一裸及所有对 \(s\) 的付款处在同一内列，所有高度以各自宿主号重读。以一字词承接每次输出，得
\[
     X[N]\quad\longleftrightarrow\quad
      G(\Lambda,r-1)[s^{C_P},s^{\Phi_s^N(K_s,L I I)}].              \tag{7}
\]
原 Y 的末三位 \((a_n,z,b)\) 连同此前的 \(a_{n-1}\) 先换成第一组三位 \((a_{n-1},a_n,z)\)，随后再写 \(N\) 组三位，每组在上一组上同时加 \(b-1-a_{n-1}\)。例如
\[
    1,4,17,18,2,6,23,38,42,59,74\longleftrightarrow
               (0)(1^{(2,2)(2,1^{(4,4)(4,1)},1^{(4,4)(4)(4)})}).
\]
(7) 严格在 BT 侧 \(G[N+\epsilon]\) 与 \(G[N+1+\epsilon]\) 之间。只在 \(P=(),d=0\) 时 \(\epsilon=1\)，其余取零。再在 (7) 右侧最内的 \(K_s\) 后换成非增闭材料列，甚至可以用材料自身的双向换算递归求值。每一层的上端是最内两笔取 \((K_s,K_0)\)，Y 端在 \(X[N]\) 后添末数字加二。\(K_0\) 确实写整个表的第一根。

**证明关键。** (6) 去冠后每条支是很多套三列，套与套之间仅有最低行。一个方向把后两列的实际内容放到同一个 BT 标点的第二笔高度里，下一套又进它的内层。后来有付款跨出内层时，只能在已有完整早列和可达查询的条件下写回。反向固定一条 BT 支，按连续给同一个父的累计价分为有限层，取第一个出现降列的层号。这一层的时钟只需用前一层的良序定价。在 Y 的后一组先检验该良序，失败就留下反例，把尚待检验的最大层号严格降低。成功后，比较证书只需全局表的两份批量读数，可以在仍然保留前一组的条件下检验一次最小遗漏。这一步避免了给 Y 再加一串普通右哨而只能得到较宽的上界。

单列用[同源分组上界](experimental/m_scale.md)、[定价的第一坏层](experimental/m_filter.md)、[三列组](experimental/m_groups.md)和[零档补证](experimental/m_zero.md)。任意前缀及重复数用[两端读法](experimental/pure_rows.md)、[真覆盖](experimental/pure_upper.md)、[末标记](experimental/pure_lower.md)、[各支换算](experimental/m_multi.md)以及[任意层的闭材料](experimental/m_payload.md)。

## 九、直接树和第一次换父

式 (3) 及第五节都可以让各个孩子有另一个非空后体。令 Y 的直接边为在母点以前照抄，在母点 \(p\) 上取 \((p,k)\)，随后到孩子以前全空。[直接树](experimental/direct_words.md)的反读将这样的单根标准树变成一张 BT 表。一个有孩子的位置向母点付完整的 \(C_W\)，一枚叶付 \(T(W)\)。各组按次数词和后体不增，后体词严格高于其母的词，并且整个后体不大于同一组中在它以前的严格高词首段。详见[覆盖](experimental/direct_cover.md)及[反向秩界](experimental/direct_lower.md)。程序也计算[直接树的上确界](experimental/direct_bounds.md)。

同列中允许换父时，另有以下结果。第一式用[四点组](experimental/single_packet.md)和[多层补写](experimental/packet_cover.md)，第二式用[同一实父](experimental/low_fork.md)。
\[
 \begin{split}
 [\,][0^{K_0},0]&\leftrightarrow
       (1,d+3,d+4,2,d+5,d+8,d+10,4,d+9,d+14,d+17,d+14),\\
 (0)(1^{(2,1)},1)(2^{(3,1)},2)&\leftrightarrow (1,3,6).
 \end{split}
\]
第一式使用任意 \(d\ge0\)。第二式的第一条真支只有一向界，不能直接把母式等号逐支套用。

## 十、程序可以继续到哪里

除了上述点，可以对完整初段和高点上的一些任意长后缀做准确换算。组合程序先作序数和与幂的分解，再对 ε 点作[双裸码分解](full/double_code.md)。若前缀和较小的 ε 叶都有解，两块已证的字母区间可以在任意高起点上使用。一个例子是
\[
 \begin{split}
  &(1,4,2,6,4,9,14,16,4,8,4)\\
  &\qquad\longleftrightarrow
       (0)(1^{(2,2)(2)})(1,1)(3^{(4,1)})(1,1)(5,5,5)(1,1).
 \end{split}
\]

另一条路线是对弱区拆出的名字作任意保序替换，保留根部结构。[自然性](full/template_natural.md)和[自返实头](full/template_self.md)给出了充分条件和一个条件性归约。若能在剩余的实头上求出与名字替换相容的保序双射，则其它情形都能用较小的有限语法递归处理。尚未证明全部剩余实头的这一对应。程序对未覆盖的输入会停在可识别的分界或未解参数处。[组合定位](full/refined.md)进一步用已知高点、取整和相交给出区间。

## 十一、复核路径

* 原定义和不同语法间的转换见 [Phyrion 的正规化资料](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/tree/main/omega-y/normalization)和 [BT 逐步展开](https://github.com/zball-bz/btbms-formalization/tree/main/docs/proof)。
* 旧域构造和首切选择的具体依赖见[旧域稿](experimental/seed_recurrence.md)和[下降史](experimental/seed_run.md)。引用的原始论文包括所给《双倍高度上的有限初等嵌入链与 1-Y 三幂点》和《有限次投射跳跃的证明论序数与 Bashicu 对角矩阵》，各处标明所需章节。这次没有另作 Lean 验证。
* 建议先检查 [BT 的逐槽界](experimental/ridge_bound.md) 和[同出口](experimental/chain_direct.md)，再检查[活跃点的选择和反射](experimental/v_boundary.md)。再检查第八节的[首个坏层](experimental/m_filter.md)及[比较位的转移](experimental/m_groups.md)。实际代码的往返只能检验实现和语法，不能检验那些模型论步骤。

