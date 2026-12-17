> 顶层工作区规范见 [../../RULES.md](../../RULES.md)，跨项目总看板见 [../../TODO.md](../../TODO.md)。

# AGENTS.md — 总控台 (Console) 入口

本地服务监控与快速启动控制台。**零依赖**：Python 3.12 标准库单文件后端（`server.py`）+ 无构建原生 ES Modules 前端（`static/`）。动态进度见 [PROGRESS.md](PROGRESS.md)，完整结构、API 契约与实现要点见 [docs/API_CONTRACT.md](docs/API_CONTRACT.md)。

## 不可协商红线

1. **严格零依赖与无构建**：后端仅用 Python 3.12 标准库，前端仅用原生 JS/CSS（禁框架/CDN/构建工具）；`static/icons.js` 由 `tools/gen_icons.py` 生成，禁止手改。
2. **进程与端口安全**：仅操作当前用户进程；停止应用只对通过 `runToken` + 进程组校验的受控进程发 `SIGTERM`，绝不按端口误杀外部监听者；任务主动取消以退出码 `130` 标识。
3. **keep-alive 与写盘安全**：不读 body 的 POST handler 必须调用 `discard_body()` 防粘包 501；配置文件写入走线程锁 + 临时文件 `os.replace` + `.bak`；测试严禁污染 `~/Library/Application Support/总控台`。
4. **视觉与图标边界**：单一主题 `ops`（保留深浅色切换），UI 零 emoji；站点图标抓取仅限同 loopback 端口，SVG 必须经 `sips` 转 PNG 落盘，对外永远只下发位图。

## 验证与入口

- 启动：双击 `总控台.app`（后台无终端）或终端运行 `python3 server.py`（默认 `127.0.0.1:9600`）。
- 统一检查：`python3 tools/check_project.py`（发版核验加 `--release`）。

> 【项目特例】单文件后端 `server.py` 与原生前端 `static/js/*.js` 属于 `lightweight` 零依赖架构，豁免 400 行文件上限与多层架构外部 Lint。
