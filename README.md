# ralph-loop-hermes

让 Hermes Agent「不完成不许停」的 Ralph Loop 技能（等价于 Claude Code 的 stop-hook / Ralph Wiggum 技术，移植到 Hermes）。

外部校验命令不通过，agent 就不许交卷：拦截结束、把失败输出喂回去、继续干，直到通过或达到上限。

## 两种实现

1. **原生 stop-hook 版**：Hermes `pre_verify` shell hook（agent 编辑完代码想结束回合时触发）。
   - 脚本：`scripts/ralph-verify.sh`
   - 目标文件：`~/.hermes/agent-hooks/ralph/current.json`
   - 校验通过 → 放行交卷；不通过 → 自动注入「校验失败输出」让它继续
2. **外部循环版**（通用，任意任务，含非编码）：
   - 脚本：`scripts/ralph-loop.py`
   - 每轮 `hermes chat -Q --resume latest` 续会话，校验不过自动把失败输出喂回，直到通过或达到 `--max` 上限

## 安装（Hermes）

```bash
# 1. 把技能放进技能目录（整个目录拷入即可，含 scripts/）
mkdir -p ~/.hermes/skills/productivity
cp -r <本仓库> ~/.hermes/skills/productivity/ralph-loop-hermes

# 2. 原生 hook 版：注册 pre_verify 钩子 + 提高连催上限
cp scripts/ralph-verify.sh ~/.hermes/agent-hooks/ralph-verify.sh
mkdir -p ~/.hermes/agent-hooks/ralph
hermes config set agent.max_verify_nudges 8
# 在 ~/.hermes/config.yaml 追加：
#   hooks:
#     pre_verify:
#       - command: "~/.hermes/agent-hooks/ralph-verify.sh"
#         timeout: 120
# 并在 ~/.hermes/shell-hooks-allowlist.json 放行该 (pre_verify, 路径) 对

# 3. 外部循环版：拷出循环脚本
cp scripts/ralph-loop.py ~/scripts/ralph-loop.py
```

## 用法

```bash
# 外部循环版（推荐，通用）
python3 ~/scripts/ralph-loop.py \
  --goal "在 /tmp/demo 写一个 flappy bird 网页游戏，能跑、有分数" \
  --verify "test -f /tmp/demo/index.html && node -e \"...\"" \
  --max 5 --dir /tmp/demo

# 原生 hook 版（写个目标文件即可，之后所有编码会话自动生效）
cat > ~/.hermes/agent-hooks/ralph/current.json <<'EOF'
{"goal": "实现 XX", "verify_cmd": "python3 -m pytest -q", "nudge": "别偷懒，先把测试跑绿"}
EOF
# 用完删掉 current.json 即解除
```

## 实测

- popcount demo：1 轮 12s，hermes 自主写出满足约束的实现并通过外部测试
- 校验失败分支：确认输出 `{"action":"continue"}` 正确拦截结束

## 限制

- `pre_verify` 只在 agent 本回合编辑过代码时触发（纯文档任务请用外部循环版）
- 校验命令要快（分钟级内）且幂等——它是循环的仲裁者
- `--resume latest` 按工作目录找最近会话，外部循环请固定 `--dir`

MIT
