# BTBMS 与弱 ω-Y 的闭初段互译

此程序处理以下两个端点及它们的全部标准前驱。

| 记号 | 包含的上端点 |
|---|---|
| 无提取、weak magma ω-Y | `1,3,4,2,5,8,10,4,9,14,17,7` |
| BTBMS 网页父列记号 | `(0)(1^(2,1))(1,1)(3^(4,3))(3,3)` |

这是纸面推导覆盖的一个闭区间。高于端点的输入将被拒绝。完整区间的新论证未经 Lean 形式化。算法比较的是各自标准序里的位置，通常不逐项保持同下标基本列。

## 使用

在本目录运行，建议 Python 3.10 或更新版本。仅用标准库，不需要联网。

```sh
python3 bridge.py y '1,3,4,2,5,8,10,4,9,14,16,5' --roundtrip
python3 bridge.py bt '(0)(1^(2,1))(1,1)(3^(4,1))(3)' --roundtrip --json
python3 -B -m unittest -v
```

第一条将输出 `(0)(1^(2,1))(1,1)(3^(4,1))(3)` 并反向复算。空式写作 `∅`。BT 的 `(0)` 是一个空列，它对应 ω-Y 的 `1`。程序只接受父列格式，不把 NER 中的层级格式当父号。

从 Python 调用时，建议先用文本解析器。程序内部的森林、列和条目都是元组。一个条目是 `(父号, 附高森林)`，内部父号从零起，展示时统一加一。

```python
from bridge import parse_y, parse_bt, to_BT, from_BT, show_y, show_bt
from bridge import bt_step, y_step, BT_MAX, Y_MAX

y = parse_y("1,3,4,2,5,8,10,4,9,14,16")
b = to_BT(y)
assert show_bt(b) == "(0)(1^(2,1))(1,1)(3^(4,1))"
assert from_BT(b) == y
assert to_BT(y_step(Y_MAX, 2)) == bt_step(BT_MAX, 2)
```

两向接口默认检查标准性。如果已经掌握标准项的生成证书，可传 `check=False` 跳过这一步。程序不承诺给非标准输入寻找等秩标准代表。大复制数、长输出和深嵌套可能耗费较多时间或内存；程序用准确整数、有限式和序数比较，不把无穷行替换成有限占位数。

## 怎样算

1. [plain_y.py](plain_y.py) 按列质量还原普通父行和顶标记。主列的副列子树折为内表。某个旧根的跨列引用也可能占一整段。
2. [bridge.py](bridge.py) 计算各段的宽度。第一行接到根的整棵子树单独读秩，使用同一个外名的活动位置共同组成一张局部表。每段的闭包点按这张表的正规形比较。两侧据此读成静态序数行父表。
3. [static_norm.py](static_norm.py) 用返回比较、区间投影和分列求共同的标准坐标。无限强度只做有序幂指数词的比较和截断。
4. 在目标域中，从已定标的上端点开始，选首个覆盖所求坐标的分支，直到相等。BT 的语法和真实基本列见 [native_bt.py](native_bt.py)。

测试文件 [test_bridge.py](test_bridge.py) 核对校准点、重复段、端点的同下标配对及较低点的严格夹逼、带外名的高度内若干不同的下标偏移、随机生成项的往返及错误输入。有限测试用于实现复核。依据及适用条件请参见随附的几份纸面证明，特别是关于副列、单个外名、重复有限段、第一行子树、[多枚同根外名](../theory/tier_q.md)、[列内及高度内的重复](../theory/tier_repeat.md)、[高度中再次用到旧根](../theory/tier_inner.md)和[所有有限层的并](../theory/tier_union.md)。

### 相关工作

弱 ω-Y 的祖先表和搬移公式来自 [Phyrion1343 的标准化工程](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/tree/main/omega-y/normalization)。同一作者的 [TBMS 与 1-Y 初段互译](https://github.com/Phyrion1343/TBMS-1Y-Lean) 给出了到 `(0)(1^(2,1))` 的独立低端结果。这里后续外名段的推导另行给出。

本段的证明顺序及端点表见[阅读指引](../theory/README.md)。
