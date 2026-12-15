import os
from unittest.mock import patch

import pytest

from utils.config_manager import get_credentials, load_config


@patch.dict(os.environ, {'EMAIL': 'user@example.com', 'PASSWORD': 'secret'})
def test_get_credentials_returns_email_and_password():
    assert get_credentials() == ('user@example.com', 'secret')


@pytest.mark.parametrize("env", [
    {},
    {'EMAIL': 'user@example.com'},
    {'PASSWORD': 'secret'},
    {'EMAIL': '', 'PASSWORD': 'secret'},
])
def test_get_credentials_raises_when_missing(env):
    with patch.dict(os.environ, env, clear=True):
        with pytest.raises(ValueError, match="EMAIL と PASSWORD"):
            get_credentials()


def test_load_config_reads_file_only_once():
    load_config.cache_clear()
    with patch('utils.config_manager.open', wraps=open) as mock_open:
        first = load_config()
        second = load_config()

    assert first is second
    mock_open.assert_called_once()
