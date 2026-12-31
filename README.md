# BTBMS ↔ 弱 ω-Y

**[在线转换与 ω-Y 山脉](https://zball.io/tools/btbms/)** · [五列山脉示例](https://zball.io/tools/btbms/#y=1,4,18,48,32) · [六列山脉示例](https://zball.io/tools/btbms/#y=1,5,26,134,115,284)

**[下载离线转换器 HTML](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/web-mountain-2026-12-31.1/BTBMS-OmegaY-offline.html)** · [静态网站 ZIP](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/web-mountain-2026-12-31.1/BTBMS-OmegaY-web.zip) · [独立 C++ 源码包](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/web-mountain-2026-12-31.1/BTBMS-OmegaY-cpp.zip) · [网页部署指南](web/DEPLOY.md)

下载 HTML 后用浏览器打开即可换算，无需安装。在线托管请解压静态网站 ZIP，保留入口和同级资源目录。

**[Python 研究快照](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/snapshot-2026-12-30/BTBMS-omegaY-2026-12-30.zip)** · [Python 单文件程序](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/snapshot-2026-12-30/BTBMS-omegaY.pyz) · [中文证明稿 PDF](BTBMS-omegaY.zh-CN.pdf) · [论文离线阅读版](https://github.com/zball-bz/BTBMS-OmegaY-Converter/raw/refs/heads/main/BTBMS-omegaY-reader.html) · [证明状态](STATUS.md) · [§2 有限截断修订](full/address_cut.md)

将**无提取弱岩浆规则下的标准 ω-Y 词**与严格低于 `M = (0)(1^(2,2)(3))` 的普通标准 BTBMS 表双向换算。对应的目标是两项在各自完整标准序中具有相同的秩。两边同号的基本列支点可以不同。

Bidirectional conversion between standard weak ω-Y words (weak magma, no extraction) and standard BTBMS terms strictly below `M`. The proposed correspondence preserves ordinal rank. The mathematical argument is a draft in Chinese, pending independent review.

## C++ 和浏览器版

用 C++20 重写了通用双向换算和次数压缩。网页将同一计算库通过 Emscripten 编译为 WebAssembly，在独立 Worker 中运行，输入留在浏览器本地。可以交换方向、选择排版或文本、检查 ω-Y 的祖先地址，也能直接输入 `M[2][1][1]` 等取支路径。

山脉是默认视图。选择一个数可以同时看到它的两条腿和差分等式，支持缩放、切换有限行标起点及导出 SVG。非标准原词可以单独画图，换算仍须通过原生标准检查。见[山脉画法和数据格式](cpp/MOUNTAIN.md)。

![浏览器中的 BTBMS 与弱 ω-Y 转换器和山脉图](web/preview.png)

- [原生程序、C++ 接口及复算](cpp/README.md)
- [网页版构建、离线运行和 zball.io 子目录部署](web/DEPLOY.md)
- [C++、WebAssembly 与浏览器复核记录](evidence/CPP_WEB.md)

~~~bash
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --parallel 4
build/native/btbms general "1,4,17,18,2,6,23,38,43"
build/native/btbms general-bt "M[1]" --json
~~~

装好 Emscripten SDK 和 Boost 头文件后，运行 `bash tools/build_web.sh`。生成的 `dist/BTBMS-OmegaY-offline.html` 可直接双击，`dist/BTBMS-OmegaY-web.zip` 用于静态托管。[Python 研究快照](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/tag/snapshot-2026-12-30)保留了上次发布的完整论文和数据。

## 用 Python 试算一对

只需 Python 3.10 或更高版本的标准库。在仓库根目录运行下列命令。若只下载了单文件程序，把 `convert.py` 换成 `BTBMS-omegaY.pyz`。

~~~bash
python3 convert.py general "1,4,17,18,2,6,23,38,43" --audit
python3 convert.py general-bt "(0)(1^(2,2)(2,2))" --audit
~~~

两次计算应给出同一对，BT 父号从 1 开始显示。

~~~text
1,4,17,18,2,6,23,38,43  ↔  (0)(1^(2,2)(2,2))
~~~

两向都检查输入和输出的原生标准性，再从对侧回读。`--audit` 用另一套实现交叉核对部分关键步骤。`--json` 便于程序调用。`roundtrip=true` 只说明本次字面往返成功。通用入口保留 `proof_status=draft` 和 `exact=false`，以标记证明的审定状态。

| 用途 | 入口 |
| --- | --- |
| 通用双向换算 | `general`、`general-bt` |
| 观察升层、祖先格和内部表 | `trace-y`、`trace-bt` |
| 直接读写大量连续双宿主列 | `pair-y`、`pair-bt` |
| 参数族和整数值多项式 | `family-y`、`family-bt` |
| 从极限向下取支 | `chain`、`orbit` |

~~~bash
python3 convert.py pair-y "1,1000002,2000004,2000004"
python3 convert.py family-y "1,5,24" --minimal --polynomial
python3 convert.py chain "M[2][1][1]"
python3 convert.py chain "128/1*128" --compact --at=-1
~~~

最后一例只求指定位置。压缩表与完整展开词的大小可能相差指数倍。普通展开受内存和 Python 递归深度限制。更多命令见[使用说明](USAGE.md)。

## 等秩证明与复核

本次修订将式 (2.3)、(2.4) 统一为[有限截断](full/address_cut.md)。在 PDF 第 6–7 页可查定义和 `1,2,4,8` 的例子。离线阅读版保存为 HTML 后可在左栏搜索“可用地址的有限截断”。2026 年 12 月 30 日的 Release 保留当时的版本。

[主稿](PROOF.md) §§2–11 给出全域算法及其纸面证明。§11.5 同时构造两端严格初段的配对。§11.6 由互逆、严格保序得到任意一项以前的前段同构，推出逐项等秩。§§12–18 给出高位例子、取支、压缩和有限检验。

**当前为研究稿，仍待独立审定，未对转换器作 Lean 形式化。** 复核建议从 [§6.4 式 (6.8) 的复制目标](experimental/physical_cut_history.md)、[§9 的末款恢复](experimental/graded_pending_timing.md)、[§10 的首次失败](experimental/graded_first_failure.md)和 [§11 的同步归纳](experimental/INITIAL_SEGMENTS.md)开始。可参照[证明依赖及已修正的反例](STATUS.md)与[分篇索引](GENERAL.md)。目录中也保存了先前的部分算法和不成立的猜想。

## 复算

~~~bash
python3 -B -m unittest discover
python3 -B -m experimental.address_cut_checks
python3 -B -m experimental.record_short y "1,5,24"
~~~

[地址截断复核](full/address_cut.md)对 37,449 个候选词枚举有限段，逐项检查了 224,888 次返回预报。转换器和复算共用整数读列。当前版本另有 6 项截断回归测试。

[原始快照的检验记录](evidence/snapshot/README.md)包括 214 项单元测试、BT 紧凑原子数至多 12 的 4,873,105 项，以及 Y 长度至多 6 且数字至多 27 的 10,129,422 项。[四位以内的独立验证](experimental/record_edges.md)用 3,533,093 个代表和补充的相邻词比较检验不限数位的保序外推。有限检验本身不能推出全域等秩。

[发布页](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/tag/snapshot-2026-12-30)提供完整快照及校验值。快照内的 `README.md` 在仓库中名为 `USAGE.md`。两处的清单各自对应所在目录。

## 相关工作

- [Weak-Omega-Y-BTBMS-3211](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WEquality.lean) 给出良序与总序型等式。这里的有限换算程序不调用其中由经典选择得到的同构。
- [1Y-OmegaY-Normalization-Lean](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean) 提供 ω-Y 的祖先表、搬移和标准性背景。
- [btbms-formalization](https://github.com/zball-bz/btbms-formalization) 和 [WO-PTO-Lean](https://github.com/Phyrion1343/WO-PTO-Lean) 提供 BTBMS 与相关良序研究的背景。
