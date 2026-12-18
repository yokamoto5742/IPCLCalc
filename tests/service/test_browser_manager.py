from unittest.mock import Mock

from service.browser_manager import BrowserManager


def test_create_browser_launches_edge_with_headless() -> None:
    """Edge を指定した headless で起動することを確認"""
    playwright = Mock()

    browser = BrowserManager(headless=False).create_browser(playwright)

    playwright.chromium.launch.assert_called_once_with(channel='msedge', headless=False)
    assert browser is playwright.chromium.launch.return_value
