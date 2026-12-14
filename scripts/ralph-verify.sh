#!/bin/sh
# Ralph Loop stop hook (Hermes pre_verify shell hook)
# 作用：agent 想结束回合时，如果当前 Ralph 目标未通过外部校验，就拦下并让它继续干。
# 目标文件：/home/xbs/.hermes/agent-hooks/ralph/current.json
#   {"goal": "要达成的目标描述", "verify_cmd": "校验命令(exit 0=达成)", "nudge": "可选：追加的督促语"}
# 没有目标文件 / 校验通过 → 不输出 → 放行结束。
# 注意：pre_verify 只在 agent 本回合编辑过代码时触发；非代码任务请用外部循环版 ~/scripts/ralph-loop.py
set -u
GOAL=/home/xbs/.hermes/agent-hooks/ralph/current.json
[ -f "$GOAL" ] || exit 0

CFG=$(cat "$GOAL" 2>/dev/null) || exit 0
CMD=$(python3 -c 'import json,sys
try: print(json.loads(sys.argv[1]).get("verify_cmd",""))
except Exception: print("")' "$CFG" 2>/dev/null)
[ -n "$CMD" ] || exit 0

if OUT=$(sh -c "$CMD" 2>&1); then
  # 目标达成：放行（current.json 留着无妨，下次触发会再次校验；想彻底结束可删掉它）
  exit 0
fi

NUDGE=$(python3 -c 'import json,sys
try: print(json.loads(sys.argv[1]).get("nudge","") or "")
except Exception: print("")' "$CFG" 2>/dev/null)

python3 - "$OUT" "$NUDGE" <<'EOF'
import json, sys
out, nudge = sys.argv[1], sys.argv[2]
out = out[-1500:] if len(out) > 1500 else out
msg = "目标尚未达成，外部校验失败。校验输出：\n" + out
if nudge:
    msg += "\n" + nudge
print(json.dumps({"action": "continue", "message": msg}))
EOF
