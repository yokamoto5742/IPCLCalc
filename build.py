import subprocess
import sys
from pathlib import Path

PLAYWRIGHT_BROWSERS_ROOT = Path.home() / 'AppData' / 'Local' / 'ms-playwright'


def find_chromium_dirs() -> list[Path]:
    browser_dirs = [d for d in PLAYWRIGHT_BROWSERS_ROOT.glob('chromium*') if d.is_dir()]
    if not browser_dirs:
        sys.exit(f"[ERROR] Chromiumブラウザが見つかりません: {PLAYWRIGHT_BROWSERS_ROOT}")
    return browser_dirs


def build_executable() -> None:
    command = [
        "pyinstaller",
        "--name=IPCLCalc",
        "--windowed",
        "--icon=assets/IPCLCalc.ico",
        "--add-data", "utils/config.ini;.",
        "--add-data", ".env;.",
        "--hidden-import", "playwright",
        "--hidden-import", "playwright.sync_api",
        "--collect-all", "playwright",
    ]

    for browser_dir in find_chromium_dirs():
        command.extend([
            "--add-data",
            f"{browser_dir};playwright/driver/package/.local-browsers/{browser_dir.name}"
        ])
        print(f"[OK] {browser_dir.name} を含めました")

    command.append("main.py")

    print("\nPyInstallerを実行中...")
    subprocess.run(command, check=True)

    print("\n[OK] 実行ファイルのビルドが完了しました。")


if __name__ == "__main__":

    try:
        subprocess.run(
            [sys.executable, "-c", "from playwright.sync_api import sync_playwright"],
            check=True,
            capture_output=True
        )
        print("[OK] Playwrightがインストールされています")
    except subprocess.CalledProcessError:
        print("[ERROR] エラー: Playwrightがインストールされていません。")
        sys.exit(1)

    build_executable()
