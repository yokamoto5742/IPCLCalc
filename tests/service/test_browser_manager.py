from unittest.mock import Mock

from service.browser_manager import BrowserManager


def test_create_browser_launches_with_channel_and_headless() -> None:
    """指定したチャンネルと headless でブラウザを起動することを確認"""
    playwright = Mock()

    browser = BrowserManager(headless=False, channel='chrome').create_browser(playwright)

    playwright.chromium.launch.assert_called_once_with(channel='chrome', headless=False)
    assert browser is playwright.chromium.launch.return_value


def test_default_channel_is_msedge() -> None:
    """既定のチャンネルが Edge であることを確認"""
    assert BrowserManager().channel == 'msedge'
