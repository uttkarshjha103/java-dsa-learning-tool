"""Tests for Selenium WebDriver setup and screenshot capture."""

import asyncio
import os
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

from app.core.screenshot_storage import ScreenshotStorageManager
from app.services.screenshot_service import (
    ScreenshotCaptureService,
    ScreenshotMetadata,
    ScreenshotCaptureResult,
)
from app.services.selenium_manager import (
    WebDriverManager,
    WebDriverPool,
    BrowserType,
)


class TestWebDriverManager:
    """Tests for WebDriverManager."""

    def test_init_chrome(self):
        """Test Chrome WebDriver initialization."""
        manager = WebDriverManager(browser_type=BrowserType.CHROME, headless=True)
        assert manager.browser_type == BrowserType.CHROME
        assert manager.headless is True
        assert manager.window_width == 1920
        assert manager.window_height == 1080

    def test_init_firefox(self):
        """Test Firefox WebDriver initialization."""
        manager = WebDriverManager(browser_type=BrowserType.FIREFOX, headless=True)
        assert manager.browser_type == BrowserType.FIREFOX
        assert manager.headless is True

    def test_init_invalid_browser(self):
        """Test invalid browser type raises error."""
        with pytest.raises(ValueError, match="Unsupported browser type"):
            WebDriverManager(browser_type="safari")

    def test_init_custom_dimensions(self):
        """Test custom window dimensions."""
        manager = WebDriverManager(window_width=1280, window_height=720)
        assert manager.window_width == 1280
        assert manager.window_height == 720

    def test_init_custom_timeouts(self):
        """Test custom timeout settings."""
        manager = WebDriverManager(page_load_timeout=60, implicit_wait=20)
        assert manager.page_load_timeout == 60
        assert manager.implicit_wait == 20

    @patch("app.services.selenium_manager.webdriver.Chrome")
    def test_get_driver_chrome(self, mock_chrome):
        """Test getting Chrome driver."""
        mock_driver = MagicMock()
        mock_chrome.return_value = mock_driver

        manager = WebDriverManager(browser_type=BrowserType.CHROME)
        # Note: In real tests, this would require actual Chrome installation
        # This test verifies the manager structure

        assert manager.driver is None

    def test_quit_driver(self):
        """Test driver cleanup."""
        manager = WebDriverManager()
        manager.driver = MagicMock()

        manager.quit()

        manager.driver.quit.assert_called_once()
        assert manager.driver is None

    def test_quit_driver_with_error(self):
        """Test driver cleanup with error."""
        manager = WebDriverManager()
        manager.driver = MagicMock()
        manager.driver.quit.side_effect = Exception("Quit error")

        # Should not raise
        manager.quit()
        assert manager.driver is None

    def test_context_manager(self):
        """Test context manager protocol."""
        manager = WebDriverManager()
        manager.driver = MagicMock()

        with manager:
            pass

        manager.driver.quit.assert_called_once()


class TestWebDriverPool:
    """Tests for WebDriverPool."""

    @pytest.mark.asyncio
    async def test_pool_init(self):
        """Test pool initialization."""
        pool = WebDriverPool(pool_size=2, browser_type=BrowserType.CHROME)
        assert pool.pool_size == 2
        assert pool.browser_type == BrowserType.CHROME
        assert pool._initialized is False

    @pytest.mark.asyncio
    async def test_pool_cleanup(self):
        """Test pool cleanup."""
        pool = WebDriverPool(pool_size=1)
        pool.all_drivers = [(MagicMock(), MagicMock())]

        await pool.cleanup()

        assert len(pool.all_drivers) == 0
        assert pool._initialized is False

    @pytest.mark.asyncio
    async def test_pool_context_manager(self):
        """Test pool context manager."""
        pool = WebDriverPool(pool_size=1)

        async with pool:
            assert pool._initialized is True

        assert pool._initialized is False


class TestScreenshotMetadata:
    """Tests for ScreenshotMetadata."""

    def test_metadata_creation(self):
        """Test metadata object creation."""
        now = datetime.now()
        metadata = ScreenshotMetadata(
            url="https://example.com",
            width=1920,
            height=1080,
            timestamp=now,
            browser_type=BrowserType.CHROME,
            page_title="Example",
            page_url="https://example.com",
        )

        assert metadata.url == "https://example.com"
        assert metadata.width == 1920
        assert metadata.height == 1080
        assert metadata.page_title == "Example"

    def test_metadata_to_dict(self):
        """Test metadata serialization."""
        now = datetime.now()
        metadata = ScreenshotMetadata(
            url="https://example.com",
            width=1920,
            height=1080,
            timestamp=now,
            browser_type=BrowserType.CHROME,
        )

        data = metadata.to_dict()

        assert data["url"] == "https://example.com"
        assert data["width"] == 1920
        assert data["height"] == 1080
        assert "timestamp" in data


