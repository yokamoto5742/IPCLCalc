from playwright.sync_api import Browser, Playwright


class BrowserManager:
    def __init__(self, headless: bool = True):
        self.headless = headless

    def create_browser(self, playwright: Playwright) -> Browser:
        return playwright.chromium.launch(channel='msedge', headless=self.headless)
