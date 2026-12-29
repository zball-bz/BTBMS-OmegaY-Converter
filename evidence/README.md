# 两类独立检验

## 高于已论证初段的具体分支

[从 39 和 45 看可能的对应](bottom_up.md)区分了两边各自的展开公式和仍属猜想的跨系统配对。下面的命令从本目录运行。

```sh
python3 -B bottom_up.py --show 3 2 1
python3 -B bottom_up.py --show 3 4 1
python3 -B bottom_up.py --r-max 15 --n-max 16
```

最后一条只用标准库。加上 `--native` 可与两套原生实现复核，用 `--bt-reference` 指定 [finite_model.py](https://github.com/zball-bz/btbms-formalization/blob/main/checks/python/finite_model.py)，用 `--omega-js` 指定 [normal.js](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/normal.js)。这些外部实现未打包。检测会运行指定的本地 Python 与 JavaScript，请使用可信的源码副本。设定上面的界时，共 133 个点，2,128 个正参数分支。

## 低端闭高度区间的独立互译检验

[check_low.py](check_low.py) 对照 [1Y-OmegaY-Normalization-Lean](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean) 和 [TBMS-1Y-Lean](https://github.com/Phyrion1343/TBMS-1Y-Lean)。把下面两个路径换成各自检出的工程目录。使用支持这两个工程的 Node.js。

```sh
python3 -B check_low.py --normalization /path/to/1Y-OmegaY-Normalization-Lean --tbms /path/to/TBMS-1Y-Lean
```

该检验从 \((1,3,4,2,5,8,10)\) 向下抽样。每个标准词先按本文程序算 BT，再经两个独立工程分别走完 ω-Y → 1-Y → BTBMS 及逆向，检查两端的文字表示。此检验不涉及允许外名后的新区间。包内不需外部依赖的测试另见[主程序](../low/README.md)。

## 同一外名上各截断的比较

[q_caps.py](q_caps.py) 逐一检查[局部表证明](../theory/tier_q.md)中的低帽与高帽。它用小于两个保留符号的普通指数生成局部表，检查每轮最短周期改写前后的封闭性和截断交换，也检查普通大指数处的精确等式。只用标准库。较大的复核可在本目录运行以下命令。

```sh
python3 -B q_caps.py 2500 16
```

这里的数字是随机生成的轮数和每轮追加列的步数上界。计数包括从同一前缀补上不同末父的多项检查，未去重。

## 紧接已处理端点的七组基本列

[逐支表和推导](upper_blocks.md)从末项 8 走到 14。程序 [upper_blocks.py](upper_blocks.py) 给出七组真实基本列和跨系统候选。它与 `bottom_up.py` 使用同样的外部路径选项。

```sh
python3 -B upper_blocks.py --show 10 1
python3 -B upper_blocks.py --max-n 64 --native
```

## 跨层帽的有限比较

[vertical_caps.py](vertical_caps.py) 对每一条实际可见路径，用[一次横向比较](../theory/vertical.md)检验根在更早层的合法上升帽。第一条命令还用真正大份数支对照。第二条在随机下降的样本及一个已知非标准例子上做同一复验。样本故意包含一例失败，便于核对两种算法都报告它。

```sh
python3 -B vertical_caps.py '(0)(1^(2)(3^(4,3)))' --check-native
python3 -B vertical_caps.py --sample 2000
```
