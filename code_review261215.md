# コードレビュー 2026-12-15

対象: `main.py` `build.py` `service/` `utils/` `widgets/` (v1.0.0, コミット 9093fcc)
観点: 可読性・メンテナンス性・KISS

確認したこと:

- `uv run pytest tests/ -q` → 141 件パス
- `uv run pyright` → 19 エラー (本体 7 件、テスト 12 件)
- CSV 読み込みの重複は、スクラッチの再現スクリプトで確認した (後述 1-1)

---

## 総評

サービスごとにクラスを分け、Playwright の操作を `PatientWorkflowExecutor` にまとめているため、処理の流れは追いやすい。一方で次の 3 点が目立つ。

1. **失敗を握りつぶす箇所が多い。** 例外を `logger.warning` に変えて処理を続けるため、入力漏れのまま下書きが保存され、CSV も「計算済」に移る。
2. **同じ処理の繰り返し。** 右眼/左眼の入力、日付入力のリトライ、`load_config()` の呼び出しが何度も書かれている。
3. **使われていない値や、名前と中身が合わない箇所。** 戻り値の `pdf_path`、引数の `patient_name`、設定の `pdf_dir` / `log_dir`、「ブラウザを開いたままにします」というログ (実際には閉じる) など。

まずバグ (優先度 高) を直し、そのあとリファクタリング (中) に進むのがよい。

---

## 1. 優先度 高 (バグ・誤動作)

### 1-1. CSV の文字コード判定で行が重複する — `service/csv_handler.py:8-58`

`all_data` がループの外にある。cp932 で読む途中で `UnicodeDecodeError` が出ると、それまでに追加した行が残ったまま utf-8 で最初から読み直す。

再現: UTF-8 の CSV (ASCII 301 行 + 末尾に「あ」を含む 1 行) を読むと、**302 行のはずが 537 行**になった。発注の重複につながる。

また、cp932 で「たまたまデコードできてしまう」UTF-8 (漢字の多くが該当) は文字化けしたまま読まれる。名前はログにしか使っていないので実害は小さいが、知っておくべき挙動。

```python
COLUMN_MAP = {
    'name': 'name',
    'id': 'ID',
    # ... 残りの列
}


def read_csv_file(csv_path: Path) -> list[dict[str, str]]:
    try:
        text = csv_path.read_text(encoding='cp932')
    except UnicodeDecodeError:
        text = csv_path.read_text(encoding='utf-8')

    reader = csv.DictReader(io.StringIO(text))
    return [{key: row[column] for key, column in COLUMN_MAP.items()} for row in reader]
```

先にファイル全体をデコードすれば、部分的に追加されることはない。列の対応表を定数にしたので、関数本体も 5 行になる。

### 1-2. 入力の失敗を握りつぶし、不完全なまま下書き保存する — `service/patient_service.py`

- 性別 (15-25 行目)、手術日 (27-45 行目)、誕生日 (51-60 行目) は、失敗しても warning か error のログを出すだけで処理を続ける。
- そのため `execute()` は `True` を返し、CSV は `calculated` に移る。**入力漏れの注文が、成功扱いで下書きとして残る。**
- 医療用レンズの発注なので、入力に失敗したら例外を上げてそのレコードを失敗扱いにするほうが安全。フォールバックのセレクタが本当に必要か (サイトの実際の DOM で両方とも使われるのか) も確認したい。不要なら 1 本にすれば、関数はおよそ半分の長さになる。

### 1-3. `build.py` が成功しても終了コード 1 で終わる — `build.py:57, 73-75`

`build_executable()` は成功しても `return None` で終わり、呼び出し側は `if result is None: sys.exit(1)` としている。成功と失敗を区別できていない。

あわせて、`get_playwright_browsers_path()` が `None` を返したとき (ブラウザがない) は `[ERROR]` を表示するだけでビルドを続け、Chromium のない exe ができる。

```python
def build_executable() -> None:
    browsers_root = Path.home() / 'AppData' / 'Local' / 'ms-playwright'
    browser_dirs = [d for d in browsers_root.glob('chromium*') if d.is_dir()]
    if not browser_dirs:
        sys.exit("[ERROR] Chromiumブラウザが見つかりません")
    ...
    subprocess.run(command, check=True)  # 失敗時は CalledProcessError で止まる
```

`os.path` と `pathlib` も混在しているので、`pathlib` にそろえる。

### 1-4. 進捗ウィンドウが「1 秒後に閉じる」予約は実行されない — `service/automation_service.py:146-148`

`after(1000, close)` は Tk のイベントループが回らないと実行されない。このあとは `update()` も `mainloop()` も呼ばないので、ウィンドウはプロセスの終了まで残る。`self.progress_window.close()` を直接呼べば足りる。

`progress_window.progress_window.after` という二重の属性アクセスも読みにくい。`ProgressWindow` の内部属性 (`progress_window`) は外から触らないようにする。属性名も `window` に変えると `self.progress_window.window` となり、紛らわしさが減る。

