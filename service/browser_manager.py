from playwright.sync_api import Browser, Playwright


class BrowserManager:
    def __init__(self, headless: bool = True, channel: str = 'msedge'):
        self.headless = headless
        self.channel = channel

    def create_browser(self, playwright: Playwright) -> Browser:
        return playwright.chromium.launch(channel=self.channel, headless=self.headless)
