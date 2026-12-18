import subprocess

from utils.config_manager import load_config


def launch_draft_page() -> None:
    config = load_config()
    draft_url = config.get('URL', 'draft_url').strip('"')
    # start の最初の空文字はウィンドウタイトル。msedge は App Paths に登録された Edge を指す
    subprocess.Popen(['cmd', '/c', 'start', '', 'msedge', draft_url])


if __name__ == "__main__":
    launch_draft_page()