### 1-5. ログの内容が実際の動作と違う — `service/patient_workflow_executor.py:78`

`save_draft()` が失敗すると「ブラウザを開いたままにします。手動で確認してください。」と出力するが、呼び出し元の `finally` で `browser.close()` を実行している。ログを「下書き保存に失敗しました」などに直す。

---

## 2. 優先度 中 (リファクタリング)

### 2-1. 右眼/左眼の入力を対応表とループにまとめる — `service/lens_calculator_service.py`

右眼と左眼で同じ 11 行が 2 回、ATA/WTW で 3 行が 2 回、レンズ種別の判定も 2 回書かれている。また、`eye in ['両眼', '右眼']` の判定が 6 か所にある。

```python
FRAME = '#calculatorFrame'

# 入力欄の名前 → CSV データのキー (前に r_ / l_ を付けて使う)
MEASUREMENT_FIELDS = {
    'spherical': 'sph', 'cylinder': 'cyl', 'axis': 'axis', 'acd': 'acd',
    'pachy': 'pachy', 'clr': 'clr', 'k1': 'k1', 'k1_axis': 'k1_axis',
    'k2': 'k2', 'sia': 'sia', 'ins': 'ins',
    'ata': 'ata', 'casia_manual': 'casia_wtw_m', 'caliper_manual': 'caliper_wtw',
}
EYE_SIDES = {'両眼': ['r', 'l'], '右眼': ['r'], '左眼': ['l']}


def fill_eye_data(page: Page, data: dict[str, str], eye: str) -> None:
    frame = page.frame_locator(FRAME)
    for side in EYE_SIDES[eye]:
        for field, key in MEASUREMENT_FIELDS.items():
            frame.locator(f'input[name="OrderDetail[{side}_{field}]"]').fill(data[f'{side}_{key}'])
        lens = 'IPCL V2.0 Mono' if float(data[f'{side}_cyl']) == 0 else 'IPCL V2.0 Toric'
        frame.locator(f'input[name="OrderDetail[ipcl_{side}]"][value="{lens}"]').check()
```

- 93 行がおよそ 30 行になり、項目の追加は対応表に 1 行足すだけになる。
- 測定データ → レンズ種別 → ATA/WTW という入力順をサイトが求めていないか、変更前に確認すること。順序が必要なら、ループを 3 つに分ける。
- `EYE_SIDES[eye]` は未知の値で `KeyError` になる。現状は何も入力せずに進むので、この点も改善になる。
- `select_eye_tab` の右眼・左眼の分岐も `frame.locator(f'a:has-text("{eye}")').click()` の 1 行にまとめられる。

### 2-2. staticmethod だけのクラスをモジュール関数にする

`PatientService` `LensCalculatorService` `CSVHandler` はどれも状態を持たず、staticmethod だけのクラスになっている。それをインスタンス化して `PatientWorkflowExecutor` に注入しているので、コンストラクタの引数が 6 個に増えている。

- モジュール関数にすれば、`execute()` からは `patient_service.fill_patient_info(page, data)` のように呼べる。
- テストは `mocker.patch('service.patient_workflow_executor.patient_service.fill_patient_info')` で差し替えられる。
- `BrowserManager.create_context` / `create_page` も 1 行のラッパーなので、呼び出し元で `browser.new_context(accept_downloads=True).new_page()` と書けば済む。

テストの書き換えが大きいので、1-1 から 1-5 を直してから着手する。

### 2-3. 例外処理を 1 か所にまとめる

同じ例外を 3 段で捕まえ、ログを出している。

| 場所 | 処理 |
|---|---|
| `save_service.click_save_pdf_button` | `logger.error` して再送出 |
| `PatientWorkflowExecutor.execute` | `logger.exception` して `False` を返す |
| `IPCLOrderAutomation._process_single_record` | `logger.exception` して `False` を返す |

同じエラーが最大 3 回ログに出る。`execute()` の try/except だけを残し、ほかの 2 か所は外す。

### 2-4. 使われていない戻り値と引数を消す

- `execute()` が返す `tuple[bool, Path | None]` の `pdf_path` は、呼び出し側で `_` として捨てている。しかも実際の値は `str` なので、Pyright がエラーを出している。戻り値は `bool` だけにする。
- `click_save_pdf_button` の引数 `patient_name` は使われていない。
- `process_csv_file` の `all_success` は `failed_count == 0` と同じ意味なので不要。
- `utils/config_manager.save_config` は、どこからも呼ばれていない。

### 2-5. 設定の読み込みと `.env` の読み込みを 1 回にする

- `load_config()` は 1 回の実行で 6 回呼ばれ、そのたびに ini ファイルを開いている (`main` `IPCLOrderAutomation` `ProgressWindow` `get_log_level` `cleanup_old_files_in_directories` `launch_draft_page`)。`functools.cache` を付けるか、`main` で 1 回読んで引数で渡す。
- `load_environment_variables()` は import 時と `IPCLOrderAutomation.__init__` で 2 回呼ばれている。import 時の 1 回だけでよい。
- `EMAIL` / `PASSWORD` が未設定だと、`None` のまま `fill()` に渡されて、Playwright の分かりにくいエラーになる。起動時に検査して、日本語のメッセージで止める。

