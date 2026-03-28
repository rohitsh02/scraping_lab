"""
Selenium Driver Factory — reusable Chrome/Firefox setup with stealth options.
Library : selenium, webdriver-manager

Run: uv run python 03_selenium/driver_setup.py
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from rich import print


class DriverFactory:
    """Creates configured WebDriver instances."""

    @staticmethod
    def get_chrome(headless: bool = True, stealth: bool = True) -> webdriver.Chrome:
        """
        Return a Chrome WebDriver.
        stealth=True disables the most obvious bot-detection tells.
        """
        opts = ChromeOptions()

        if headless:
            opts.add_argument("--headless=new")   # 'new' headless is less detectable

        opts.add_argument("--window-size=1366,768")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-gpu")
        opts.add_argument("--lang=en-US")

        if stealth:
            # Remove "Chrome is being controlled by automated software" banner
            opts.add_experimental_option("excludeSwitches", ["enable-automation"])
            opts.add_experimental_option("useAutomationExtension", False)
            opts.add_argument("--disable-blink-features=AutomationControlled")

        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=opts)

        if stealth:
            # Patch navigator.webdriver to undefined via CDP
            driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
            )

        return driver

    @staticmethod
    def get_firefox(headless: bool = True) -> webdriver.Firefox:
        """Return a Firefox WebDriver using GeckoDriver."""
        opts = FirefoxOptions()
        if headless:
            opts.add_argument("--headless")
        opts.set_preference("general.useragent.override",
                            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:124.0) Gecko/20100101 Firefox/124.0")

        service = FirefoxService(GeckoDriverManager().install())
        return webdriver.Firefox(service=service, options=opts)


class ManagedDriver:
    """Context manager that auto-quits the driver on exit."""

    def __init__(self, browser: str = "chrome", headless: bool = True, stealth: bool = True):
        self.browser = browser
        self.headless = headless
        self.stealth = stealth
        self.driver = None

    def __enter__(self) -> webdriver.Chrome | webdriver.Firefox:
        if self.browser == "chrome":
            self.driver = DriverFactory.get_chrome(self.headless, self.stealth)
        else:
            self.driver = DriverFactory.get_firefox(self.headless)
        return self.driver

    def __exit__(self, *_):
        if self.driver:
            self.driver.quit()


if __name__ == "__main__":
    print("[cyan]Testing Chrome driver setup...[/cyan]")
    with ManagedDriver(headless=True) as driver:
        driver.get("https://httpbin.org/headers")
        print(f"Title: {driver.title}")
        print(f"UA   : {driver.execute_script('return navigator.userAgent')}")
        print(f"webdriver flag: {driver.execute_script('return navigator.webdriver')}")
    print("[green]Driver test passed — auto-quit successful.[/green]")