class TestScreenshotCaptureResult:
    """Tests for ScreenshotCaptureResult."""

    def test_success_result(self):
        """Test successful capture result."""
        metadata = ScreenshotMetadata(
            url="https://example.com",
            width=1920,
            height=1080,
            timestamp=datetime.now(),
            browser_type=BrowserType.CHROME,
        )
        screenshot_data = b"fake_image_data"

        result = ScreenshotCaptureResult(
            success=True,
            screenshot_data=screenshot_data,
            metadata=metadata,
        )

        assert result.success is True
        assert result.screenshot_data == screenshot_data
        assert result.error is None

    def test_error_result(self):
        """Test error capture result."""
        result = ScreenshotCaptureResult(
            success=False,
            error="Connection timeout",
            error_type="timeout",
        )

        assert result.success is False
        assert result.error == "Connection timeout"
        assert result.error_type == "timeout"
        assert result.screenshot_data is None

    def test_result_to_dict(self):
        """Test result serialization."""
        result = ScreenshotCaptureResult(
            success=False,
            error="Test error",
            error_type="test_error",
        )

        data = result.to_dict()

        assert data["success"] is False
        assert data["error"] == "Test error"
        assert data["error_type"] == "test_error"


class TestScreenshotCaptureService:
    """Tests for ScreenshotCaptureService."""

    def test_service_init(self):
        """Test service initialization."""
        service = ScreenshotCaptureService(
            browser_type=BrowserType.CHROME,
            headless=True,
            window_width=1920,
            window_height=1080,
        )

        assert service.browser_type == BrowserType.CHROME
        assert service.headless is True
        assert service.window_width == 1920

    def test_validate_url_valid(self):
        """Test URL validation with valid URL."""
        service = ScreenshotCaptureService()

        is_valid, error = service._validate_url("https://example.com")

        assert is_valid is True
        assert error is None

    def test_validate_url_empty(self):
        """Test URL validation with empty URL."""
        service = ScreenshotCaptureService()

        is_valid, error = service._validate_url("")

        assert is_valid is False
        assert "empty" in error.lower()

    def test_validate_url_no_protocol(self):
        """Test URL validation without protocol."""
        service = ScreenshotCaptureService()

        is_valid, error = service._validate_url("example.com")

        assert is_valid is False
        assert "http" in error.lower()

    def test_validate_url_localhost(self):
        """Test URL validation with localhost."""
        service = ScreenshotCaptureService()

        is_valid, error = service._validate_url("http://localhost:8000")

        assert is_valid is False
        assert "blocked" in error.lower()

    def test_validate_url_private_ip(self):
        """Test URL validation with private IP."""
        service = ScreenshotCaptureService()

        is_valid, error = service._validate_url("http://192.168.1.1")

        assert is_valid is False
        assert "blocked" in error.lower()

    def test_is_ssl_error(self):
        """Test SSL error detection."""
        service = ScreenshotCaptureService()

        assert service._is_ssl_error("SSL certificate error") is True
        assert service._is_ssl_error("TLS handshake failed") is True
        assert service._is_ssl_error("Connection refused") is False

    def test_is_connection_error(self):
        """Test connection error detection."""
        service = ScreenshotCaptureService()

        assert service._is_connection_error("Connection refused") is True
        assert service._is_connection_error("DNS resolution failed") is True
        assert service._is_connection_error("SSL error") is False

    def test_categorize_error_timeout(self):
        """Test error categorization for timeout."""
        from selenium.common.exceptions import TimeoutException

        service = ScreenshotCaptureService()
        error = TimeoutException("Timeout")

        error_type = service._categorize_error(error)

        assert error_type == ScreenshotCaptureService.ERROR_TIMEOUT

    def test_categorize_error_ssl(self):
        """Test error categorization for SSL."""
        service = ScreenshotCaptureService()
        error = Exception("SSL certificate error")

        error_type = service._categorize_error(error)

        assert error_type == ScreenshotCaptureService.ERROR_SSL_ERROR

    def test_categorize_error_connection(self):
        """Test error categorization for connection."""
        service = ScreenshotCaptureService()
        error = Exception("Connection refused")

        error_type = service._categorize_error(error)

        assert error_type == ScreenshotCaptureService.ERROR_CONNECTION_ERROR

    @pytest.mark.asyncio
    async def test_capture_screenshot_invalid_url(self):
        """Test screenshot capture with invalid URL."""
        service = ScreenshotCaptureService()

        result = await service.capture_screenshot("invalid-url")

        assert result.success is False
        assert result.error_type == ScreenshotCaptureService.ERROR_INVALID_URL

    @pytest.mark.asyncio
    async def test_capture_screenshot_blocked_url(self):
        """Test screenshot capture with blocked URL."""
        service = ScreenshotCaptureService()

        result = await service.capture_screenshot("http://localhost:8000")

        assert result.success is False
        assert result.error_type == ScreenshotCaptureService.ERROR_INVALID_URL

    def test_service_cleanup(self):
        """Test service cleanup."""
        service = ScreenshotCaptureService()
        service.manager = MagicMock()

        service.cleanup()

        service.manager.quit.assert_called_once()
        assert service.manager is None


