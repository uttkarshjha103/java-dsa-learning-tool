"""Screenshot capture service using Selenium."""

import asyncio
import logging
from datetime import datetime
from typing import Optional

from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
    NoSuchElementException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from app.services.selenium_manager import WebDriverManager, BrowserType

logger = logging.getLogger(__name__)


class ScreenshotMetadata:
    """Metadata for captured screenshots."""

    def __init__(
        self,
        url: str,
        width: int,
        height: int,
        timestamp: datetime,
        browser_type: str,
        page_title: Optional[str] = None,
        page_url: Optional[str] = None,
    ):
        """
        Initialize screenshot metadata.

        Args:
            url: Original URL requested
            width: Screenshot width in pixels
            height: Screenshot height in pixels
            timestamp: Capture timestamp
            browser_type: Browser used for capture
            page_title: Captured page title
            page_url: Final page URL (after redirects)
        """
        self.url = url
        self.width = width
        self.height = height
        self.timestamp = timestamp
        self.browser_type = browser_type
        self.page_title = page_title
        self.page_url = page_url

    def to_dict(self) -> dict:
        """Convert metadata to dictionary."""
        return {
            "url": self.url,
            "width": self.width,
            "height": self.height,
            "timestamp": self.timestamp.isoformat(),
            "browser_type": self.browser_type,
            "page_title": self.page_title,
            "page_url": self.page_url,
        }


class ScreenshotCaptureResult:
    """Result of screenshot capture operation."""

    def __init__(
        self,
        success: bool,
        screenshot_data: Optional[bytes] = None,
        metadata: Optional[ScreenshotMetadata] = None,
        error: Optional[str] = None,
        error_type: Optional[str] = None,
    ):
        """
        Initialize capture result.

        Args:
            success: Whether capture was successful
            screenshot_data: Raw screenshot bytes
            metadata: Screenshot metadata
            error: Error message if failed
            error_type: Type of error
        """
        self.success = success
        self.screenshot_data = screenshot_data
        self.metadata = metadata
        self.error = error
        self.error_type = error_type

    def to_dict(self) -> dict:
        """Convert result to dictionary (excluding binary data)."""
        return {
            "success": self.success,
            "metadata": self.metadata.to_dict() if self.metadata else None,
            "error": self.error,
            "error_type": self.error_type,
            "screenshot_size_bytes": len(self.screenshot_data) if self.screenshot_data else 0,
        }


