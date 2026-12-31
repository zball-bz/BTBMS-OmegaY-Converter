# 在 zball.io 上提供转换页

推荐地址为 **`https://zball.io/tools/btbms/`**。将静态包解压到 `zball-io` 仓库的 `public/tools/btbms/` 即可沿用现有发布流程。无需新增 DNS 记录、绑定子域名、修改主站 Worker 或运行计算服务。

![转换页与 ω-Y 祖先记录图](preview.png)

[山脉画法及限制](../cpp/MOUNTAIN.md) · [在线画图示例](https://zball.io/tools/btbms/#y=1,4,18,48,32)

可以在网址末尾添加 `#y=1,4,18,48,32` 或 `#bt=M[1]`，直接显示指定输入的山脉。片段由页面本地读取，平时编辑不会自动写入地址栏。

## 拿到静态包后

[下载静态站 ZIP](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/web-mountain-2026-12-31.1/BTBMS-OmegaY-web.zip) · [下载单文件离线版](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/web-mountain-2026-12-31.1/BTBMS-OmegaY-offline.html) · [SHA-256 校验值](https://github.com/zball-bz/BTBMS-OmegaY-Converter/releases/download/web-mountain-2026-12-31.1/SHA256SUMS.txt)

在 `zball-io` 仓库根目录执行。将第一行的路径改成下载文件的位置。第一次安装前确认 `public/tools/btbms/` 没有别的页面。

~~~bash
bundle="$HOME/Downloads/BTBMS-OmegaY-web.zip"
mkdir -p public/tools/btbms
unzip -o "$bundle" -d public/tools/btbms
test -f public/tools/btbms/index.html
git status --short -- public/tools/btbms
~~~

解压后的入口应当直接在 `public/tools/btbms/index.html`。同级的 `assets/` 下有按内容标记版本的子目录，包含 `app.js`、`worker.mjs`、`engine.mjs`、`engine.wasm`、样式、图标及字体。保留整份目录。只上传 `index.html` 会缺少计算模块。若只想放一个文件，也可直接将 `BTBMS-OmegaY-offline.html` 复制为该目录的 `index.html`，所有运行资源都在其中。

### 本地看效果

已经备好主站开发环境时可直接运行 `npm run dev`，打开终端所示本地地址的 `/tools/btbms/` 路径。新工作副本的常规准备命令取自[主站 README](https://github.com/zball-bz/zball-io/blob/main/README.md)。

~~~bash
npm ci
node scripts/fetch-engine.mjs
npm run dev
~~~

其中 `fetch-engine.mjs` 取的是博客自己的 Typesetter 引擎。转换器已自带独立的 WebAssembly 文件。单独使用转换器时不需要博客环境。

### 发布

当前主站的 [Eleventy 配置](https://github.com/zball-bz/zball-io/blob/main/eleventy.config.js)将 `public/` 原样映射到输出根目录。[Wrangler 配置](https://github.com/zball-bz/zball-io/blob/main/wrangler.jsonc)使用 `_site`，已绑定 `zball.io` 和 `www.zball.io`。在这个配置下，转换器路径直接匹配静态文件。另见 [Cloudflare Workers 静态资源](https://developers.cloudflare.com/workers/static-assets/)和 [HTML 路径规则](https://developers.cloudflare.com/workers/static-assets/routing/advanced/html-handling/)。

主站的 [deploy 工作流](https://github.com/zball-bz/zball-io/blob/main/.github/workflows/deploy.yml)在 `main` 收到推送后执行构建和部署。确认当前分支、暂存区和主站变更符合预期后，在主站仓库提交这个子目录。若使用分支审查流程，合入 `main` 时同样会触发主站发布。

~~~bash
git add -- public/tools/btbms
git diff --cached --stat
git commit -m "Add the BTBMS and weak omega-Y converter" -- public/tools/btbms
git push origin main
~~~

工作流成功后访问 `https://zball.io/tools/btbms/`。不需要把转换器项目中的 C++ 源码、研究数据、Python、Emscripten 或 `node_modules` 上传到主站。需要首页入口时，使用普通链接 `/tools/btbms/` 即可。

### 更新和排查

- 更新时把新包解到同一目录。资源子目录带内容指纹，旧页面仍可引用上一版。等缓存更新后再按需清理旧版本。
- 入口返回 404 时，检查是否多套了一层 `site/`，以及部署是否来自主站仓库的 `main`。
- 入口出现但无法计算时，检查 `worker.mjs`、`engine.mjs` 与 `engine.wasm` 是否都返回 200。前两者应是 JavaScript，后者应是 `application/wasm`。若响应内容是 HTML，优先检查解压目录、静态资源路由和重写规则。
- 双击多文件站点的 `index.html` 可能受 `file://` 模块策略限制。直接双击运行请使用离线 HTML。
- 本次集成检查使用主站提交 [5ea219e](https://github.com/zball-bz/zball-io/tree/5ea219eb43792b91c40b3eab91cf71ca0ae12c8a) 的独立副本，以测试书构建，未引入私有书稿。经本地 Wrangler 的 `ASSETS` 绑定核实入口、脚本、WASM、样式和字体，再以浏览器测试检查子路径下的实际交互。这个过程没有向生产环境部署。

## 从 C++ 重新构建网页

在转换器仓库根目录操作。需要可用的[原生开发环境](../cpp/README.md)、[Emscripten SDK](https://emscripten.org/docs/getting_started/downloads.html) 和 Python 3.10 以上。已用 Emscripten 6.0.6 构建。Python 只负责打包。

~~~bash
source "$HOME/emsdk/emsdk_env.sh"
bash tools/build_web.sh
~~~

或者按步骤执行。若需要特殊的 Boost 头文件路径，可在 `emcmake cmake` 命令后带上 `-DBOOST_INCLUDE_DIR=/path/to/include`。

~~~bash
emcmake cmake -S . -B build/wasm -DCMAKE_BUILD_TYPE=Release
cmake --build build/wasm --parallel 4
python3 tools/package_web.py
~~~

| 产物 | 用途 |
| --- | --- |
| `dist/site/` | 可以放在任意 HTTP(S) 静态子目录。所有计算资源都使用相对地址 |
| `dist/BTBMS-OmegaY-web.zip` | 站点文件的压缩包，入口在 ZIP 根目录 |
| `dist/BTBMS-OmegaY-offline.html` | 内嵌 WebAssembly、Worker 和字体，可直接离线打开 |

[前端程序](app.js)只负责编辑、显示和交互。计算由[独立 Worker](worker.mjs)调用 [C++ 导出函数](../cpp/src/wasm.cpp)。在线版采用 ES 模块 Worker，离线版用 Emscripten 的单文件目标并由页面建立本地 Worker。两个版本都不会上传输入，只在本机保存语言和明暗模式偏好。外部链接在用户点击时打开。

### 可选的浏览器测试

需要 Node.js 20 以上和本机的 Chrome 或 Chromium。测试依赖不会被打包。命令在转换器仓库根目录执行。

~~~bash
npm ci --ignore-scripts --prefix web/tests
node web/tests/browser.mjs
~~~

可用 `CHROME_BIN` 指定浏览器可执行文件，`SITE_DIR` 指向另一份待测的静态文件目录。测试同时检查禁网的本地单文件页面和 HTTPS 子路径下的资源载入，覆盖中英文、主题、复制粘贴、方向交换、公式排版、祖先记录图、错误提示和中止重算。

字体文件来自 [zball.io 主站字体目录](https://github.com/zball-bz/zball-io/tree/main/public/fonts)，保留 [IBM Plex Mono 的 SIL OFL 1.1 许可](fonts/IBM-Plex-OFL.txt)。
