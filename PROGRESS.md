# PROGRESS.md — 总控台当前状态快照

> 更新: 2026-12-13 | 代码基线: 3eb85f9 | 工作树: dirty（启动器、自动打开网页、识别与启停修复，以及站点 logo 抓取） | 活跃任务: 无

## 一、当前基线
- 单文件 Python 3.12 后端和原生前端。当前 9600 实例使用 macOS 用户目录配置，五张服务卡均已保存。

## 二、生效中决策与已知坑点
- 联合项目用前台脚本保持同一进程组，不用派生独立会话的桌面启动器。Kura 通过 ATTENTION_FEED_WEB_PORT 用 3420，与 Meridian 的 3000 错开。
- 已有 Next 依赖时，启动不触发 pnpm 自动重装；更新依赖和审批构建仍由各项目自行处理。
- 站点图标抓取只允许同一 loopback 端口；SVG 只作光栅化源，经 `sips` 转 PNG 后才落盘，对外永远只下发位图。

## 三、下一步入口
- 无。验证时使用隔离数据，勿对生产库跑测试。

## 四、近期里程碑
| 日期 | 基线 | 内容 |
|---|---|---|
| 2026-12-13 | 3eb85f9 工作树 | 增加前后台联合入口识别、双端口预检和 macOS 网页打开；重启遇外部端口冲突保留原服务。 |
| 2026-12-13 | 3eb85f9 工作树 | 服务监控每行显示站点 logo；SVG 图标改为光栅化后落盘，修复 Vite/Next 类站点抓不到图标。 |

## 五、最近实测基线
| 检查项 | 日期 | 范围 | 命令 | 结果 |
|---|---|---|---|---|
| 启动与识别 | 2026-12-13 | 局部 | `python3.12 -m unittest tests.test_project_launch tests.test_open_on_start tests.test_server.ProjectDetectionTests tests.test_server.AppHealthTests tests.test_server.LaunchEnvironmentTests` | 35 通过 |
| 真实启停 | 2026-12-13 | 隔离数据及现有 MCP Hand | 总控台启动、重启、停止、状态与 HTTP 探测 | 5 项目同时运行，7 端口响应，单独重启 Kura 未影响其他项目。验收后只保留原本运行的 MCP Hand。 |
| 站点 logo | 2026-12-13 | 局部 | `python3 -m unittest tests.test_server.IconTests tests.test_server.ServiceIconTests` | 9 通过；9600 实例上 3100 抓取成功并渲染，8899/8100 无图标属站点自身无 favicon。 |
