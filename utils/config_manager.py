import configparser
import logging
import os
import sys
from functools import cache
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def get_config_path():
    if getattr(sys, 'frozen', False):
        # PyInstallerでビルドされた実行ファイルの場合
        base_path = getattr(sys, '_MEIPASS')
    else:
        # 通常のPythonスクリプトとして実行される場合
        base_path = os.path.dirname(__file__)

    return os.path.join(base_path, 'config.ini')


CONFIG_PATH = get_config_path()


def load_environment_variables():
    current_dir = Path(__file__).parent.parent
    env_path = current_dir / '.env'

    if env_path.exists():
        load_dotenv(env_path)
        return True
    return False


load_environment_variables()


@cache
def load_config() -> configparser.ConfigParser:
    config = configparser.ConfigParser()
    try:
        with open(CONFIG_PATH, encoding='utf-8') as f:
            config.read_file(f)
    except FileNotFoundError:
        logger.error(f"設定ファイルが見つかりません: {CONFIG_PATH}")
        raise
    except configparser.Error as e:
        logger.error(f"設定ファイルの解析中にエラーが発生しました: {e}")
        raise
    return config


def get_credentials() -> tuple[str, str]:
    email = os.getenv('EMAIL')
    password = os.getenv('PASSWORD')
    if not email or not password:
        raise ValueError("ログイン情報 EMAIL と PASSWORD が .env に設定されていません")
    return email, password


def get_log_level() -> str:
    config = load_config()
    return config.get('LOGGING', 'log_level', fallback='INFO').upper()
