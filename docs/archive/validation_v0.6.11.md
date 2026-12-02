# v0.6.11 更新传输修复验收

日期：2026-11-29 至 2026-11-30。当前为本地修复版本，未提交、推送或发布新的 GitHub Release。

## 原因与修复

在实际 Windows 网络环境中，GitHub API 通过现有代理返回 HTTP 200；同样的请求交由应用的 PowerShell 传输脚本处理时却返回 `ERROR|NETWORK|RequestFailed`。

原因是 `Console.Out.WriteLine` 方法调用中的多参数 `-f` 格式化表达式没有加括号，进度和完成状态的逗号被当作方法实参分隔符，导致字符串格式化异常。异常进入通用捕获分支后被误报为无法连接 GitHub。

仅为这两处格式化表达式添加括号，保留原有证书验证、系统/环境代理、URL 限制、下载校验及安装回滚流程。

## 回归与在线验证

- 新增 6 项实际 Windows PowerShell / 本地 HTTP 服务回归。修复前，版本信息、下载进度、重定向和未知长度这 4 项成功路径均复现相同错误；修复后 6 项全部通过，HTTP 错误与大小限制继续有效。
- 修复后的 `check_for_update('0.6.8')` 在线查得正式版本 `0.6.10`，并成功下载、解析其 `.sha256` 附件；校验值为 `41f78db26a770137188fc9390725fb0f20d2cf8f35f46a343275a52f64b184fa`。
- `python -m unittest discover -s tests -v`：148 项全部通过，包括新增真实传输与既有安装/回滚检查。
- `python tools/check_project.py`：171 个公开文件及 5 个固定资源哈希检查通过；`git diff --check` 通过。
- 最终便携包内的传输脚本实际下载了 GitHub 的公开校验附件，收到 107 字节，正常输出 `PROGRESS` 与 `COMPLETE`；解析出的 SHA-256 与上述公开值一致。
- 后续 API 复核返回 HTTP 403，响应头 `X-RateLimit-Remaining: 0`，错误正文明确为 API 配额耗尽；响应给出的重置时间为 2026-11-30 00:43:21（UTC+8）。检查更新仍受 GitHub 服务端配额约束，耗尽时需等待恢复。

## 本地便携包

- Windows 10 x64、Python 3.10.0、PySide6 6.8.3、PyInstaller 6.22.3；`build_portable.ps1 -FullAcceptance` 完成，保留原有发行目录。
- 285 项包文件及哈希检查通过；隔离 Python 路径的便携副本通过 366 页全年验收，以及首张预览一致性、清单恢复、取消重试、历史、手写和随机多版式流程。
- 导出 `dist/CalendarWorkflow-0.6.11-windows-x64.zip` 及同名 `.sha256`，ZIP 为 47,892,954 字节，SHA-256 为 `b9b41617fd3d6700bc59ffba73cc53533bab02b7653972bb8c403c7a28b35bab`。
- 最终 ZIP 独立解包后，在移除 Python 环境路径的条件下运行 `--verify-package`，285 项检查再次通过；清单版本为 `0.6.11`，包内传输脚本与修复后的源码逐字节一致。

旧版若已无法完成更新检查，首次换用修复版须手动完整解压新包。沙箱中的网络代理与真实 Windows 环境不同，在线测试使用经授权的真实网络；未更改系统或用户代理配置。
