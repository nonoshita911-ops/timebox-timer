
#!/usr/bin/env python3
import time
import sys
import threading
import select
import termios
import tty

# ANSI colors
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"
CLEAR  = "\033[2J\033[H"

WORK_MINUTES  = 25
BREAK_MINUTES = 5

BAR_WIDTH = 30

def fmt_time(seconds):
    m, s = divmod(seconds, 60)
    return f"{m:02d}:{s:02d}"

def progress_bar(elapsed, total, color):
    filled = int(BAR_WIDTH * elapsed / total)
    bar = "█" * filled + "░" * (BAR_WIDTH - filled)
    return f"{color}{bar}{RESET}"

def draw(phase, elapsed, total, session, paused):
    remaining = total - elapsed
    color = GREEN if phase == "work" else CYAN
    label = "🍅 作業中" if phase == "work" else "☕ 休憩中"
    pct = int(100 * elapsed / total)

    print(CLEAR, end="")
    print(f"\n  {BOLD}{label}  —  セッション {session}{RESET}\n")
    print(f"  {progress_bar(elapsed, total, color)}")
    print(f"\n  残り時間: {BOLD}{color}{fmt_time(remaining)}{RESET}  ({pct}%)")
    if paused:
        print(f"\n  {YELLOW}{BOLD}⏸  一時停止中{RESET}")
    else:
        print(f"\n  {DIM}[Space] 一時停止  [S] スキップ  [Q] 終了{RESET}")

def notify(msg):
    # macOS notification
    import subprocess
    subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "タイムボックスタイマー"'], capture_output=True)

def getch_nonblocking():
    """Return a character if one is available, else None."""
    if select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.read(1)
    return None

def run_phase(phase, minutes, session):
    total = minutes * 60
    elapsed = 0
    paused = False

    old_settings = termios.tcgetattr(sys.stdin)
    tty.setraw(sys.stdin.fileno())

    try:
        while elapsed < total:
            draw(phase, elapsed, total, session, paused)
            time.sleep(0.5)

            ch = getch_nonblocking()
            if ch:
                ch = ch.lower()
                if ch == 'q':
                    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                    print(CLEAR)
                    print("  お疲れ様でした！\n")
                    sys.exit(0)
                elif ch == ' ':
                    paused = not paused
                elif ch == 's':
                    break

            if not paused:
                elapsed += 1 if elapsed < total else 0
                if elapsed >= total:
                    break
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)

def main():
    print(CLEAR)
    print(f"\n  {BOLD}{CYAN}タイムボックスタイマー{RESET}")
    print(f"  作業 {WORK_MINUTES}分 → 休憩 {BREAK_MINUTES}分 のサイクルを繰り返します\n")
    print(f"  {DIM}Enterキーでスタート…{RESET}")
    input()

    session = 1
    while True:
        run_phase("work", WORK_MINUTES, session)
        notify(f"セッション {session} 完了！休憩しましょう。")

        run_phase("break", BREAK_MINUTES, session)
        notify("休憩終了！次のセッションを始めましょう。")

        session += 1

if __name__ == "__main__":
    main()
