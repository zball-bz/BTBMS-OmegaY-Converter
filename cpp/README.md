# C++20 双向转换器

这是 [Python 通用算法](../experimental/graded_letters.py) 的独立 C++ 实现。程序直接计算两端的实际项，支持空项、多根、嵌套附高、任意精度十进制数及双宿主重复次数。原生可执行文件和浏览器的 WebAssembly 模块共用同一个计算库。运行时不启动 Python，不读取预制配对表，不需要服务器接口。

数学结论见[纸面证明稿](../PROOF.md) §§2–11 及[复核状态](../STATUS.md)。原生检查和字面往返只能确认本次换算。全域等秩证明仍待独立审定。

## 原生版

需要 CMake 3.20 以上、支持 C++20 的编译器和 Boost.Multiprecision 的头文件。Linux 上的常用包是 `cmake`、`g++` 和 `libboost-dev`。在仓库根目录执行。

~~~bash
cmake -S . -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --parallel 4
ctest --test-dir build/native --output-on-failure
~~~

非系统位置安装的 Boost 可用 `-DBOOST_INCLUDE_DIR=/path/to/include` 指定，目录下应当能找到 `boost/multiprecision/cpp_int.hpp`。网页编译和部署见[网站说明](../web/DEPLOY.md)。

~~~bash
build/native/btbms general "1,4,17,18,2,6,23,38,43"
build/native/btbms general-bt "(0)(1^(2,2)(2,2))"
build/native/btbms general-bt "M[2][1][1]" --json
build/native/btbms pair-y "1,1000002,2000004,2000004"
build/native/btbms pair-bt "(0)(1^(2,2){1000000}(2,1),1^(2))(2^(3,2))"
~~~

第一对的两条命令都返回 `1,4,17,18,2,6,23,38,43 ↔ (0)(1^(2,2)(2,2))`。

| 命令 | 接受的输入 |
| --- | --- |
| `general`、`y` | 弱 ω-Y 标准词，可用逗号或空格分隔。空项可写作 `∅` 或 `[]` |
| `general-bt`、`bt` | 普通一基 BTBMS 表。`^` 引入附高，位置包括所写的全部占位列 |
| `pair-y`、`pair-bt` | 与以上相同的输入，输出优先用 `(z,z){n}` 表示连续双宿主。普通命令也接受这种输入 |
| `--compact` | 把 BT 输出改用紧凑显示 |
| `--json` | 返回结果、长度、外列数、原子数、往返标记和可用的祖先记录 |
| `--batch` | 从标准输入逐行读 `y` 或 `bt`、一个制表符和一项。每行独立输出一份 JSON |

直接输入 `M[d][n]…` 时，从 `M=(0)(1^(2,2)(3))` 沿 BT 的原生基本列取支。各支号从 0 起，单独的 `M` 不属于转换域。例如 `M[0][0]` 读到 `(0)(1)`，对应 `1,2`。取支后再换到另一侧，支号通常会改变。

### ω-Y 山脉

运行 `build/native/btbms mountain "1,4,18,48,32"` 即可得到全部可见行标、差分数值和左右腿坐标。绘图不改变换算器的标准性要求。参见[使用、算法、资源限制及对照测试](MOUNTAIN.md)。

### 库与输出

[公共头文件](include/btbms.hpp)暴露 `btbms::convert` 和 `btbms::json`。链接 CMake 的 `ordinal` 目标即可调用。数位、原子数和外列数在跨语言接口中都使用十进制字符串，避免 JavaScript 舍入。

~~~cpp
#include "btbms.hpp"
#include <iostream>

int main() {
    auto x = btbms::convert(btbms::Direction::from_y, "1,5,24");
    std::cout << x.compact_bt << '\n';
    auto y = btbms::convert(btbms::Direction::from_bt, x.compact_bt);
    if (y.y != "1,5,24") return 1;
}
~~~

