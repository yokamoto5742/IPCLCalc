from unittest.mock import Mock, patch

import pytest

from service.draft_launch import launch_draft_page


@pytest.fixture
def mock_popen():
    with patch('service.draft_launch.subprocess.Popen') as popen:
        yield popen


def set_draft_url(draft_url: str):
    """load_config が draft_url を返すようにパッチする"""
    config = Mock()
    config.get.return_value = draft_url
    return patch('service.draft_launch.load_config', return_value=config)


def test_launch_draft_page_opens_draft_url_in_edge(mock_popen) -> None:
    """下書き一覧の URL を Edge で開くことを確認"""
    with set_draft_url('https://example.com/drafts'):
        launch_draft_page()

    mock_popen.assert_called_once_with(
        ['cmd', '/c', 'start', '', 'msedge', 'https://example.com/drafts']
    )


def test_launch_draft_page_reads_draft_url_from_config(mock_popen) -> None:
    """設定の URL.draft_url を読むことを確認"""
    with set_draft_url('https://example.com/drafts') as mock_load_config:
        launch_draft_page()

    mock_load_config.return_value.get.assert_called_once_with('URL', 'draft_url')


def test_launch_draft_page_strips_quotes_from_url(mock_popen) -> None:
    """URL を囲む二重引用符を取り除くことを確認"""
    with set_draft_url('"https://example.com/drafts?page=1"'):
        launch_draft_page()

    assert mock_popen.call_args.args[0][-1] == 'https://example.com/drafts?page=1'


def test_launch_draft_page_propagates_popen_error(mock_popen) -> None:
    """起動に失敗したら例外をそのまま送出することを確認"""
    mock_popen.side_effect = FileNotFoundError('cmd not found')

    with set_draft_url('https://example.com/drafts'):
        with pytest.raises(FileNotFoundError):
            launch_draft_page()