### 2-6. 設定値と実際に使うパスが合っていない — `utils/config.ini`

| キー | 実際の扱い |
|---|---|
| `Paths.pdf_dir` | 本体では使わず、`csv_dir / 'pdf'` を作っている。古いファイルの削除処理だけが `pdf_dir` を読む |
| `Paths.log_dir` | どこからも読まれない。ログは `プロジェクトルート / LOGGING.log_directory` に出る |

frozen 実行時のプロジェクトルートは `_internal` の中になる。運用者が `C:\Shinseikai\IPCLCalc\logs` を見てもログはない。`pdf_dir = Path(config.get('Paths', 'pdf_dir'))` と `log_dir` を使うようにして、片方の値はキーごと消す。

### 2-7. `setup_logging` が業務データを削除している — `utils/log_rotation.py:44`

ログの初期化の中で `cleanup_old_files_in_directories` を呼び、`calculated` / `error` / `pdf` の 7 日より古いファイルを削除している。関数名から想像できない副作用で、保持期間もログ用の `log_retention_days` を流用している。

`main()` から `cleanup_old_files(...)` として明示的に呼び、保持日数の設定キーも分けることを勧める。PDF を 7 日で消してよいかは、運用側にも確認したい。

### 2-8. レコードごとにブラウザを起動してログインし直している — `automation_service.py:70-86`

1 件ごとに `sync_playwright()` の起動、Chromium の起動、ログインをしている。確実だが遅い。サイトが 1 セッションで連続入力を許すなら、CSV 1 ファイルにつき 1 回の起動にまとめられる。ただし現状でも動作に問題はなく、単純さを優先して今のままでもよい。

---

## 3. 優先度 低 (細かい点)

- **型ヒントの不足**: 戻り値の `-> None` がほとんどの関数にない。`_convert_date_format(date_value)` は引数にも型がない。規約 (`python-coding.md`) では必須。
- **Pyright の本体エラー 7 件**:
  - `automation_service.py:42` `os.getenv` が返す `str | None` を `str` の引数に渡している (2 件。2-5 の検査で解消する)。
  - `patient_service.py:20,35` 未使用の `e`。`except Exception:` にする。
  - `patient_workflow_executor.py:80` 戻り値の型の不一致 (2-4 で解消する)。
  - `config_manager.py:15` と `browser_manager.py:18` の `sys._MEIPASS`。`getattr(sys, '_MEIPASS')` にするか、`# type: ignore[attr-defined]` を付ける。
- **テストが古い**: `test_automation_service.py:210, 245-248` は、もう存在しない `update_progress` / `create_progress_window` / `close_progress_window` を代入している。インスタンスへの代入なのでテストは通るが、何も検証していない。ほかに未使用の変数・import が 8 件ある。
- **プレースホルダのない f-string**: `build.py:56` と `automation_service.py:95`。
- **`move_csv_to_error(csv_path, error_dir)` の非対称**: `calculated_dir` はコンストラクタで受け取るのに、`error_dir` は毎回引数で渡している。どちらかにそろえる。
- **`draft_launch.py`**: `strip('"')` の対象になる引用符は、ini の値にない。`chrome_x86_path` も存在するか確認していない。どちらもないときは `FileNotFoundError` になる。
- **固定値**: `save_draft` の `timeout=2000` だけ設定の `timeout` を使っていない。
- **既定値の食い違い**: `ProgressWindow` の `window_width` の fallback は 500 だが、ini の値は 450。
- **`_convert_date_format`**: `str(date_value)` を 2 回書いている。`yyyymmdd` 以外はそのまま返しているが、CSV の日付が常に 8 桁なら、`datetime.strptime(s, '%Y%m%d').strftime('%d/%m/%Y')` にすると不正値を検出できる。
- **`.env` を exe に同梱している** (`build.py:27`): ログイン情報が `_internal/.env` に平文で置かれる。CLAUDE.md にある既知の仕様だが、exe の配布先は限定すること。

---

## 4. 推奨する進め方

```
1. 1-1 CSV 重複の修正         → 検証: UTF-8 の後半に cp932 外の文字がある CSV のテストを追加してパス
2. 1-2 入力失敗を例外にする    → 検証: 性別・日付の入力失敗で execute() が False を返すテスト
3. 1-3 / 1-4 / 1-5 の修正      → 検証: build.py が成功時に終了コード 0、全テストがパス
4. 2-1 対応表とループへの置き換え → 検証: 既存の lens_calculator のテストで fill の呼び出し引数が同じ
5. 2-3〜2-7 の整理              → 検証: pytest 全件と pyright の本体エラー 0
6. 2-2 モジュール関数化 (任意)   → 検証: テストを書き換えたうえで全件パス
```
