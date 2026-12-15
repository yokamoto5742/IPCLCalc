import os
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from service.automation_service import IPCLOrderAutomation


def make_config(base_dir: Path) -> Mock:
    """base_dir 配下のパスを返す設定モックを作る"""
    values = {
        ('URL', 'base_url'): 'https://example.com',
        ('Paths', 'csv_dir'): str(base_dir / 'csv'),
        ('Paths', 'calculated_dir'): str(base_dir / 'calculated'),
        ('Paths', 'error_dir'): str(base_dir / 'error'),
        ('Paths', 'pdf_dir'): str(base_dir / 'pdf'),
    }
    config = Mock()
    config.get.side_effect = lambda section, key: values[(section, key)]
    config.getboolean.return_value = True
    config.getint.return_value = 5000
    return config


class TestIPCLOrderAutomation:
    """IPCLOrderAutomationのテストクラス"""

    @pytest.fixture(autouse=True)
    def env(self):
        with patch.dict(os.environ, {'EMAIL': 'test@example.com', 'PASSWORD': 'password123'}):
            yield

    @pytest.fixture
    def automation(self, tmp_path) -> IPCLOrderAutomation:
        (tmp_path / 'csv').mkdir()
        with patch('service.automation_service.load_config', return_value=make_config(tmp_path)):
            return IPCLOrderAutomation()

    def test_init_initializes_services(self, automation):
        """初期化時にサービスが初期化されることを確認"""
        assert automation.csv_handler is not None
        assert automation.browser_manager is not None
        assert automation.workflow_executor is not None
        assert automation.save_service is not None
        assert automation.progress_window is not None

    def test_init_creates_pdf_directory_from_config(self, automation, tmp_path):
        """初期化時に設定の pdf_dir を作成して使うことを確認"""
        assert automation.pdf_dir == tmp_path / 'pdf'
        assert automation.pdf_dir.exists()

    @patch.dict(os.environ, {}, clear=True)
    def test_init_raises_when_credentials_missing(self, tmp_path):
        """ログイン情報が未設定の場合は日本語のメッセージで例外を送出することを確認"""
        with patch('service.automation_service.load_config', return_value=make_config(tmp_path)):
            with pytest.raises(ValueError, match="EMAIL と PASSWORD"):
                IPCLOrderAutomation()

    def test_create_progress_window_creates_widgets(self, automation):
        """進捗ウィンドウが作成されることを確認"""
        with patch('widgets.progress_window.tk.Tk') as mock_tk, \
                patch('widgets.progress_window.tk.Toplevel') as mock_toplevel, \
                patch('widgets.progress_window.tk.Label'):
            mock_window = mock_toplevel.return_value
            mock_window.winfo_screenwidth.return_value = 1920
            mock_window.winfo_screenheight.return_value = 1080
            mock_window.winfo_width.return_value = 500
            mock_window.winfo_height.return_value = 150

            automation.progress_window.create()

            mock_tk.return_value.withdraw.assert_called_once()
            assert automation.progress_window.root is not None
            assert automation.progress_window.window is not None

    def test_process_csv_file_moves_to_calculated_when_all_records_succeed(self, automation, tmp_path):
        """全レコードが成功した場合に計算済フォルダへ移動することを確認"""
        automation.csv_handler = Mock()
        automation.csv_handler.read_csv_file.return_value = [{'id': '1'}, {'id': '2'}]
        automation._process_single_record = Mock(return_value=True)
        automation.save_service = Mock()
        csv_path = tmp_path / "test.csv"

        automation.process_csv_file(csv_path)

        automation.csv_handler.read_csv_file.assert_called_once_with(csv_path)
        automation.save_service.move_csv_to_calculated.assert_called_once_with(csv_path)
        automation.save_service.move_csv_to_error.assert_not_called()

    def test_process_csv_file_moves_to_error_when_any_record_fails(self, automation, tmp_path):
        """1件でも失敗した場合にエラーフォルダへ移動することを確認"""
        automation.csv_handler = Mock()
        automation.csv_handler.read_csv_file.return_value = [{'id': '1'}, {'id': '2'}]
        automation._process_single_record = Mock(side_effect=[True, False])
        automation.save_service = Mock()
        csv_path = tmp_path / "test.csv"

        automation.process_csv_file(csv_path)

        automation.save_service.move_csv_to_error.assert_called_once_with(csv_path, automation.error_dir)
        automation.save_service.move_csv_to_calculated.assert_not_called()

    def test_process_csv_file_handles_read_exception(self, automation, tmp_path):
        """CSV読み込み時の例外でファイルをエラーフォルダに移動することを確認"""
        automation.csv_handler = Mock()
        automation.csv_handler.read_csv_file.side_effect = Exception("CSV read error")
        automation.save_service = Mock()
        csv_path = tmp_path / "test.csv"

        automation.process_csv_file(csv_path)

        automation.save_service.move_csv_to_error.assert_called_once_with(csv_path, tmp_path / 'error')

    def test_process_all_csv_files_processes_each_file(self, automation):
        """CSVファイルごとに処理し、最後に進捗ウィンドウを閉じることを確認"""
        (automation.csv_dir / "IPCLdata_001.csv").write_text("test")
        (automation.csv_dir / "IPCLdata_002.csv").write_text("test")
        automation.process_csv_file = Mock()
        automation.progress_window = Mock()

        automation.process_all_csv_files()

        assert automation.process_csv_file.call_count == 2
        automation.progress_window.close.assert_called_once()

    def test_process_all_csv_files_handles_no_files(self, automation, caplog):
        """CSVファイルが見つからない場合の処理を確認"""
        automation.process_all_csv_files()

        assert "処理するCSVファイルが見つかりませんでした" in caplog.text

    def test_init_with_frozen_sys(self, tmp_path):
        """PyInstallerでフリーズされた状態での初期化を確認"""
        (tmp_path / 'csv').mkdir()
        playwright_dir = tmp_path / 'playwright' / 'driver' / 'package' / '.local-browsers'
        playwright_dir.mkdir(parents=True)

        with patch('service.automation_service.load_config', return_value=make_config(tmp_path)), \
                patch('sys.frozen', True, create=True), \
                patch('sys._MEIPASS', str(tmp_path), create=True), \
                patch.dict(os.environ):
            os.environ.pop('PLAYWRIGHT_BROWSERS_PATH', None)

            IPCLOrderAutomation()

            assert os.environ['PLAYWRIGHT_BROWSERS_PATH'] == str(playwright_dir)