JSON 中 `ok`、`roundtrip` 表示本次执行和回读。`proof_status="draft"`、`exact=false` 沿用研究版的证据分类。`bt` 是本次显示的形式，`compact_bt` 总是紧凑形式。`compressed=true` 表示显式 BT 原子数过多，程序自动保留紧凑形式。`records` 的每个元素依次给出旧位置、目标位置、完整地址、是否为本列第一条记录。这里用的是论文的零基 Y 位置。`method="chain"` 表示长正纯链由 §16 的公式验证和反读，这条路径不生成祖先图。

### 移植范围

| 功能 | 实现 |
| --- | --- |
| 流式 BT 前缀判定、Y 祖先列、质量与复制 | [native.cpp](src/native.cpp) |
| 双方实际次数的压紧、长区间的整数矩阵计算 | [tiers.cpp](src/tiers.cpp)、[bands.cpp](src/bands.cpp) |
| 原生取支、正纯链的整数公式与反读 | [chain.cpp](src/chain.cpp) |
| 普通幂和、首锚、双裸字母、升层与弱区 | [arithmetic.cpp](src/arithmetic.cpp)、[letters.cpp](src/letters.cpp)、[zones.cpp](src/zones.cpp) |
| BT 最高档、保护、低接及相反顺序的反演 | [physical.cpp](src/physical.cpp) |
| 两端收费树、私段转交、只写严格记录的反向算法 | [packets.hpp](src/packets.hpp)、[bt_packets.cpp](src/bt_packets.cpp)、[read_y.cpp](src/read_y.cpp)、[write_y.cpp](src/write_y.cpp) |
| 自返实头换侧、整项递归、两端复核 | [convert.cpp](src/convert.cpp)、[api.cpp](src/api.cpp) |

通用换算采用原生祖先表与双向二格压缩。长正纯链从 129 位起改用矩阵公式，按两端各自的实际语法和完整词逐一回读。正向须由全部数字复原同一条链，反向须由链重建完全相同的 BT 次数表。对照实验可用 Python 版的独立外层 `--audit`，原来的 `trace-y`、`family-y`、`orbit`、超长链按位点查等研究命令仍在 [Python 工具](../USAGE.md)里。

### 资源边界

常规算法会构造真实的祖先列、收费树与局部复制表，内存开销取决于中间量。完整 Y 词常规路径的长度上限为 4,096，正纯链的专门路径最多 65,536 位，实际还受总输出量约束。一份输入至多 1 MiB，单个十进制整数至多 8,192 位。按压紧后要显式处理的表计，原子上限为 120,000。最终 BT 超过 12,000 原子时自动使用紧凑显示。这些是实现的资源预算，不能据此判断数学上的标准性。

网页把计算置于可终止的独立 Worker，单次最长 30 秒，WebAssembly 线性内存上限为 512 MiB。较深递归、过多付费事件、巨大矩阵或分支展开可能提前达到预算。遇到 `RESOURCE_LIMIT` 不会给出截断项。可以先试较短输入。只需某一位的巨大正纯链可以使用原 Python 版的 `chain --compact --at`。

## 复算

原生测试覆盖基本例、嵌套地址、千万级以上整数、零支、长链、错误输入和重复列。差分测试脚本另从仓库的 Python 实现生成答案，核对两个编译目标的公开接口。

~~~bash
python3 -B cpp/tests/reference.py --native build/native/btbms --wasm build/wasm/engine.mjs
python3 -B cpp/tests/reference.py --native build/native/btbms --wasm build/wasm/engine.mjs --full
~~~

只给一个目标也可以运行。需要 Python 3.10 以上，测 WebAssembly 时还需 Node.js。`--full` 包含长度至多 6、数字至多 9 的全部 Y 词和紧凑原子数至多 9 的全部 BT 表，分别从两端换算。各组可以重叠。

若有完整仓库中的 `evidence/y4.tsv.xz` 及索引，可检查全部 3,533,093 个有限表代表。它们仅用于测试，未打包到网页。下面命令耗时较长，中断后用同一命令续算。检查点按测试脚本、可执行文件、数据及模式的摘要隔离。

~~~bash
python3 -B cpp/tests/catalogue.py --both --jobs 4 --resume build/checks
~~~
