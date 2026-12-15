import os
import time

from utils.file_cleanup import cleanup_old_files


def _set_age_days(path, days: int) -> None:
    old_time = time.time() - days * 24 * 60 * 60
    os.utime(path, (old_time, old_time))


def test_cleanup_old_files_deletes_only_files_older_than_retention(tmp_path):
    old_file = tmp_path / "old.csv"
    new_file = tmp_path / "new.csv"
    old_file.write_text("old")
    new_file.write_text("new")
    _set_age_days(old_file, 8)

    cleanup_old_files([tmp_path], retention_days=7)

    assert not old_file.exists()
    assert new_file.exists()


def test_cleanup_old_files_keeps_subdirectories(tmp_path):
    sub_dir = tmp_path / "sub"
    sub_dir.mkdir()
    _set_age_days(sub_dir, 30)

    cleanup_old_files([tmp_path], retention_days=7)

    assert sub_dir.exists()


def test_cleanup_old_files_skips_missing_directory(tmp_path):
    cleanup_old_files([tmp_path / "missing"], retention_days=7)
