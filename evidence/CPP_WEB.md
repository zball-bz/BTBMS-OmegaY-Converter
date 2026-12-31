# C++ 与浏览器版复核记录

本次使用 C++20、GCC 15.2、Clang 21、Emscripten 6.0.6 和 Chrome，在 Linux x86-64 上构建并验证。两端的算法与显示分别检查。复算范围有交叉，不能把各组数量相加当成不同的等秩配对数。

| 检查 | 实际结果 |
| --- | --- |
| CTest 原生单元测试 | 67 个断言，均通过 |
| Python 对照，含两个方向、紧凑次数和原生取支 | 原生、WASM 各 151,365 次请求，通过 |
| 长度至多四的全部二格代表 | 863 批，共 3,533,093 对，逐一从 Y 和 BT 两端复核，通过 |
| 额外合法与非法样本 | 3,703 个标准输入、3,446 个非标准输入。原生、WASM 及启用 AddressSanitizer 与 UBSan 的原生程序均与各侧 Python 判据一致 |
| 高位置取支 | 各 553 例路径，含过正纯端后的实际 BT 步。`M[12]` 后连续 12 次第 1 支，184 个 BT 原子得到 32,769 个 Y 数字，末数为 `6958706802259226287543` |
| 浏览器 | 320、390、930、1,440 像素宽。禁网单文件和嵌套 URL 均通过，检查公式、图表、复制、粘贴、错误、停止再运行、语言和主题 |
| 网站集成 | 独立的主站副本、测试书和现有静态资源配置。网页、模块、WASM、CSS 和字体均由本地资源绑定返回，逐个比对文件一致 |

## 复算

按 [C++ 构建说明](../cpp/README.md) 和 [网页构建说明](../web/DEPLOY.md) 编译后，可以执行以下项目。

~~~bash
ctest --test-dir build/native --output-on-failure
python3 -B cpp/tests/reference.py --native build/native/btbms --wasm build/wasm/engine.mjs --full
python3 -B cpp/tests/catalogue.py --both --jobs 4 --resume build/checks
npm ci --ignore-scripts --prefix web/tests
node web/tests/browser.mjs
~~~

[参考测试](../cpp/tests/reference.py)分别取 34,051 个 Y 词和 41,303 张 BT 表，双向各运行一次。另有 52 组双向紧凑次数检验和 553 条取支路径。路径在正纯链形状中核对整个 Y 词，过该端点后核对原生取支所得的 BT 表及转换器自己的往返。

[完整对照表测试](../cpp/tests/catalogue.cpp)直接针对随研究仓库提供的 `evidence/y4.tsv.xz`，解析实际输出而不查表求值。判断通过的条件是从 Y 计算的规范紧凑表等于表值，从该表值反算的 Y 也逐个数字一致。这份表源自之前的 Python 通用换算，主要用于发现移植引入的差异。它本身不能证明两个完整标准域中的逐项等秩。

[网页测试](../web/tests/browser.mjs)可将 `SITE_DIR` 指向主站构建出来的 `_site/tools/btbms/`。主站验证使用该路径，浏览器测试中以本地文件拦截测试域请求，未向线上站点写入或发送任何待换算项。另从干净的独立源码包重构，WebAssembly、静态 ZIP 和单文件 HTML 的 SHA-256 与交付文件分别相同。