class ScreenshotCaptureService:
    """Service for capturing webpage screenshots."""

    # Error types
    ERROR_INVALID_URL = "invalid_url"
    ERROR_TIMEOUT = "timeout"
    ERROR_SSL_ERROR = "ssl_error"
    ERROR_CONNECTION_ERROR = "connection_error"
    ERROR_BLOCKED_SITE = "blocked_site"
    ERROR_DRIVER_ERROR = "driver_error"
    ERROR_UNKNOWN = "unknown"

    # Blocked patterns
    BLOCKED_DOMAINS = [
        "localhost",
        "127.0.0.1",
        "192.168.",
        "10.0.",
        "172.16.",
        "internal",
        ".local",
    ]

    def __init__(
        self,
        browser_type: str = BrowserType.CHROME,
        headless: bool = True,
        window_width: int = 1920,
        window_height: int = 1080,
        page_load_timeout: int = 30,
        screenshot_timeout: int = 30,
    ):
        """
        Initialize screenshot service.

        Args:
            browser_type: Type of browser to use
            headless: Run browser in headless mode
            window_width: Browser window width
            window_height: Browser window height
            page_load_timeout: Page load timeout in seconds
            screenshot_timeout: Screenshot capture timeout in seconds
        """
        self.browser_type = browser_type
        self.headless = headless
        self.window_width = window_width
        self.window_height = window_height
        self.page_load_timeout = page_load_timeout
        self.screenshot_timeout = screenshot_timeout
        self.manager: Optional[WebDriverManager] = None

    def _validate_url(self, url: str) -> tuple[bool, Optional[str]]:
        """
        Validate URL for security and format.

        Args:
            url: URL to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        if not url:
            return False, "URL is empty"

        if not url.startswith(("http://", "https://")):
            return False, "URL must start with http:// or https://"

        # Check for blocked domains
        url_lower = url.lower()
        for blocked in self.BLOCKED_DOMAINS:
            if blocked in url_lower:
                return False, f"Blocked domain pattern: {blocked}"

        return True, None

    def _is_ssl_error(self, error_message: str) -> bool:
        """Check if error is SSL-related."""
        ssl_keywords = [
            "ssl",
            "certificate",
            "tls",
            "untrusted",
            "self-signed",
            "expired",
        ]
        error_lower = error_message.lower()
        return any(keyword in error_lower for keyword in ssl_keywords)

    def _is_connection_error(self, error_message: str) -> bool:
        """Check if error is connection-related."""
        connection_keywords = [
            "connection",
            "refused",
            "timeout",
            "unreachable",
            "dns",
            "network",
        ]
        error_lower = error_message.lower()
        return any(keyword in error_lower for keyword in connection_keywords)

    def _categorize_error(self, error: Exception) -> str:
        """Categorize error type."""
        error_str = str(error).lower()

        if isinstance(error, TimeoutException):
            return self.ERROR_TIMEOUT
        elif self._is_ssl_error(error_str):
            return self.ERROR_SSL_ERROR
        elif self._is_connection_error(error_str):
            return self.ERROR_CONNECTION_ERROR
        elif isinstance(error, WebDriverException):
            return self.ERROR_DRIVER_ERROR
        else:
            return self.ERROR_UNKNOWN

    async def capture_screenshot(self, url: str) -> ScreenshotCaptureResult:
        """
        Capture screenshot of webpage.

        Args:
            url: URL to capture

        Returns:
            ScreenshotCaptureResult with screenshot data or error
        """
        # Validate URL
        is_valid, error_msg = self._validate_url(url)
        if not is_valid:
            logger.warning(f"Invalid URL: {url} - {error_msg}")
            return ScreenshotCaptureResult(
                success=False,
                error=error_msg,
                error_type=self.ERROR_INVALID_URL,
            )

        # Create manager if needed
        if self.manager is None:
            self.manager = WebDriverManager(
                browser_type=self.browser_type,
                headless=self.headless,
                window_width=self.window_width,
                window_height=self.window_height,
                page_load_timeout=self.page_load_timeout,
            )

        driver = None
        try:
            driver = self.manager.get_driver()
            start_time = datetime.now()

            # Navigate to URL with timeout
            try:
                await asyncio.wait_for(
                    asyncio.to_thread(driver.get, url),
                    timeout=self.screenshot_timeout,
                )
            except asyncio.TimeoutError:
                logger.error(f"Screenshot capture timeout for {url}")
                return ScreenshotCaptureResult(
                    success=False,
                    error="Screenshot capture timeout",
                    error_type=self.ERROR_TIMEOUT,
                )

            # Wait for page to be ready
            try:
                WebDriverWait(driver, 5).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
            except TimeoutException:
                logger.warning(f"Page load timeout for {url}, proceeding with screenshot")

            # Get page information
            page_title = driver.title
            final_url = driver.current_url

            # Capture screenshot
            screenshot_data = driver.get_screenshot_as_png()

            # Create metadata
            metadata = ScreenshotMetadata(
                url=url,
                width=self.window_width,
                height=self.window_height,
                timestamp=start_time,
                browser_type=self.browser_type,
                page_title=page_title,
                page_url=final_url,
            )

            logger.info(
                f"Screenshot captured successfully for {url} "
                f"({len(screenshot_data)} bytes)"
            )

            return ScreenshotCaptureResult(
                success=True,
                screenshot_data=screenshot_data,
                metadata=metadata,
            )

        except Exception as e:
            error_type = self._categorize_error(e)
            error_msg = str(e)
            logger.error(f"Error capturing screenshot for {url}: {error_msg}")

            return ScreenshotCaptureResult(
                success=False,
                error=error_msg,
                error_type=error_type,
            )

    def cleanup(self) -> None:
        """Cleanup resources."""
        if self.manager is not None:
            self.manager.quit()
            self.manager = None
            logger.info("Screenshot service cleaned up")

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        self.cleanup()
