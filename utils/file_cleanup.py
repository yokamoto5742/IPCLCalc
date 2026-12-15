import logging
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


def cleanup_old_files(directories: list[Path], retention_days: int) -> None:
    threshold = datetime.now() - timedelta(days=retention_days)

    for directory in directories:
        if not directory.exists():
            continue

        for file_path in directory.glob('*'):
            if file_path.is_file() and datetime.fromtimestamp(file_path.stat().st_mtime) < threshold:
                try:
                    file_path.unlink()
                    logger.info(f"古いファイルを削除しました: {file_path}")
                except OSError as e:
                    logger.error(f"ファイルの削除中にエラーが発生しました {file_path}: {e}")
