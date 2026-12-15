# IPCLCalc

IPCL 発注サイトへのレンズ発注を自動化する Windows 向けアプリです。測定データの CSV を読み込み、サイトへの入力、レンズ計算、計算結果 PDF の保存、下書き保存までを自動で行い、手入力の手間と入力ミスを減らします。

## 特徴

- **CSV から下書き保存まで一括処理**: `csv_dir` 内の `IPCLdata_*.csv` を順に処理します。患者情報、測定データ、ATA/WTW を Playwright で入力し、発注サイトに下書きを残します。
- **レンズタイプを自動選択**: 乱視 (`Cyl`) が 0 なら `IPCL V2.0 Mono`、それ以外は `IPCL V2.0 Toric` を選びます。
- **右眼・左眼・両眼に対応**: CSV の `eye` 列 (`右眼` / `左眼` / `両眼`) に応じて入力するタブと項目を切り替えます。両眼のときはバックアップ付きの注文にします。
- **計算結果 PDF を自動保存**: `IPCLdata_ID<患者ID>_<日時>.pdf` の名前で `pdf_dir` に保存します。
- **処理結果でファイルを仕分け**: 全件成功した CSV は `calculated_dir` へ、失敗があった CSV は `error_dir` へ移動します。
- **進捗が見える**: tkinter の進捗ウィンドウで、現在の件数と処理内容を表示します。
- **後片付けも自動**: 保存期間を過ぎた CSV・PDF とログを起動時に削除します。
- **単体 exe 配布に対応**: PyInstaller で Chromium を同梱した exe を作れます。

## インストール方法

