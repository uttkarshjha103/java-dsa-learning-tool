# Phishing Detection Shield - Chrome Extension

Real-time phishing detection and prevention extension for Chrome browser (90+).

## Project Structure

```
phishing-detection-extension/
├── manifest.json                 # Extension configuration
├── package.json                  # Dependencies
├── README.md                     # This file
├── src/
│   ├── background/
│   │   └── background.js        # Service worker - URL interception, API communication
│   ├── content/
│   │   └── content.js           # Content script - Page interaction, alert display
│   ├── popup/
│   │   ├── popup.html           # Popup UI
│   │   ├── popup.css            # Popup styling
│   │   └── popup.js             # Popup logic
│   └── injected/
│       └── injected.js          # Injected script - Form monitoring, sensitive data detection
└── assets/
    └── icons/
        ├── icon-16.png          # Extension icon (16x16)
        ├── icon-48.png          # Extension icon (48x48)
        └── icon-128.png         # Extension icon (128x128)
```

## Features

### URL Interception & Analysis
- Intercepts URL navigation and form submissions
- Sends URLs to backend API for real-time analysis
- Displays threat alerts with confidence scores
- Caches results for offline access

### Threat Alert Display
- Fixed banner alerts for phishing detection
- Modal dialogs for form submission blocking
- Visual indicators for suspicious links
- Remediation guidance and reporting options

### User Feedback Collection
- Feedback modal for verdict validation
- Confidence scoring from users
- Reason collection for false positives/negatives
- Automatic model retraining triggers

### Local Cache Management
- Domain reputation caching (24-hour TTL)
- URL analysis result caching
- Offline mode support with cached data
- Automatic cache cleanup every 6 hours

### Popup UI
- Current page URL display
- One-click page scanning
- Quick action buttons (Report, Feedback)
- Settings for auto-scan, alerts, offline mode
- Cache status and management

## Installation

### Development Setup

1. Clone the repository
2. Install dependencies:
   ```bash
   npm install
   ```

3. Load extension in Chrome:
   - Open `chrome://extensions/`
   - Enable "Developer mode"
   - Click "Load unpacked"
   - Select the `phishing-detection-extension` directory

### Configuration

Before using the extension, configure the backend API:

1. Update `API_BASE_URL` in `src/background/background.js`:
   ```javascript
   const API_BASE_URL = 'http://your-backend-api.com/api/v1';
   ```

2. Set authentication token in Chrome storage:
   ```javascript
   chrome.storage.sync.set({ authToken: 'your-auth-token' });
   ```

## Usage

### Automatic Scanning
- Enable "Auto-scan pages" in settings (default: enabled)
- Extension automatically analyzes each page you visit
- Threat alerts display if phishing detected

### Manual Scanning
- Click extension icon in toolbar
- Click "Scan This Page" button
- View analysis results in popup

### Reporting Phishing
- Click "Report Phishing" button in popup
- Or click "Report" in threat alert banner
- Provides feedback to improve detection

### Offline Mode
- Enable "Offline mode" in settings
- Uses only cached domain reputation data
- Useful when backend API is unavailable

## API Communication

### Endpoints Used

- `POST /api/v1/analyze/url` - Analyze URL for phishing
- `POST /api/v1/feedback` - Submit user feedback
- `POST /api/v1/report` - Report phishing URL

### Authentication

All API requests include Bearer token:
```
Authorization: Bearer {authToken}
```

## Permissions

The extension requests the following permissions:

- `activeTab` - Access current tab information
- `scripting` - Inject content scripts
- `webRequest` - Monitor web requests
- `tabs` - Access tab data
- `storage` - Store cache and settings
- `webNavigation` - Monitor page navigation
- `alarms` - Schedule cache cleanup

## Data Storage

### Chrome Storage (Local)
- URL analysis cache (24-hour TTL)
- Domain reputation cache (24-hour TTL)
- Cache initialization flag

### Chrome Storage (Sync)
- Authentication token
- User settings (auto-scan, alerts, offline mode)

## Performance

- URL analysis: <100ms (backend target)
- Cache hit rate: >80% for repeated domains
- Memory usage: <50MB typical
- Cache cleanup: Every 6 hours

## Browser Compatibility

- Chrome 90+
- Chromium-based browsers (Edge, Brave, etc.)

## Security Considerations

- All API communication uses HTTPS
- Authentication tokens stored securely
- No sensitive data stored locally
- Content scripts run in isolated context
- Injected scripts have limited access

## Troubleshooting

### Extension not working
1. Check backend API is running
2. Verify authentication token is set
3. Check browser console for errors (F12)
4. Clear cache and reload extension

### Alerts not displaying
1. Verify "Show threat alerts" is enabled
2. Check if page allows overlays
3. Check browser console for JavaScript errors

### Slow performance
1. Clear cache (Settings > Clear Cache)
2. Disable offline mode if not needed
3. Check backend API response times

## Development

### Building
```bash
npm run build
```

### Development Mode
```bash
npm run dev
```

### Linting
```bash
npm run lint
```

### Testing
```bash
npm test
```

## Future Enhancements

- Email plugin integration (Gmail, Outlook)
- SMS phishing detection
- Visual phishing detection (fake login pages)
- Graph-based campaign detection
- Advanced threat intelligence integration
- Machine learning model updates

## License

MIT

## Support

For issues or feature requests, please contact the development team.
