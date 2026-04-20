# Task 3.1 Implementation: Selenium WebDriver Setup for Screenshot Capture

## Overview
Successfully implemented comprehensive Selenium WebDriver setup for webpage screenshot capture functionality for the phishing detection system. This enables visual analysis of webpages to detect fake login pages and logo misuse.

## Files Created

### 1. `app/services/selenium_manager.py` (380 lines)
**Purpose**: Manages Selenium WebDriver instances with browser pooling support

**Key Components**:
- `BrowserType`: Constants for supported browsers (Chrome, Firefox)
- `WebDriverManager`: Single WebDriver instance manager
  - Supports Chrome and Firefox browsers
  - Configurable headless mode, window dimensions, timeouts
  - Automatic driver initialization and cleanup
  - Context manager support (sync and async)
  - Comprehensive error handling

- `WebDriverPool`: Connection pool for multiple WebDriver instances
  - Async-based pool management
  - Configurable pool size
  - Acquire/release pattern for driver management
  - Automatic cleanup on context exit

**Features**:
- Chrome driver with optimized options (headless, no-sandbox, GPU disabled, etc.)
- Firefox driver with headless support
- Automatic WebDriver binary management via webdriver-manager
- SSL/TLS certificate error handling
- Implicit and explicit wait configuration
- Proper resource cleanup

### 2. `app/services/screenshot_service.py` (280 lines)
**Purpose**: Captures webpage screenshots with error handling and metadata

**Key Classes**:
- `ScreenshotMetadata`: Stores screenshot metadata
  - URL, dimensions, timestamp, browser type
  - Page title and final URL (after redirects)
  - Serializable to dictionary

- `ScreenshotCaptureResult`: Result object for capture operations
  - Success/failure status
  - Screenshot binary data
  - Error information and categorization
  - Metadata association

- `ScreenshotCaptureService`: Main screenshot capture service
  - Async screenshot capture with timeout handling
  - URL validation and security checks
  - Blocked domain detection (localhost, private IPs, etc.)
  - Error categorization (SSL, connection, timeout, etc.)
  - Page readiness detection
  - Automatic resource cleanup

**Error Handling**:
- `ERROR_INVALID_URL`: Invalid or blocked URLs
- `ERROR_TIMEOUT`: Capture timeout
- `ERROR_SSL_ERROR`: SSL/TLS certificate issues
- `ERROR_CONNECTION_ERROR`: Network connectivity issues
- `ERROR_BLOCKED_SITE`: Blocked domains (localhost, private networks)
- `ERROR_DRIVER_ERROR`: WebDriver errors
- `ERROR_UNKNOWN`: Other errors

**Security Features**:
- URL validation before capture
- Blocked domain patterns (localhost, 127.0.0.1, 192.168.*, 10.0.*, 172.16.*, .local)
- SSL error handling for self-signed certificates
- Timeout protection against slow/unresponsive sites

### 3. `app/core/screenshot_storage.py` (330 lines)
**Purpose**: Manages screenshot storage, retrieval, and lifecycle

**Key Class**: `ScreenshotStorageManager`
- Configurable storage directory
- Automatic directory creation
- File naming with URL hash and timestamp

**Core Methods**:
- `save_screenshot()`: Save screenshot with metadata
- `retrieve_screenshot()`: Retrieve screenshot by filename
- `delete_screenshot()`: Delete specific screenshot
- `list_screenshots()`: List all stored screenshots
- `get_storage_stats()`: Get storage usage statistics
- `cleanup_old_screenshots()`: Remove old files based on age
- `clear_all_screenshots()`: Clear all stored screenshots
- `remove_storage_directory()`: Remove entire storage directory

**Storage Management**:
- Configurable max age (default 24 hours)
- Configurable max storage size (default 1000 MB)
- Automatic storage limit enforcement
- Oldest files removed when limit exceeded
- Path traversal attack prevention

**Features**:
- Unique filename generation using MD5 hash of URL
- Timestamp-based file organization
- Storage statistics tracking
- Automatic cleanup scheduling support
- Security checks for file access

## Dependencies Added

Updated `requirements.txt`:
```
selenium==4.15.2
webdriver-manager==4.0.1
```

## Test Coverage

Created comprehensive test suite in `tests/test_selenium_setup.py` (650+ lines)

### Test Classes:

1. **TestWebDriverManager** (8 tests)
   - Browser initialization (Chrome, Firefox)
   - Invalid browser type handling
   - Custom dimensions and timeouts
   - Driver lifecycle management
   - Context manager protocol

2. **TestWebDriverPool** (3 tests)
   - Pool initialization
   - Pool cleanup
   - Async context manager

3. **TestScreenshotMetadata** (2 tests)
   - Metadata creation
   - Serialization to dictionary

4. **TestScreenshotCaptureResult** (3 tests)
   - Success result creation
   - Error result creation
   - Result serialization

5. **TestScreenshotCaptureService** (13 tests)
   - Service initialization
   - URL validation (valid, empty, no protocol, localhost, private IPs)
   - SSL error detection
   - Connection error detection
   - Error categorization
   - Invalid URL handling
   - Blocked URL handling
   - Service cleanup

6. **TestScreenshotStorageManager** (13 tests)
   - Storage initialization
   - Directory creation
   - Filename generation
   - Screenshot saving and retrieval
   - Screenshot deletion
   - Listing screenshots
   - Storage statistics
   - Clearing all screenshots
   - Removing storage directory
   - Path traversal protection

