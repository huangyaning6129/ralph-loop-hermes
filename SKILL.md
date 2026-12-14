---
name: ralph-loop-hermes
description: "Ralph Loop 逼 Hermes 跑到外部校验通过（stop hook+外部循环）。触发词：Ralph、逼它做完。"
version: "1.0"
author: "xbs"
license: "MIT"
metadata:
  hermes:
    tags: [ralph-loop, stop-hook, autonomous, hermes]
    related_skills: [hermes-agent, hermes-mesh]
---

# Ralph Loop for Hermes

两个脚本随仓附带：`scripts/ralph-verify.sh`（原生 hook）与 `scripts/ralph-loop.py`（外部循环）。
安装后按 README.md 放到各自路径（`~/.hermes/agent-hooks/` 与 `~/scripts/`）。

## When to Use
- 用户要 agent 「不完成不许停」「逼它做完」「Ralph」
- 长任务需要外部验收（测试通过/构建成功/文件存在）才交卷
- 需要无人值守后台把目标磨到位

两种等价实现，目标相同：外部校验不过就不许停。

## 原生版（pre_verify stop hook，等价 Claude Code stop hook）
- 钩子脚本：`~/.hermes/agent-hooks/ralph-verify.sh`（shell hook，挂在 `hooks.pre_verify`，config.yaml 第 330 行附近已注册）
- 目标文件：`~/.hermes/agent-hooks/ralph/current.json`
  `{"goal": "...", "verify_cmd": "...", "nudge": "可选督促语"}`
  校验 exit 0 → 放行交卷；非 0 → 注入 `{"action":"continue"}` 把校验输出喂回 agent 继续干
- 限流：`agent.max_verify_nudges: 8`（默认 3，已调高）
- 放行：`~/.hermes/shell-hooks-allowlist.json` 已预置条目（`hermes hooks list` 显示 ✓ allowed）
- 无 current.json 时钩子完全静默零影响；用完目标可删该文件
- 限制：**只在本回合编辑过代码时触发**（doc/仅改 skill 不触发）；配置改动对下次启动的 CLI/gateway 会话生效

## 外部循环版（通用，任意任务，含非编码）
- 脚本：`~/scripts/ralph-loop.py`
  用法：`python3 ~/scripts/ralph-loop.py --goal "..." --verify "校验命令" [--max 5] [--dir DIR] [--yolo]`
- 机制：每轮 `hermes chat --query-file <tmp> -Q [--resume latest]` 续同一会话；校验不过就把失败输出作为下一轮 prompt 喂回；过或到 max 才停
- 实测：popcount demo 1 轮 12s 通过；校验失败分支单测通过
- `--yolo` 传透给 hermes（跳过危险命令确认，无人值守用）

## 教训
- 改 config.yaml 走「备份 + python 文本追加 + yaml.safe_load 验证」，或 `hermes config set`；大杂烩命令易被 consent 拦
- `--resume latest` 按工作目录找最近会话，循环要固定 `--dir`
- 校验命令要快（<几分钟）且幂等，它是循环的仲裁者
