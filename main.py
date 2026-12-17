import logging
import subprocess
from pathlib import Path

from service.automation_service import IPCLOrderAutomation
from service.draft_launch import launch_draft_page
from utils.config_manager import load_config
from utils.file_cleanup import cleanup_old_files
from utils.log_rotation import setup_logging


def main() -> None:
    config = load_config()

    log_dir = Path(config.get('Paths', 'log_dir'))
    log_retention_days = config.getint('LOGGING', 'log_retention_days', fallback=7)
    setup_logging(log_dir=log_dir, log_retention_days=log_retention_days)

    cleanup_old_files(
        [Path(config.get('Paths', key)) for key in ('calculated_dir', 'error_dir', 'pdf_dir')],
        config.getint('Settings', 'file_retention_days', fallback=7),
    )

    logger = logging.getLogger(__name__)

    try:
        automation = IPCLOrderAutomation()
        if not automation.process_all_csv_files():
            return
        launch_draft_page()
        subprocess.Popen(['explorer', str(automation.pdf_dir)])
    except Exception as e:
        logger.exception(f"アプリケーション実行中にエラーが発生しました: {e}")
        raise


if __name__ == "__main__":
    main()
