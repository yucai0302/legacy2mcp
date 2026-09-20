#!/usr/bin/env python3
"""night-trigger — night-shift 夜间队列触发器（跨平台，零依赖）。

用法：
  python tools/night_trigger.py --check      # 查看当前是否在夜窗口、是否启用
  python tools/night_trigger.py --run        # 在窗口内则执行夜间队列
  python tools/night_trigger.py --run --force  # 无视窗口立即执行（白天调试/补跑）
  python tools/night_trigger.py --install    # 注册 OS 每日定时任务（Windows 直接注册，Unix 打印 cron 行）
  python tools/night_trigger.py --uninstall  # 移除 Windows 定时任务

所有参数（开始时间、开关、并行度、agent 命令）都在 night-shift.config.json 里改，
不需要改本脚本。
"""
import argparse
import datetime
import json
import os
import platform
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
DEFAULT_CONFIG = os.path.join(ROOT_DIR, "night-shift.config.json")
TASK_NAME = "night-shift-runner"


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)["night_run"]


def parse_hhmm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def in_window(now_minutes, start, end):
    if start <= end:  # 普通窗口，如 01:00-07:00
        return start <= now_minutes < end
    # 跨零点窗口，如 22:00-07:00
    return now_minutes >= start or now_minutes < end


def status_line(cfg):
    now = datetime.datetime.now()
    cur = now.hour * 60 + now.minute
    start, end = parse_hhmm(cfg["window_start"]), parse_hhmm(cfg["window_end"])
    inside = in_window(cur, start, end)
    return (
        f"enabled={cfg['enabled']}  dry_run={cfg.get('dry_run', False)}\n"
        f"window={cfg['window_start']}~{cfg['window_end']}  "
        f"now={now.strftime('%H:%M')}  in_window={inside}\n"
        f"queue_freeze_time={cfg['queue_freeze_time']}  max_parallel={cfg['max_parallel']}\n"
        f"agent_command={cfg['agent_command']}"
    ), inside


def log_path():
    d = os.path.join(ROOT_DIR, "reports", "logs")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, datetime.date.today().strftime("%Y-%m-%d") + "_trigger.log")


def run(cfg, force):
    msg, inside = status_line(cfg)
    print(msg)
    if not cfg["enabled"]:
        print("[skip] night_run.enabled=false，未执行。要开启请改 night-shift.config.json")
        return 0
    if not inside and not force:
        print("[skip] 当前不在夜窗口内。立即补跑请加 --force")
        return 0
    if cfg.get("dry_run"):
        print("[dry_run] 只打印不执行。关闭请把 dry_run 改为 false")
        return 0

    header = f"\n===== {datetime.datetime.now().isoformat(timespec='seconds')} trigger start =====\n"
    print(f"[run] 启动夜间队列，日志写入 {log_path()}")
    with open(log_path(), "a", encoding="utf-8") as log:
        log.write(header + msg + "\n")
        log.flush()
        proc = subprocess.run(
            cfg["agent_command"], shell=True, cwd=ROOT_DIR,
            stdout=log, stderr=subprocess.STDOUT, text=True,
        )
        log.write(f"===== exit code {proc.returncode} =====\n")
    print(f"[done] exit code = {proc.returncode}")
    return proc.returncode


def install(cfg):
    if platform.system() == "Windows":
        py = sys.executable
        trig = f'"{py}" "{os.path.abspath(__file__)}" --run'
        cmd = [
            "schtasks", "/Create", "/F", "/TN", TASK_NAME,
            "/TR", trig, "/SC", "DAILY", "/ST", cfg["window_start"],
        ]
        print("[install] " + " ".join(cmd))
        return subprocess.call(cmd)
    cron = f'{cfg["window_start"].split(":")[1]} {cfg["window_start"].split(":")[0]} * * * cd {ROOT_DIR} && {sys.executable} {os.path.abspath(__file__)} --run >> reports/logs/cron.log 2>&1'
    print("[install] 非 Windows 系统，请把下面这行加入 crontab（crontab -e）：\n")
    print(cron)
    return 0


def uninstall():
    if platform.system() == "Windows":
        return subprocess.call(["schtasks", "/Delete", "/F", "/TN", TASK_NAME])
    print("[uninstall] 请手动从 crontab 删除 night_trigger 相关行")
    return 0


def main():
    ap = argparse.ArgumentParser(description="night-shift 夜间队列触发器")
    ap.add_argument("--config", default=DEFAULT_CONFIG)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--run", action="store_true")
    g.add_argument("--install", action="store_true")
    g.add_argument("--uninstall", action="store_true")
    ap.add_argument("--force", action="store_true", help="无视夜窗口立即执行")
    args = ap.parse_args()

    cfg = load_config(args.config)
    if args.check:
        print(status_line(cfg)[0])
        return 0
    if args.run:
        return run(cfg, args.force)
    if args.install:
        return install(cfg)
    if args.uninstall:
        return uninstall()


if __name__ == "__main__":
    sys.exit(main())
