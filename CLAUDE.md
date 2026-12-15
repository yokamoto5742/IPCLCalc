# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 概要

IPCL 発注サイトへのレンズ発注を Playwright で自動化する Windows 向けアプリ。`csv_dir` の CSV ごとに発注内容を入力して下書き保存し、処理済み CSV を `calculated` / `error` に移動、PDF を `pdf_dir` に保存する。GUI は tkinter の進捗ウィンドウ `widgets/progress_window.py` のみ。

- 実行: `uv run python main.py`
- exe ビルド: `uv run python build.py` (PyInstaller。`%LOCALAPPDATA%\ms-playwright` の chromium をバンドルに同梱する)

## 注意点

- バージョンを上げるときは `pyproject.toml` と `app/__init__.py` の `__version__` を両方更新し、`docs/CHANGELOG.md` と番号をそろえる。
- `commit.md` の `changelog-updater` エージェントは、実際には `pychangelog-updater` という名前。
- Pyright の対象は `app` `service` `utils` `tests` のみで、`widgets` と `main.py` は含まれない。
- `utils/config.ini` は UTF-8 で読み書きする。frozen 実行時は `sys._MEIPASS` から読む。`Paths` セクションは `C:\Shinseikai\IPCLCalc\...` の絶対パス。
- ログイン情報 `EMAIL` / `PASSWORD` は `.env` から `utils/config_manager.py` の import 時に読み込む。`.env` は gitignore 対象だが exe には同梱される。
- 入力 CSV は cp932 を先に試し、失敗したら utf-8 で読む。テストのフィクスチャも cp932 で書く。
