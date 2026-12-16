# 変更履歴

このプロジェクトのすべての重要な変更は、このファイルに記録されます。

フォーマットは [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) に基づいており、
バージョン番号は [Semantic Versioning](https://semver.org/lang/ja/) に従っています。

## [Unreleased]

## [1.2.0] - 2026-12-16
### 追加
- 設定 Settings.browser_channel を追加し、自動入力に使うブラウザを選べるようにした
- 既定値は msedge で、chrome に変えると Google Chrome を使う

### 変更
- 自動入力に、exe に同梱した Chromium ではなく、PC にインストール済みの Microsoft Edge を使うようにした
- exe のビルドで Chromium を同梱しなくなり、配布サイズが約 1GB 小さくなった
- 配布先の PC には Microsoft Edge が必要になった。Edge がない PC では browser_channel を chrome に変えて Google Chrome を使う
- README と CLAUDE.md の記述を新しい仕様に合わせて更新した

## [1.1.3] - 2026-12-16
### 修正
- 発注サイトの誕生日入力欄のプレースホルダーが dd/mm/yyyy から yyyy/mm/dd に変わったため、欄が見つからずタイムアウトしていた不具合を修正した
- 誕生日入力欄をプレースホルダーではなく id の #orderdetail-date_of_birth で探すようにし、プレースホルダーが変わっても影響を受けないようにした

## [1.1.2] - 2026-12-16
### 修正
- 手術日と誕生日の入力値が dd/mm/yyyy 形式になっていた不具合を修正した
- CSV の 8 桁の日付 yyyymmdd を、発注サイトの入力形式に合わせて yyyy/mm/dd 形式に変換するようにした

## [1.1.1] - 2026-12-15
### 変更
- 状態を持たず staticmethod だけだった PatientService、LensCalculatorService、CSVHandler をモジュール関数にした
- PatientWorkflowExecutor のコンストラクタから patient_service と lens_calculator_service の引数を削除し、モジュールの関数を直接呼ぶようにした
- BrowserManager の 1 行だけのラッパー create_context と create_page を削除し、呼び出し元で browser.new_context(accept_downloads=True).new_page() と書くようにした
- アプリの動作は変わらない

## [1.1.0] - 2026-12-15
### 追加
- 設定 Settings.file_retention_days を追加し、calculated・error・pdf フォルダの古いファイルを残す日数を指定できるようにした
- 既定値は従来どおり 7 日とした

### 変更
- 古いファイルの削除をログの初期化から切り離し、main から明示的に呼ぶようにした
- PDF の保存先に設定 Paths.pdf_dir を使うようにした。以前は csv_dir の下に pdf フォルダを作っていたが、パスの値は同じである
- ログの出力先に設定 Paths.log_dir を使うようにした。以前は exe 実行時に _internal/logs に出力されていた
- 設定ファイルの読み込みをキャッシュし、config.ini を 1 回だけ読むようにした
- .env の読み込みは import 時の 1 回だけにした
- 同じ例外が 3 か所で捕捉されて最大 3 回ログに出ていたのを、PatientWorkflowExecutor.execute の 1 か所にまとめた
- 使われていない戻り値と引数を整理した
- execute は成否の bool だけを返すようにした
- click_save_pdf_button から patient_name 引数と戻り値を削除した
- process_csv_file から all_success を削除した

### 修正
- EMAIL と PASSWORD が .env に未設定のとき、None のまま入力されて原因の分かりにくいエラーになっていた不具合を修正した
- 未設定のときは起動時に日本語のメッセージを表示して停止するようにした

### 削除
- どこからも呼ばれていない save_config を削除した
- 不要になった設定キー LOGGING.log_directory を削除した

## [1.0.4] - 2026-12-15
### 修正
- 眼の値が両眼・右眼・左眼以外のとき、何も入力せずに処理が進んで入力漏れのまま下書き保存されていた不具合を修正した
- この場合は例外を送出し、そのレコードを失敗として扱って CSV をエラーフォルダに移動するようにした

### 変更
- 右眼と左眼で繰り返していた入力処理を、入力欄と CSV キーの対応表とループにまとめた
- 入力欄への入力内容と順序は変わらないことをテストで確認した

## [1.0.3] - 2026-12-15
### 修正
- ビルドに成功しても終了コード 1 で終わっていた不具合を修正した
- Chromium ブラウザが見つからないときは、ビルドを続けずにエラーで終了するようにした
- 処理完了後に進捗ウィンドウが閉じず、プロセスが終了するまで残っていた不具合を修正した
- 下書き保存に失敗したときのログが実際の動作と異なっていたため、「下書き保存に失敗しました」と表示するようにした

### 変更
- build.py のパス操作を os.path から pathlib にそろえた
- 進捗ウィンドウの内部属性 progress_window を window に改名した

## [1.0.2] - 2026-12-15
### 修正
- 性別・手術日・誕生日の入力に失敗しても処理が続き、入力漏れのまま下書き保存されて CSV が計算済フォルダに移動する不具合を修正した
- これらの入力に失敗したときは例外を送出し、そのレコードを失敗として扱って CSV をエラーフォルダに移動するようにした
- 性別と手術日は別の方法での再試行を残し、両方の方法で失敗したときに失敗として扱うようにした

## [1.0.1] - 2026-12-15
### 修正
- cp932 での CSV 読み込みが途中で失敗したとき、utf-8 で読み直した際に行が重複する不具合を修正した
- CSV はファイル全体を先にデコードしてから行を読み込むようにした

## [1.0.0] - 2026-12-15
- 初版リリース
