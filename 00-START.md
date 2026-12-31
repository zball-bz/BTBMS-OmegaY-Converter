# BTBMS 与弱 ω-Y 双向换算

2026 年 12 月 31 日新增 [C++ 转换器](cpp/README.md)与[可部署的网页和单文件离线版](web/DEPLOY.md)。可在[网页发布页](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/tag/web-mountain-2026-12-31.1)直接下载。

主稿 §2 已修订[可用地址的有限截断](full/address_cut.md)。本目录的 PDF 和离线阅读版含修订稿。

下列 Python 用法沿用 2026 年 12 月 30 日（悉尼）的研究快照。先解压整个目录。读论文不需要 Python，运行换算器只需 Python 3.10 或更新版本的标准库。

## 从哪里开始

| 想做什么 | 打开哪个文件 |
|---|---|
| 查结论、适用域和仍需复核的位置 | [STATUS.md](STATUS.md) |
| 连贯读主证明 | [76 页 PDF](BTBMS-omegaY.zh-CN.pdf) 或 [Markdown 原稿](PROOF.md) |
| 边读边查分篇、公式和程序 | [离线阅读版](BTBMS-omegaY-reader.html)，直接用浏览器打开 |
| 运行双向转换 | [单文件程序](BTBMS-omegaY.pyz)，命令见下文 |
| 看算法细节及其它命令 | [运行说明](USAGE.md) 和 [分篇索引](GENERAL.md) |
| 复核有限对照表的无限数位外推 | [相邻词证明](experimental/record_edges.md) 和 [表内反读](experimental/record_short.py) |
| 查核本快照的检验记录 | [复算摘要](evidence/snapshot/README.md) |

离线阅读版内置主文及所选证明和程序。未嵌入的分篇可以按相对路径到完整目录里查找。单文件程序可单独复制，仅通用换算与公式计算就够用。四位数据和单元测试在完整包内。

## 先试一对

在解压后的本目录中运行，Windows 可把 `python3` 换成 `py -3`。

~~~bash
python3 BTBMS-omegaY.pyz general "1,4,5,2,6,9,17,13,5,16,26,61,54,82,93" --audit
python3 BTBMS-omegaY.pyz general-bt "(0)(1^(2,2)(2,1),1^(2))(2^(3,2))" --audit
~~~

两条命令应给出同一对。把 `BTBMS-omegaY.pyz` 替换为 `convert.py`，可直接运行源码。普通 BT 显示采用一基父号，基本列支号从 0 起。换算的大数量级例子如下。

~~~bash
python3 BTBMS-omegaY.pyz pair-y "1,1000002,2000004,2000004"
python3 BTBMS-omegaY.pyz chain "M[2][1][1]"
python3 BTBMS-omegaY.pyz chain "128/1*128" --compact --at=-1
python3 -B -m experimental.record_short y "1,5,24"
python3 -B -m unittest discover
~~~

最后的按位大例只算指定位置，未生成指数长度的整词。大项完整展开可能超过解释器栈、时间或内存限制。

## 如何看证明

输入域为无提取弱岩浆规则下的标准 ω-Y 词，和严格低于 `M=(0)(1^(2,2)(3))` 的普通标准 BTBMS 表。对应指在各自完整域中的秩相等。双方相同编号的基本列未必对应。

**已有全域等秩的纸面证明稿。** 主文 §§2–11 是证明，§11.5 建立两侧初段的双射，§11.6 得出逐项等秩。复核建议先看 §6.4 式 (6.8) 及[实际供应列](experimental/physical_cut_history.md)，再看 §§9–11 的末款、首次失败和同步归纳。该研究稿仍待独立数学审定，没有对这套算法作 Lean 形式化。

`roundtrip=true` 说明本次字面往返成功。通用入口保留 `proof_status=draft` 和 `exact=false`，用于标明研究稿的审定状态。输出给的是具体项。目录中还保留了早期假说、失败例和专门的区间算法，判断当前结论以本说明、状态页和主文为准。

`SHA256SUMS.txt` 记录其余所有文件的 SHA-256。可在本目录用 `sha256sum -c SHA256SUMS.txt` 复核。
