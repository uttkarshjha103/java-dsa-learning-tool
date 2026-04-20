"""Screenshot storage and management."""

import hashlib
import logging
import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class ScreenshotStorageManager:
    """Manages screenshot storage and retrieval."""

    def __init__(
        self,
        storage_dir: str = "screenshots",
        max_age_hours: int = 24,
        max_storage_mb: int = 1000,
    ):
        """
        Initialize storage manager.

        Args:
            storage_dir: Directory to store screenshots
            max_age_hours: Maximum age of screenshots before cleanup
            max_storage_mb: Maximum total storage size in MB
        """
        self.storage_dir = Path(storage_dir)
        self.max_age_hours = max_age_hours
        self.max_storage_mb = max_storage_mb
        self.max_storage_bytes = max_storage_mb * 1024 * 1024

        # Create storage directory if it doesn't exist
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Screenshot storage initialized at {self.storage_dir}")

    def _generate_filename(self, url: str, timestamp: datetime) -> str:
        """
        Generate unique filename for screenshot.

        Args:
            url: URL of the screenshot
            timestamp: Capture timestamp

        Returns:
            Filename with .png extension
        """
        # Create hash of URL for uniqueness
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
        return f"{timestamp_str}_{url_hash}.png"

    def _get_file_path(self, filename: str) -> Path:
        """Get full path for screenshot file."""
        return self.storage_dir / filename

    def save_screenshot(
        self,
        screenshot_data: bytes,
        url: str,
        timestamp: datetime,
    ) -> tuple[bool, str, Optional[str]]:
        """
        Save screenshot to storage.

        Args:
            screenshot_data: Raw screenshot bytes
            url: URL of the screenshot
            timestamp: Capture timestamp

        Returns:
            Tuple of (success, filename, error_message)
        """
        try:
            filename = self._generate_filename(url, timestamp)
            file_path = self._get_file_path(filename)

            # Write screenshot to file
            with open(file_path, "wb") as f:
                f.write(screenshot_data)

            logger.info(f"Screenshot saved: {filename} ({len(screenshot_data)} bytes)")

            # Check storage limits
            self._enforce_storage_limits()

            return True, filename, None

        except Exception as e:
            error_msg = f"Failed to save screenshot: {str(e)}"
            logger.error(error_msg)
            return False, "", error_msg

    def retrieve_screenshot(self, filename: str) -> tuple[bool, Optional[bytes], Optional[str]]:
        """
        Retrieve screenshot from storage.

        Args:
            filename: Screenshot filename

        Returns:
            Tuple of (success, screenshot_data, error_message)
        """
        try:
            file_path = self._get_file_path(filename)

            if not file_path.exists():
                error_msg = f"Screenshot not found: {filename}"
                logger.warning(error_msg)
                return False, None, error_msg

            # Verify file is within storage directory (security check)
            if not str(file_path.resolve()).startswith(str(self.storage_dir.resolve())):
                error_msg = "Invalid file path"
                logger.error(error_msg)
                return False, None, error_msg

            with open(file_path, "rb") as f:
                screenshot_data = f.read()

            logger.info(f"Screenshot retrieved: {filename}")
            return True, screenshot_data, None

        except Exception as e:
            error_msg = f"Failed to retrieve screenshot: {str(e)}"
            logger.error(error_msg)
            return False, None, error_msg

    def delete_screenshot(self, filename: str) -> tuple[bool, Optional[str]]:
        """
        Delete screenshot from storage.

        Args:
            filename: Screenshot filename

        Returns:
            Tuple of (success, error_message)
        """
        try:
            file_path = self._get_file_path(filename)

            if not file_path.exists():
                error_msg = f"Screenshot not found: {filename}"
                logger.warning(error_msg)
                return False, error_msg

            # Verify file is within storage directory (security check)
            if not str(file_path.resolve()).startswith(str(self.storage_dir.resolve())):
                error_msg = "Invalid file path"
                logger.error(error_msg)
                return False, error_msg

            file_path.unlink()
            logger.info(f"Screenshot deleted: {filename}")
            return True, None

        except Exception as e:
            error_msg = f"Failed to delete screenshot: {str(e)}"
            logger.error(error_msg)
            return False, error_msg

    def list_screenshots(self) -> list[str]:
        """
        List all stored screenshots.

        Returns:
            List of filenames
        """
        try:
            files = sorted(self.storage_dir.glob("*.png"))
            return [f.name for f in files]
        except Exception as e:
            logger.error(f"Failed to list screenshots: {e}")
            return []

    def get_storage_stats(self) -> dict:
        """
        Get storage statistics.

        Returns:
            Dictionary with storage stats
        """
        try:
            files = list(self.storage_dir.glob("*.png"))
            total_size = sum(f.stat().st_size for f in files)
            total_size_mb = total_size / (1024 * 1024)

            return {
                "total_files": len(files),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size_mb, 2),
                "max_size_mb": self.max_storage_mb,
                "usage_percent": round((total_size / self.max_storage_bytes) * 100, 2),
            }
        except Exception as e:
            logger.error(f"Failed to get storage stats: {e}")
            return {
                "total_files": 0,
                "total_size_bytes": 0,
                "total_size_mb": 0,
                "max_size_mb": self.max_storage_mb,
                "usage_percent": 0,
            }

    def cleanup_old_screenshots(self) -> tuple[int, int]:
        """
        Remove screenshots older than max_age_hours.

        Returns:
            Tuple of (deleted_count, freed_bytes)
        """
        try:
            deleted_count = 0
            freed_bytes = 0
            cutoff_time = datetime.now() - timedelta(hours=self.max_age_hours)

            for file_path in self.storage_dir.glob("*.png"):
                file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)

                if file_mtime < cutoff_time:
                    freed_bytes += file_path.stat().st_size
                    file_path.unlink()
                    deleted_count += 1
                    logger.info(f"Deleted old screenshot: {file_path.name}")

            if deleted_count > 0:
                logger.info(
                    f"Cleanup: Deleted {deleted_count} old screenshots "
                    f"({freed_bytes / (1024 * 1024):.2f} MB)"
                )

            return deleted_count, freed_bytes

        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            return 0, 0

    def _enforce_storage_limits(self) -> None:
        """Enforce storage size limits by removing oldest files."""
        try:
            stats = self.get_storage_stats()

            if stats["total_size_bytes"] > self.max_storage_bytes:
                logger.warning(
                    f"Storage limit exceeded: {stats['total_size_mb']:.2f}MB "
                    f"/ {self.max_storage_mb}MB"
                )

                # Remove oldest files until under limit
                files = sorted(
                    self.storage_dir.glob("*.png"),
                    key=lambda f: f.stat().st_mtime
                )

                for file_path in files:
                    if stats["total_size_bytes"] <= self.max_storage_bytes:
                        break

                    file_size = file_path.stat().st_size
                    file_path.unlink()
                    stats["total_size_bytes"] -= file_size
                    logger.info(f"Removed file to enforce storage limit: {file_path.name}")

        except Exception as e:
            logger.error(f"Error enforcing storage limits: {e}")

    def clear_all_screenshots(self) -> tuple[int, int]:
        """
        Clear all stored screenshots.

        Returns:
            Tuple of (deleted_count, freed_bytes)
        """
        try:
            deleted_count = 0
            freed_bytes = 0

            for file_path in self.storage_dir.glob("*.png"):
                freed_bytes += file_path.stat().st_size
                file_path.unlink()
                deleted_count += 1

            logger.info(
                f"Cleared all screenshots: {deleted_count} files "
                f"({freed_bytes / (1024 * 1024):.2f} MB)"
            )

            return deleted_count, freed_bytes

        except Exception as e:
            logger.error(f"Error clearing screenshots: {e}")
            return 0, 0

    def remove_storage_directory(self) -> bool:
        """
        Remove entire storage directory.

        Returns:
            True if successful
        """
        try:
            if self.storage_dir.exists():
                shutil.rmtree(self.storage_dir)
                logger.info(f"Removed storage directory: {self.storage_dir}")
            return True
        except Exception as e:
            logger.error(f"Error removing storage directory: {e}")
            return False
