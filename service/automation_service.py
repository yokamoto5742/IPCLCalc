import logging
from pathlib import Path

from playwright.sync_api import sync_playwright

from service import csv_handler
from service.auth_service import AuthService
from service.browser_manager import BrowserManager
from service.patient_workflow_executor import PatientWorkflowExecutor
from service.save_service import SaveService
from utils.config_manager import get_credentials, load_config
from widgets.progress_window import ProgressWindow

logger = logging.getLogger(__name__)


class IPCLOrderAutomation:
    def __init__(self) -> None:
        email, password = get_credentials()
        config = load_config()

        self.csv_dir = Path(config.get('Paths', 'csv_dir'))
        self.calculated_dir = Path(config.get('Paths', 'calculated_dir'))
        self.error_dir = Path(config.get('Paths', 'error_dir'))
        self.pdf_dir = Path(config.get('Paths', 'pdf_dir'))
        self.pdf_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"PDFダウンロード先: {self.pdf_dir}")

        base_url = config.get('URL', 'base_url')
        headless = config.getboolean('Settings', 'headless')
        browser_channel = config.get('Settings', 'browser_channel')
        timeout = config.getint('Settings', 'timeout')

        self.progress_window = ProgressWindow()
        self.browser_manager = BrowserManager(headless, browser_channel)

        auth_service = AuthService(base_url, email, password)
        save_service = SaveService(self.pdf_dir, self.calculated_dir)

        self.workflow_executor = PatientWorkflowExecutor(
            auth_service,
            save_service,
            self.progress_window,
            timeout,
        )
        self.save_service = save_service

    def _read_csv_data(self, csv_path: Path) -> list[dict]:
        self.progress_window.update(f"CSVファイルを読み込み中...\n{csv_path.name}")
        all_data = csv_handler.read_csv_file(csv_path)
        self.progress_window.update(f"{len(all_data)}件のデータを読み込みました")
        return all_data

    def _process_single_record(self, idx: int, total: int, data: dict) -> bool:
        logger.info(f"[{idx}/{total}件目を処理中…]")
        logger.info(f"  患者ID: {data['id']}, 名前: {data['name']}, 眼: {data['eye']}")
        self.progress_window.update(
            f"[{idx}/{total}件目を処理中…]\n患者ID: {data['id']}\n名前: {data['name']}\n眼: {data['eye']}"
        )

        with sync_playwright() as p:
            browser = self.browser_manager.create_browser(p)
            page = browser.new_context(accept_downloads=True).new_page()

            try:
                return self.workflow_executor.execute(page, idx, total, data)
            finally:
                browser.close()

    def process_csv_file(self, csv_path: Path):
        logger.info(f"処理開始: {csv_path.name}")

        try:
            all_data = self._read_csv_data(csv_path)
        except Exception as e:
            logger.exception(f"CSVファイルの読み込み中にエラーが発生しました: {e}")
            self.progress_window.update("[ERROR] CSVファイルの読み込みに失敗しました")
            self.save_service.move_csv_to_error(csv_path, self.error_dir)
            return

        failed_count = 0

        for idx, data in enumerate(all_data, 1):
            if self.progress_window.cancelled:
                # 途中まで下書き保存済みのため、そのまま再実行されないようエラーフォルダに移す
                logger.warning(f"処理が中止されたため、{csv_path.name} をエラーフォルダに移動します")
                self.save_service.move_csv_to_error(csv_path, self.error_dir)
                return
            if not self._process_single_record(idx, len(all_data), data):
                failed_count += 1

        if failed_count == 0:
            self.save_service.move_csv_to_calculated(csv_path)
        else:
            self.save_service.move_csv_to_error(csv_path, self.error_dir)
            logger.error(
                f"一部のレコードでエラーが発生しました: {csv_path.name} "
                f"(失敗: {failed_count}/{len(all_data)}件)"
            )
            self.progress_window.update(
                f"[ERROR] {csv_path.name}\n"
                f"エラーが発生しました ({failed_count}/{len(all_data)}件失敗)\n"
                f"エラーフォルダに移動しました"
            )

        logger.info(f"処理完了: {csv_path.name}")

    def process_all_csv_files(self) -> bool:
        """進行状況ウィンドウを閉じて中止された場合は False を返す"""
        csv_files = list(self.csv_dir.glob('IPCLdata_*.csv'))

        if not csv_files:
            logger.warning("処理するCSVファイルが見つかりませんでした")
            return True

        self.progress_window.create()

        try:
            logger.info(f"{len(csv_files)}件のCSVファイルを処理します")
            self.progress_window.update(f"{len(csv_files)}件のCSVファイルを処理します")

            for idx, csv_file in enumerate(csv_files, 1):
                if self.progress_window.cancelled:
                    break
                logger.info(f"[{idx}/{len(csv_files)}件目を処理中…]")
                self.progress_window.update(f"[{idx}/{len(csv_files)}件目のファイルを処理中…]\n{csv_file.name}")
                self.process_csv_file(csv_file)

            if self.progress_window.cancelled:
                logger.warning("進行状況ウィンドウが閉じられたため、処理を中止しました")
                return False

            logger.info("すべてのファイルの処理が完了しました")
            logger.info(f"PDFの保存先: {self.pdf_dir}")
            self.progress_window.update(f"すべてのファイルの処理が完了しました\n\nPDFの保存先:\n{self.pdf_dir}")
            return True

        finally:
            self.progress_window.close()