1. 次の環境を用意します。
   - Windows
   - Python 3.13 以上
   - [uv](https://docs.astral.sh/uv/)
   - Google Chrome (処理後に下書き一覧を開くために使います)
2. 依存関係をインストールします。

   ```bash
   uv sync
   ```

3. Playwright の Chromium をインストールします。

   ```bash
   uv run playwright install chromium
   ```

4. リポジトリのルートに `.env` を作成し、発注サイトのログイン情報を書きます。

   ```env
   EMAIL=<ログインID>
   PASSWORD=<パスワード>
   ```

5. `utils/config.ini` を環境に合わせて編集します。フォルダは事前に作成しておきます。`pdf_dir` とログの保存先は、なければ自動で作成されます。

   | セクション | キー | 既定値 | 内容 |
   |---|---|---|---|
   | `Paths` | `csv_dir` | `C:\Shinseikai\IPCLCalc\csv` | 処理対象の CSV を置くフォルダ |
   | `Paths` | `calculated_dir` | `C:\Shinseikai\IPCLCalc\csv\calculated` | 処理成功した CSV の移動先 |
   | `Paths` | `error_dir` | `C:\Shinseikai\IPCLCalc\csv\error` | 失敗した CSV の移動先 |
   | `Paths` | `pdf_dir` | `C:\Shinseikai\IPCLCalc\csv\pdf` | PDF の保存先 |
   | `Paths` | `log_dir` | `C:\Shinseikai\IPCLCalc\logs` | ログの保存先 |
   | `Settings` | `headless` | `True` | `False` にするとブラウザを表示する |
   | `Settings` | `timeout` | `5000` | 画面操作のタイムアウト (ミリ秒) |
   | `Settings` | `file_retention_days` | `7` | CSV・PDF の保持日数 |
   | `LOGGING` | `log_level` | `INFO` | ログレベル |
   | `LOGGING` | `log_retention_days` | `7` | ログの保持日数 |
   | `Chrome` | `chrome_path` / `chrome_x86_path` | `C:\Program Files\...` | 下書き一覧を開く Chrome の場所 |
   | `URL` | `base_url` / `draft_url` | IPCL 発注サイトの URL | 発注画面と下書き一覧の URL |
   | `Appearance` | `font_size` / `window_width` / `window_height` | `11` / `450` / `150` | 進捗ウィンドウの表示 |

   `config.ini` は UTF-8 で保存します。

6. 初回起動します。手順は「使い方」を参照してください。

### 開発者向けコマンド

テストを実行します。

```bash
uv run pytest tests/ -v --tb=short
```

型チェックを行います。対象は `app` `service` `utils` `tests` です。

```bash
uv run pyright
```

exe をビルドします。Playwright の Chromium が `%LOCALAPPDATA%\ms-playwright` にある必要があります。`config.ini` と `.env` は exe に同梱されます。

```bash
uv run python build.py
```

## 使い方

1. 測定データの CSV を `csv_dir` に置きます。
   - ファイル名は `IPCLdata_*.csv` にします。
   - 文字コードは cp932 を先に試し、読めなければ UTF-8 で読みます。
   - 必要な列は `name`、`ID`、`sex`、`birthday`、`surgerydate`、`eye`、`R_SPH`、`L_SPH` などです。全列は `service/csv_handler.py` の `COLUMN_MAP` にあります。
   - `sex` は `男性` か `女性` にします。
   - `birthday` と `surgerydate` は `YYYYMMDD` (8桁) にします。
2. アプリを起動します。

   ```bash
   uv run python main.py
   ```

   exe 版は `IPCLCalc.exe` を実行します。
3. 進捗ウィンドウ「進行状況」に、処理中の件数と内容が表示されます。1 件ごとに次の順で処理します。
   1. 発注サイトにログイン
   2. 患者情報と手術日を入力
   3. 「レンズ計算・注文」を開き、眼のタブを選択
   4. 誕生日、測定データ、レンズタイプ、ATA/WTW を入力
   5. 計算を実行し、PDF を保存
   6. 「下書き保存」を実行
4. すべての処理が終わると、次のことが行われます。
   - PDF の保存先フォルダがエクスプローラーで開きます。
   - 下書き一覧が Chrome で開きます。
5. 下書き一覧で内容を確認し、発注を確定します。

CSV の行き先は次のとおりです。

| 結果 | 行き先 |
|---|---|
| 全件成功 | `calculated_dir` に同名で移動 |
| 1 件以上失敗、または読み込み失敗 | `error_dir` に `<元の名前>_error_<日時>.csv` で移動 |

`IPCLdata_*.csv` がなければ、何もせず終了します。

## トラブルシューティング

### Q. 「ログイン情報 EMAIL と PASSWORD が .env に設定されていません」と表示されます
**A.** `.env` がない、または `EMAIL` / `PASSWORD` が空です。リポジトリのルートに `.env` を作り、両方を設定してください。exe 版はビルド時点の `.env` が同梱されるため、変更後は再ビルドが必要です。

### Q. 「設定ファイルが見つかりません」と表示されます
**A.** `utils/config.ini` がありません。ファイルがあるか確認してください。解析エラーの場合は、セクション名やキーの書き間違いを確認し、UTF-8 で保存してください。

### Q. 何も処理されずに終了します
**A.** `csv_dir` に `IPCLdata_*.csv` がありません。ログに「処理するCSVファイルが見つかりませんでした」と出ます。`csv_dir` の設定とファイル名を確認してください。

### Q. CSV が `error_dir` に移動されました
**A.** 読み込みの失敗か、1 件以上の入力失敗です。ログの `処理中にエラーが発生しました` の行と、直後の患者 ID・名前・眼の行から、失敗した件を特定してください。`eye` 列が `右眼` / `左眼` / `両眼` 以外のときは「眼の値が不正です」で失敗します。直した CSV は `csv_dir` に戻して再実行します。移動時に日時が付くため、元のファイル名に戻してください。

### Q. 「下書き保存ボタンが無効のため、処理をスキップしました」とログに出ます
**A.** 発注サイトの入力内容が不足しているか、計算が完了していません。その件は失敗として扱われます。`headless = False` にして画面を見ながら再実行すると、原因を確認しやすくなります。

### Q. タイムアウトで失敗します
**A.** サイトの応答が遅い可能性があります。`config.ini` の `timeout` を大きくしてください。

```ini
[Settings]
timeout=10000
```

### Q. ブラウザが起動しません
**A.** Chromium が未インストールです。次のコマンドで入れてください。exe 版では、ビルド時に Chromium が同梱されていないと起動できません。

```bash
uv run playwright install chromium
```

### Q. ビルドで「Chromiumブラウザが見つかりません」と表示されます
**A.** `%LOCALAPPDATA%\ms-playwright` に Chromium がありません。前項のコマンドで Chromium を入れてから、もう一度ビルドしてください。

### Q. 下書き一覧の Chrome が開きません
**A.** `chrome_path` に Chrome がなければ `chrome_x86_path` を使います。どちらも違う場所の場合は、`config.ini` の `[Chrome]` を実際のインストール先に直してください。

### Q. ログはどこにありますか
**A.** `log_dir` の `IPCLCalc.log` です。日付が変わると `IPCLCalc.log.<日付>.log` に切り替わり、`log_retention_days` を過ぎたものは削除されます。

## ライセンス

このプロジェクトのライセンス情報については [LICENSE](docs/LICENSE) を参照してください。

## 更新履歴

更新履歴は [CHANGELOG.md](docs/CHANGELOG.md) を参照してください。
