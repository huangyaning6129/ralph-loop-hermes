#!/usr/bin/env python3
"""Ralph Loop（外部循环版）：反复驱动 hermes 朝目标推进，直到外部校验通过才停。

等价于 Claude Code stop-hook 的 Ralph Wiggum 技术，不依赖 hooks，适用于任何任务
（包括不改代码的）。每轮用 `hermes chat --query-file -Q --resume latest` 续同一会话，
保留上下文。

用法:
  ralph-loop.py --goal "在 /tmp/x 写一个 flappy bird 游戏" --verify "python3 /tmp/x/check.py" \
      [--max 5] [--dir DIR] [--timeout 900] [--yolo] [--goal-file F]

  --goal      目标文本（也可 --goal-file 从文件读，适合长目标）
  --verify    校验命令，exit 0 = 目标达成
  --max       最多迭代轮数（默认 5）
  --dir       工作目录（hermes 在此跑，verify 也在此执行；默认当前目录）
  --timeout   每轮 hermes 调用的超时秒数（默认 900）
  --yolo      传 --yolo 给 hermes（跳过危险命令确认，无人值守时用）
退出码: 0=校验通过  1=达到 max 仍未通过  2=参数/执行错误
"""
import argparse, json, os, subprocess, sys, tempfile, time

def run_hermes(dir: str, text: str, resume: bool, timeout_s: int, yolo: bool) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, prefix="ralph-") as f:
        f.write(text)
        qf = f.name
    cmd = ["hermes", "chat", "--query-file", qf, "-Q"]
    if resume:
        cmd += ["--resume", "latest"]
    if yolo:
        cmd += ["--yolo"]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=dir, capture_output=True, text=True, timeout=timeout_s)
    print(f"[ralph] hermes 一轮完成，用时 {time.time()-t0:.0f}s，exit={p.returncode}", file=sys.stderr)
    if p.returncode != 0:
        print(f"[ralph] hermes 非零退出，输出尾部：\n{p.stdout[-800:]}\n{p.stderr[-400:]}", file=sys.stderr)
    return p.stdout.strip()

def verify(verify_cmd: str, dir: str) -> tuple[bool, str]:
    p = subprocess.run(verify_cmd, shell=True, cwd=dir, capture_output=True, text=True, timeout=300)
    tail = (p.stdout + p.stderr).strip()
    tail = tail[-2000:]
    return p.returncode == 0, tail

def main() -> int:
    ap = argparse.ArgumentParser(description="Ralph Loop: 驱动 hermes 直到外部校验通过")
    ap.add_argument("--goal", default="")
    ap.add_argument("--goal-file", default="")
    ap.add_argument("--verify", required=True, help="校验命令，exit 0 = 目标达成")
    ap.add_argument("--max", type=int, default=5, dest="max_it")
    ap.add_argument("--dir", default=".")
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--yolo", action="store_true")
    a = ap.parse_args()

    goal = a.goal
    if a.goal_file:
        goal = open(a.goal_file).read().strip()
    if not goal:
        print("错误：--goal 或 --goal-file 必填", file=sys.stderr)
        return 2
    os.makedirs(a.dir, exist_ok=True)

    ok, vout = verify(a.verify, a.dir)
    if ok:
        print("[ralph] 校验本来就通过，无事可做。")
        return 0

    for i in range(1, a.max_it + 1):
        if i == 1:
            text = goal + f"\n\n【验收标准】完成前必须亲自运行 `{a.verify}`（在 {a.dir}），直到退出码为 0。当前它失败，输出：\n{vout[:1500]}"
            out = run_hermes(a.dir, text, resume=False, timeout_s=a.timeout, yolo=a.yolo)
        else:
            text = (f"外部 Ralph 校验仍未通过（第 {i-1} 轮后）。校验命令：`{a.verify}`，失败输出：\n{vout[:1500]}\n"
                    "请继续工作，修正直到该校验命令退出码为 0，然后告诉我结果。")
            out = run_hermes(a.dir, text, resume=True, timeout_s=a.timeout, yolo=a.yolo)
        ok, vout = verify(a.verify, a.dir)
        print(f"[ralph] 第 {i} 轮后校验：{'通过' if ok else '未通过'}", file=sys.stderr)
        if ok:
            print(f"目标达成（第 {i} 轮）。hermes 最后输出：\n{out[-1500:]}")
            return 0
    print(f"达到 {a.max_it} 轮上限仍未通过。最后校验输出：\n{vout}")
    print("hermes 最后输出：\n" + out[-1500:])
    return 1

if __name__ == "__main__":
    sys.exit(main())