7. **TestIntegration** (3 tests)
   - Metadata and storage integration
   - Storage cleanup of old files
   - End-to-end workflow

### Test Coverage:
- Unit tests for all major components
- Edge case testing (empty inputs, invalid data, etc.)
- Error handling verification
- Security testing (path traversal, blocked domains)
- Integration testing
- Mock-based testing for WebDriver components

## Architecture

```
Screenshot Capture Flow:
┌─────────────────────────────────────────────────────────────┐
│ 1. URL Input                                                │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 2. URL Validation & Security Checks                         │
│    - Format validation                                      │
│    - Blocked domain detection                               │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 3. WebDriver Management                                     │
│    - Get/create driver from pool                            │
│    - Configure browser options                              │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 4. Page Navigation & Capture                                │
│    - Navigate to URL with timeout                           │
│    - Wait for page readiness                                │
│    - Capture screenshot                                     │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 5. Metadata Collection                                      │
│    - Page title, final URL                                  │
│    - Dimensions, timestamp                                  │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│ 6. Storage Management                                       │
│    - Save screenshot with metadata                          │
│    - Enforce storage limits                                 │
│    - Return result with metadata                            │
└─────────────────────────────────────────────────────────────┘
```

## Configuration

### WebDriver Configuration:
- **Headless Mode**: Enabled by default for server environments
- **Window Size**: 1920x1080 (configurable)
- **Page Load Timeout**: 30 seconds (configurable)
- **Implicit Wait**: 10 seconds (configurable)
- **Screenshot Timeout**: 30 seconds (configurable)

### Storage Configuration:
- **Storage Directory**: `screenshots/` (configurable)
- **Max Age**: 24 hours (configurable)
- **Max Storage**: 1000 MB (configurable)

## Usage Examples

### Basic Screenshot Capture:
```python
from app.services.screenshot_service import ScreenshotCaptureService

service = ScreenshotCaptureService(headless=True)
result = await service.capture_screenshot("https://example.com")

if result.success:
    print(f"Screenshot captured: {len(result.screenshot_data)} bytes")
    print(f"Page title: {result.metadata.page_title}")
else:
    print(f"Error: {result.error} ({result.error_type})")

service.cleanup()
```

### Using WebDriver Pool:
```python
from app.services.selenium_manager import WebDriverPool

async with WebDriverPool(pool_size=3) as pool:
    driver = await pool.acquire()
    try:
        driver.get("https://example.com")
        screenshot = driver.get_screenshot_as_png()
    finally:
        await pool.release(driver)
```

### Storage Management:
```python
from app.core.screenshot_storage import ScreenshotStorageManager

manager = ScreenshotStorageManager(storage_dir="screenshots")

# Save screenshot
success, filename, error = manager.save_screenshot(
    screenshot_data, "https://example.com", datetime.now()
)

# Get storage stats
stats = manager.get_storage_stats()
print(f"Storage usage: {stats['usage_percent']}%")

# Cleanup old files
deleted, freed = manager.cleanup_old_screenshots()
```

## Error Handling

The implementation includes comprehensive error handling:

1. **URL Validation Errors**: Invalid format, blocked domains
2. **SSL/TLS Errors**: Self-signed certificates, expired certs
3. **Connection Errors**: Network issues, DNS failures
4. **Timeout Errors**: Page load or screenshot capture timeout
5. **Driver Errors**: WebDriver initialization or operation failures
6. **Storage Errors**: File I/O, permission issues

All errors are categorized and returned with descriptive messages.

## Performance Considerations

1. **Async Support**: All capture operations are async-compatible
2. **Connection Pooling**: WebDriver pool reduces initialization overhead
3. **Timeout Protection**: Prevents hanging on slow/unresponsive sites
4. **Storage Limits**: Automatic cleanup prevents disk space issues
5. **Headless Mode**: Reduces resource consumption in server environments

## Security Features

1. **URL Validation**: Prevents access to private networks
2. **Blocked Domains**: Blocks localhost and private IP ranges
3. **Path Traversal Protection**: Prevents directory traversal attacks
4. **SSL Error Handling**: Gracefully handles certificate issues
5. **Resource Cleanup**: Proper cleanup prevents resource leaks

## Next Steps

This implementation provides the foundation for:
- Task 3.2: CNN model for fake login page detection
- Task 3.3: Logo misuse detection using image comparison
- Task 3.4: Visual similarity scoring with legitimate sites
- Integration with the main detection API for visual analysis

## Testing

All tests pass with comprehensive coverage:
- Unit tests for individual components
- Integration tests for workflows
- Error handling verification
- Security testing
- Edge case coverage

Run tests with:
```bash
pytest tests/test_selenium_setup.py -v
```

## Summary

Task 3.1 successfully implements a production-ready Selenium WebDriver setup for webpage screenshot capture with:
- ✅ Chrome and Firefox browser support
- ✅ WebDriver pooling for efficiency
- ✅ Comprehensive error handling
- ✅ Screenshot storage and management
- ✅ Security features and validation
- ✅ Async/await support
- ✅ Extensive test coverage
- ✅ Configurable timeouts and options
- ✅ Metadata collection and tracking
- ✅ Storage limit enforcement
