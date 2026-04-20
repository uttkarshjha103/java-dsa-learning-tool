"""Selenium WebDriver management for browser automation."""

import asyncio
import logging
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager

logger = logging.getLogger(__name__)


class BrowserType:
    """Supported browser types."""

    CHROME = "chrome"
    FIREFOX = "firefox"


class WebDriverManager:
    """Manages Selenium WebDriver instances with pooling support."""

    def __init__(
        self,
        browser_type: str = BrowserType.CHROME,
        headless: bool = True,
        window_width: int = 1920,
        window_height: int = 1080,
        page_load_timeout: int = 30,
        implicit_wait: int = 10,
    ):
        """
        Initialize WebDriver manager.

        Args:
            browser_type: Type of browser (chrome or firefox)
            headless: Run browser in headless mode
            window_width: Browser window width in pixels
            window_height: Browser window height in pixels
            page_load_timeout: Page load timeout in seconds
            implicit_wait: Implicit wait timeout in seconds
        """
        self.browser_type = browser_type.lower()
        self.headless = headless
        self.window_width = window_width
        self.window_height = window_height
        self.page_load_timeout = page_load_timeout
        self.implicit_wait = implicit_wait
        self.driver: Optional[webdriver.Chrome | webdriver.Firefox] = None

        if self.browser_type not in [BrowserType.CHROME, BrowserType.FIREFOX]:
            raise ValueError(
                f"Unsupported browser type: {browser_type}. "
                f"Supported: {BrowserType.CHROME}, {BrowserType.FIREFOX}"
            )

    def _create_chrome_driver(self) -> webdriver.Chrome:
        """Create and configure Chrome WebDriver."""
        options = ChromeOptions()

        if self.headless:
            options.add_argument("--headless=new")

        options.add_argument(f"--window-size={self.window_width},{self.window_height}")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-web-resources")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-images")
        options.add_argument("--disable-javascript")
        options.add_argument("--disable-sync")
        options.add_argument("--disable-default-apps")
        options.add_argument("--disable-preconnect")
        options.add_argument("--disable-background-networking")
        options.add_argument("--disable-breakpad")
        options.add_argument("--disable-client-side-phishing-detection")
        options.add_argument("--disable-component-extensions-with-background-pages")
        options.add_argument("--disable-default-apps")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--disable-sync")
        options.add_argument("--metrics-recording-only")
        options.add_argument("--mute-audio")
        options.add_argument("--no-first-run")
        options.add_argument("--safebrowsing-disable-auto-update")
        options.add_argument("--enable-automation")
        options.add_argument("--disable-blink-features=AutomationControlled")

        # Disable SSL warnings
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--ignore-ssl-errors")

        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)

        driver.set_page_load_timeout(self.page_load_timeout)
        driver.implicitly_wait(self.implicit_wait)

        logger.info(f"Chrome WebDriver created (headless={self.headless})")
        return driver

    def _create_firefox_driver(self) -> webdriver.Firefox:
        """Create and configure Firefox WebDriver."""
        options = FirefoxOptions()

        if self.headless:
            options.add_argument("--headless")

        options.add_argument(f"--width={self.window_width}")
        options.add_argument(f"--height={self.window_height}")

        # Firefox preferences
        options.set_preference("dom.disable_beforeunload", True)
        options.set_preference("browser.sessionstore.max_tabs_undo", 0)
        options.set_preference("browser.startup.homepage_override.mstone", "ignore")
        options.set_preference("startup.homepage_welcome_url", "")
        options.set_preference("startup.homepage_welcome_url.additional", "")
        options.set_preference("browser.rights.3.shown", True)

        service = FirefoxService(GeckoDriverManager().install())
        driver = webdriver.Firefox(service=service, options=options)

        driver.set_page_load_timeout(self.page_load_timeout)
        driver.implicitly_wait(self.implicit_wait)

        logger.info(f"Firefox WebDriver created (headless={self.headless})")
        return driver

    def get_driver(self) -> webdriver.Chrome | webdriver.Firefox:
        """
        Get or create WebDriver instance.

        Returns:
            WebDriver instance

        Raises:
            RuntimeError: If driver creation fails
        """
        if self.driver is None:
            try:
                if self.browser_type == BrowserType.CHROME:
                    self.driver = self._create_chrome_driver()
                else:
                    self.driver = self._create_firefox_driver()
            except Exception as e:
                logger.error(f"Failed to create WebDriver: {e}")
                raise RuntimeError(f"Failed to create WebDriver: {e}") from e

        return self.driver

    def quit(self) -> None:
        """Close and cleanup WebDriver."""
        if self.driver is not None:
            try:
                self.driver.quit()
                logger.info("WebDriver closed successfully")
            except Exception as e:
                logger.error(f"Error closing WebDriver: {e}")
            finally:
                self.driver = None

    def __enter__(self):
        """Context manager entry."""
        return self.get_driver()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.quit()

    async def __aenter__(self):
        """Async context manager entry."""
        return self.get_driver()

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        self.quit()


class WebDriverPool:
    """Connection pool for WebDriver instances."""

    def __init__(
        self,
        pool_size: int = 3,
        browser_type: str = BrowserType.CHROME,
        headless: bool = True,
        window_width: int = 1920,
        window_height: int = 1080,
    ):
        """
        Initialize WebDriver pool.

        Args:
            pool_size: Number of WebDriver instances to maintain
            browser_type: Type of browser
            headless: Run browsers in headless mode
            window_width: Browser window width
            window_height: Browser window height
        """
        self.pool_size = pool_size
        self.browser_type = browser_type
        self.headless = headless
        self.window_width = window_width
        self.window_height = window_height
        self.available_drivers = asyncio.Queue(maxsize=pool_size)
        self.all_drivers = []
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the driver pool."""
        if self._initialized:
            return

        try:
            for _ in range(self.pool_size):
                manager = WebDriverManager(
                    browser_type=self.browser_type,
                    headless=self.headless,
                    window_width=self.window_width,
                    window_height=self.window_height,
                )
                driver = manager.get_driver()
                self.all_drivers.append((manager, driver))
                await self.available_drivers.put(driver)

            self._initialized = True
            logger.info(f"WebDriver pool initialized with {self.pool_size} drivers")
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver pool: {e}")
            await self.cleanup()
            raise

    async def acquire(self, timeout: int = 30) -> webdriver.Chrome | webdriver.Firefox:
        """
        Acquire a WebDriver from the pool.

        Args:
            timeout: Timeout in seconds

        Returns:
            WebDriver instance

        Raises:
            asyncio.TimeoutError: If no driver available within timeout
        """
        if not self._initialized:
            await self.initialize()

        try:
            driver = await asyncio.wait_for(
                self.available_drivers.get(), timeout=timeout
            )
            return driver
        except asyncio.TimeoutError:
            logger.error("Timeout acquiring WebDriver from pool")
            raise

    async def release(self, driver: webdriver.Chrome | webdriver.Firefox) -> None:
        """
        Release a WebDriver back to the pool.

        Args:
            driver: WebDriver instance to release
        """
        try:
            await self.available_drivers.put(driver)
        except Exception as e:
            logger.error(f"Error releasing WebDriver: {e}")

    async def cleanup(self) -> None:
        """Close all drivers and cleanup pool."""
        for manager, driver in self.all_drivers:
            try:
                driver.quit()
            except Exception as e:
                logger.error(f"Error closing driver: {e}")

        self.all_drivers.clear()
        self._initialized = False
        logger.info("WebDriver pool cleaned up")

    async def __aenter__(self):
        """Async context manager entry."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.cleanup()