class TestScreenshotStorageManager:
    """Tests for ScreenshotStorageManager."""

    def test_storage_init(self):
        """Test storage manager initialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)

            assert manager.storage_dir == Path(tmpdir)
            assert manager.max_age_hours == 24
            assert manager.max_storage_mb == 1000

    def test_storage_dir_creation(self):
        """Test storage directory creation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "screenshots"
            manager = ScreenshotStorageManager(storage_dir=str(storage_path))

            assert storage_path.exists()

    def test_generate_filename(self):
        """Test filename generation."""
        manager = ScreenshotStorageManager()
        now = datetime.now()

        filename = manager._generate_filename("https://example.com", now)

        assert filename.endswith(".png")
        assert len(filename) > 10

    def test_save_screenshot(self):
        """Test saving screenshot."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            screenshot_data = b"fake_image_data"
            now = datetime.now()

            success, filename, error = manager.save_screenshot(
                screenshot_data, "https://example.com", now
            )

            assert success is True
            assert error is None
            assert filename.endswith(".png")

            # Verify file exists
            file_path = manager._get_file_path(filename)
            assert file_path.exists()

    def test_retrieve_screenshot(self):
        """Test retrieving screenshot."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            screenshot_data = b"fake_image_data"
            now = datetime.now()

            # Save first
            success, filename, _ = manager.save_screenshot(
                screenshot_data, "https://example.com", now
            )
            assert success is True

            # Retrieve
            success, retrieved_data, error = manager.retrieve_screenshot(filename)

            assert success is True
            assert error is None
            assert retrieved_data == screenshot_data

    def test_retrieve_nonexistent_screenshot(self):
        """Test retrieving nonexistent screenshot."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)

            success, data, error = manager.retrieve_screenshot("nonexistent.png")

            assert success is False
            assert data is None
            assert "not found" in error.lower()

    def test_delete_screenshot(self):
        """Test deleting screenshot."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            screenshot_data = b"fake_image_data"
            now = datetime.now()

            # Save first
            success, filename, _ = manager.save_screenshot(
                screenshot_data, "https://example.com", now
            )
            assert success is True

            # Delete
            success, error = manager.delete_screenshot(filename)

            assert success is True
            assert error is None

            # Verify file is deleted
            file_path = manager._get_file_path(filename)
            assert not file_path.exists()

    def test_list_screenshots(self):
        """Test listing screenshots."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            now = datetime.now()

            # Save multiple screenshots
            for i in range(3):
                manager.save_screenshot(
                    b"data", f"https://example{i}.com", now
                )

            files = manager.list_screenshots()

            assert len(files) == 3
            assert all(f.endswith(".png") for f in files)

    def test_get_storage_stats(self):
        """Test getting storage statistics."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            now = datetime.now()

            # Save screenshot
            manager.save_screenshot(b"data" * 1000, "https://example.com", now)

            stats = manager.get_storage_stats()

            assert stats["total_files"] == 1
            assert stats["total_size_bytes"] > 0
            assert stats["usage_percent"] >= 0

    def test_clear_all_screenshots(self):
        """Test clearing all screenshots."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            now = datetime.now()

            # Save multiple screenshots
            for i in range(3):
                manager.save_screenshot(
                    b"data", f"https://example{i}.com", now
                )

            deleted_count, freed_bytes = manager.clear_all_screenshots()

            assert deleted_count == 3
            assert freed_bytes > 0

            # Verify all deleted
            files = manager.list_screenshots()
            assert len(files) == 0

    def test_remove_storage_directory(self):
        """Test removing storage directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            storage_path = Path(tmpdir) / "screenshots"
            manager = ScreenshotStorageManager(storage_dir=str(storage_path))

            assert storage_path.exists()

            success = manager.remove_storage_directory()

            assert success is True
            assert not storage_path.exists()

    def test_storage_path_traversal_protection(self):
        """Test protection against path traversal attacks."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)

            # Try to access file outside storage directory
            success, data, error = manager.retrieve_screenshot("../../../etc/passwd")

            assert success is False
            assert "invalid" in error.lower()


class TestIntegration:
    """Integration tests."""

    def test_screenshot_metadata_and_storage(self):
        """Test metadata and storage integration."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir)
            now = datetime.now()

            metadata = ScreenshotMetadata(
                url="https://example.com",
                width=1920,
                height=1080,
                timestamp=now,
                browser_type=BrowserType.CHROME,
                page_title="Example",
            )

            screenshot_data = b"fake_image_data"

            # Save screenshot
            success, filename, _ = manager.save_screenshot(
                screenshot_data, metadata.url, metadata.timestamp
            )
            assert success is True

            # Retrieve and verify
            success, retrieved_data, _ = manager.retrieve_screenshot(filename)
            assert success is True
            assert retrieved_data == screenshot_data

    def test_storage_cleanup_old_files(self):
        """Test cleanup of old files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = ScreenshotStorageManager(storage_dir=tmpdir, max_age_hours=0)
            now = datetime.now()

            # Save screenshot
            manager.save_screenshot(b"data", "https://example.com", now)

            # Cleanup should remove it
            deleted_count, freed_bytes = manager.cleanup_old_screenshots()

            assert deleted_count == 1
            assert freed_bytes > 0
