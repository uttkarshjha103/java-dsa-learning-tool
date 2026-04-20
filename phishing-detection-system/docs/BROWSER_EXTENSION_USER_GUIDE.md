# Phishing Detection Browser Extension - User Guide

## Table of Contents

1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Getting Started](#getting-started)
4. [Features](#features)
5. [Using the Extension](#using-the-extension)
6. [Understanding Threat Alerts](#understanding-threat-alerts)
7. [Settings & Configuration](#settings--configuration)
8. [Troubleshooting](#troubleshooting)
9. [Privacy & Security](#privacy--security)
10. [FAQ](#faq)

---

## Introduction

The Phishing Detection Browser Extension provides real-time protection against phishing attacks while you browse the web. It automatically scans URLs, highlights suspicious links in emails, and alerts you to potential threats before you interact with malicious content.

### Key Features

- **Real-time URL scanning** - Automatically checks every website you visit
- **Email protection** - Highlights suspicious links in Gmail and Outlook
- **Instant threat alerts** - Get notified immediately when phishing is detected
- **One-click reporting** - Help improve detection by reporting false positives
- **Offline protection** - Basic protection even without internet connection
- **Privacy-focused** - Your browsing data stays private

### System Requirements

- **Browser**: Chrome 90+ or Firefox 88+
- **Operating System**: Windows, macOS, or Linux
- **Internet Connection**: Required for full protection (offline mode available)
- **Account**: Free account required (sign up during installation)

---

## Installation

### Chrome Installation

1. **Open Chrome Web Store**
   - Visit: https://chrome.google.com/webstore
   - Search for "Phishing Detection Extension"

2. **Add to Chrome**
   - Click "Add to Chrome" button
   - Click "Add extension" in the confirmation dialog

3. **Pin the Extension** (Recommended)
   - Click the puzzle icon in Chrome toolbar
   - Find "Phishing Detection" and click the pin icon
   - Extension icon will appear in your toolbar

4. **Sign In or Create Account**
   - Click the extension icon
   - Choose "Sign In" or "Create Account"
   - Follow the on-screen instructions

### Firefox Installation

1. **Open Firefox Add-ons**
   - Visit: https://addons.mozilla.org
   - Search for "Phishing Detection Extension"

2. **Add to Firefox**
   - Click "Add to Firefox" button
   - Click "Add" in the confirmation dialog

3. **Pin the Extension** (Recommended)
   - Right-click the extension icon
   - Select "Pin to Toolbar"

4. **Sign In or Create Account**
   - Click the extension icon
   - Choose "Sign In" or "Create Account"
   - Follow the on-screen instructions

### Manual Installation (Developer Mode)

For advanced users or testing:

1. **Download Extension Package**
   - Download from: https://github.com/your-org/phishing-detection-extension/releases
   - Extract the ZIP file

2. **Enable Developer Mode**
   - Chrome: Go to `chrome://extensions/` → Enable "Developer mode"
   - Firefox: Go to `about:debugging` → "This Firefox" → "Load Temporary Add-on"

3. **Load Extension**
   - Chrome: Click "Load unpacked" → Select extracted folder
   - Firefox: Select `manifest.json` from extracted folder

---

## Getting Started

### First-Time Setup

After installation, you'll see a welcome screen:

1. **Create Account or Sign In**
   - Enter your email address
   - Create a secure password
   - Verify your email (check inbox)

2. **Grant Permissions**
   - The extension needs permissions to:
     - Read and modify website content (for scanning)
     - Access your browsing history (for threat detection)
     - Display notifications (for alerts)
   - Click "Allow" to grant permissions

3. **Configure Settings** (Optional)
   - Choose alert sensitivity (Low, Medium, High)
   - Enable/disable email scanning
   - Set up offline mode

4. **You're Protected!**
   - Green shield icon = Active protection
   - Extension works automatically in the background

### Quick Tour

**Extension Icon States**:
- 🟢 Green Shield: Protection active, no threats detected
- 🟡 Yellow Shield: Suspicious activity detected
- 🔴 Red Shield: Phishing threat detected
- ⚪ Gray Shield: Extension disabled or offline

**Popup Interface**:
- Click the extension icon to see:
  - Current protection status
  - Recent scans
  - Threat statistics
  - Quick settings

---

## Features

### 1. Automatic URL Scanning

**How it works**:
- Every URL you visit is automatically scanned
- Analysis happens in real-time (<100ms)
- Results are cached for faster repeat visits

**What it checks**:
- Domain reputation and age
- SSL/TLS certificate validity
- Known phishing databases
- Visual similarity to legitimate sites
- Suspicious URL patterns

**User experience**:
- Seamless - no action required
- Instant alerts if threat detected
- Option to proceed anyway (with warning)

### 2. Email Link Protection

**Supported Email Clients**:
- Gmail (web interface)
- Outlook (web interface)
- Yahoo Mail (coming soon)

**How it works**:
- Scans all links in your emails
- Highlights suspicious links in red
- Shows risk score on hover
- Blocks clicks to dangerous links

**Visual indicators**:
- 🟢 Green underline: Safe link
- 🟡 Yellow underline: Suspicious link
- 🔴 Red underline: Dangerous link

### 3. Threat Alerts

**Alert Types**:

**High Risk Alert** (Red):
```
⚠️ PHISHING DETECTED
This website is attempting to steal your information.
Do not enter any personal data.

[View Details] [Report False Positive] [Go Back]
```

**Medium Risk Alert** (Yellow):
```
⚠️ SUSPICIOUS WEBSITE
This website shows signs of phishing.
Proceed with caution.

[View Details] [Continue Anyway] [Go Back]
```

**Low Risk Alert** (Blue):
```
ℹ️ NEW WEBSITE
This website is recently registered.
Verify legitimacy before entering data.

[View Details] [Continue]
```

### 4. One-Click Reporting

Help improve detection accuracy:

**Report False Positive**:
- If a safe site is flagged as phishing
- Click "Report False Positive"
- Add optional comment
- Submit report

**Report Phishing**:
- If you encounter a phishing site not detected
- Click extension icon → "Report Phishing"
- Provide details
- Submit report

### 5. Offline Protection

**How it works**:
- Caches domain reputations locally
- Uses rule-based detection when offline
- Syncs with server when connection restored

**Limitations**:
- Reduced accuracy compared to online mode
- No visual analysis
- No real-time threat intelligence

**Enable offline mode**:
- Click extension icon → Settings
- Enable "Offline Protection"
- Choose cache size (100MB - 500MB)

---

## Using the Extension

### Browsing Normally

1. **Browse as usual** - Extension works automatically
2. **Watch for alerts** - Pay attention to notifications
3. **Check icon color** - Green = safe, Red = danger
4. **Review blocked sites** - Click icon to see details

### When You See an Alert

**High Risk (Red) Alert**:
1. **Stop immediately** - Do not proceed
2. **Close the tab** - Don't enter any information
3. **Report if needed** - Help others by reporting
4. **Clear browser data** - If you entered information

**Medium Risk (Yellow) Alert**:
1. **Proceed with caution** - Verify site legitimacy
2. **Check URL carefully** - Look for typos or suspicious domains
3. **Don't enter sensitive data** - Avoid passwords or credit cards
4. **Use alternative method** - Contact company directly if unsure

**Low Risk (Blue) Alert**:
1. **Verify legitimacy** - Check if site is expected
2. **Look for trust indicators** - SSL certificate, contact info
3. **Proceed if confident** - Use your judgment
4. **Report if false positive** - Help improve accuracy

### Checking Email Links

1. **Open your email** - Gmail or Outlook web interface
2. **Look for colored underlines** - Links are automatically highlighted
3. **Hover over links** - See risk score and details
4. **Click safely** - Green links are safe to click
5. **Avoid red links** - Do not click dangerous links

### Viewing Scan History

1. **Click extension icon**
2. **Select "History" tab**
3. **View recent scans**:
   - URL scanned
   - Risk score
   - Verdict (Safe/Suspicious/Phishing)
   - Timestamp
4. **Filter by verdict** - Show only threats
5. **Export history** - Download as CSV

### Managing Whitelist

Add trusted sites to whitelist:

1. **Click extension icon**
2. **Go to Settings → Whitelist**
3. **Click "Add Site"**
4. **Enter domain** (e.g., example.com)
5. **Click "Save"**

Remove from whitelist:
1. **Go to Settings → Whitelist**
2. **Find site in list**
3. **Click "Remove" button**

---

## Understanding Threat Alerts

### Risk Scores

**0-30 (Low Risk)** - Green:
- Site appears legitimate
- No significant threats detected
- Safe to proceed

**31-60 (Medium Risk)** - Yellow:
- Some suspicious indicators present
- Proceed with caution
- Verify site legitimacy

**61-80 (High Risk)** - Orange:
- Multiple phishing indicators
- Likely phishing attempt
- Do not enter sensitive data

**81-100 (Critical Risk)** - Red:
- Confirmed phishing site
- Immediate threat
- Do not proceed

### Threat Indicators

**URL Indicators**:
- Recently registered domain (< 30 days)
- Suspicious characters (e.g., unicode lookalikes)
- Typosquatting (e.g., paypa1.com instead of paypal.com)
- Unusual TLD (e.g., .tk, .ml, .ga)

**Content Indicators**:
- Fake login forms
- Logo misuse
- Urgent language ("Act now!", "Account suspended")
- Requests for sensitive information

**Technical Indicators**:
- No SSL/TLS certificate
- Invalid SSL certificate
- Multiple redirects
- Known phishing infrastructure

### False Positives

Sometimes legitimate sites are flagged:

**Common causes**:
- New website (recently registered)
- Shared hosting with malicious sites
- Temporary security issues
- Overly aggressive detection

**What to do**:
1. Verify site legitimacy independently
2. Report false positive
3. Add to whitelist if trusted
4. Contact site owner if concerned

---

## Settings & Configuration

### General Settings

**Protection Level**:
- **Low**: Fewer alerts, may miss some threats
- **Medium** (Recommended): Balanced protection
- **High**: Maximum protection, more false positives

**Notifications**:
- Enable/disable desktop notifications
- Sound alerts on/off
- Alert frequency (Immediate, Batched)

**Auto-scan**:
- Enable/disable automatic scanning
- Scan delay (0ms - 1000ms)
- Scan on page load vs. on link click

### Email Protection

**Enable Email Scanning**:
- Toggle on/off
- Choose email providers (Gmail, Outlook)
- Link highlighting style

**Scan Settings**:
- Scan all links vs. external links only
- Show risk scores on hover
- Block dangerous links automatically

### Privacy Settings

**Data Collection**:
- Anonymous usage statistics (helps improve detection)
- Crash reports
- Threat reports

**Data Retention**:
- Scan history retention (7, 30, 90 days, Forever)
- Clear history on exit
- Export data

**Sync Settings**:
- Sync settings across devices
- Sync whitelist
- Sync scan history

### Advanced Settings

**Performance**:
- Cache size (100MB - 1GB)
- Parallel scans (1-5)
- Request timeout (5s - 30s)

**Developer Options**:
- Enable debug logging
- Show detailed scan results
- API endpoint configuration

---

## Troubleshooting

### Extension Not Working

**Problem**: Extension icon is gray or not responding

**Solutions**:
1. **Refresh the page** - Press F5 or Ctrl+R
2. **Restart browser** - Close and reopen browser
3. **Check permissions** - Ensure extension has required permissions
4. **Reinstall extension** - Remove and reinstall from store
5. **Check for updates** - Update to latest version

### Alerts Not Showing

**Problem**: No alerts appear when visiting suspicious sites

**Solutions**:
1. **Check protection level** - Ensure not set to "Low"
2. **Enable notifications** - Check browser notification settings
3. **Verify account** - Ensure signed in
4. **Check internet connection** - Extension needs connectivity
5. **Clear cache** - Settings → Clear Cache

### Email Links Not Highlighted

**Problem**: Links in Gmail/Outlook not showing colors

**Solutions**:
1. **Enable email protection** - Settings → Email Protection → On
2. **Refresh email page** - Reload Gmail/Outlook
3. **Check email provider** - Ensure Gmail or Outlook web interface
4. **Disable conflicting extensions** - Other security extensions may interfere
5. **Check permissions** - Extension needs access to email sites

### Slow Performance

**Problem**: Browser feels slow with extension enabled

**Solutions**:
1. **Reduce cache size** - Settings → Advanced → Cache Size
2. **Lower protection level** - Settings → Protection Level → Low
3. **Disable email scanning** - If not needed
4. **Clear scan history** - Settings → Clear History
5. **Update browser** - Ensure latest browser version

### False Positives

**Problem**: Legitimate sites flagged as phishing

**Solutions**:
1. **Report false positive** - Help improve accuracy
2. **Add to whitelist** - Settings → Whitelist → Add Site
3. **Lower protection level** - Settings → Protection Level → Medium
4. **Verify site independently** - Check if site is actually safe
5. **Contact support** - If persistent issue

---

## Privacy & Security

### What Data We Collect

**Required Data**:
- URLs you visit (for scanning)
- Scan results (for improvement)
- Account email (for authentication)

**Optional Data**:
- Anonymous usage statistics
- Crash reports
- Threat reports

### What We Don't Collect

- Passwords or credentials
- Form data or personal information
- Browsing history (beyond scanned URLs)
- Email content (only link URLs)

### Data Protection

**Encryption**:
- All data encrypted in transit (TLS 1.3)
- Scan results encrypted at rest
- No plain-text storage of sensitive data

**Data Retention**:
- Scan results: 90 days (configurable)
- Account data: Until account deletion
- Threat reports: Indefinitely (anonymized)

**Data Sharing**:
- We never sell your data
- No third-party advertising
- Threat data shared with security community (anonymized)

### Your Rights

**Access**: Request copy of your data
**Deletion**: Delete your account and all data
**Portability**: Export your data
**Opt-out**: Disable data collection

Contact privacy@phishing-detection.com for requests.

---

## FAQ

### General Questions

**Q: Is the extension free?**
A: Yes, the basic version is completely free. Premium features available for $4.99/month.

**Q: Does it work on mobile?**
A: Currently Chrome and Firefox desktop only. Mobile version coming soon.

**Q: Can I use it without an account?**
A: No, an account is required for full protection. Free to create.

**Q: Does it slow down my browser?**
A: Minimal impact. Scans complete in <100ms. Most users don't notice any slowdown.

### Protection Questions

**Q: How accurate is the detection?**
A: 95%+ accuracy on known phishing sites. Continuously improving with user feedback.

**Q: What if I accidentally visit a phishing site?**
A: You'll see an alert before the page loads. Don't enter any information and close the tab.

**Q: Can it protect against all phishing?**
A: No security solution is 100% effective. Always use caution online.

**Q: Does it work offline?**
A: Basic protection available offline using cached data. Full protection requires internet.

### Technical Questions

**Q: What permissions does it need?**
A: Read/modify web content, browsing history, notifications. Required for scanning.

**Q: Does it track my browsing?**
A: Only URLs are sent for scanning. No tracking or profiling.

**Q: Can I see the source code?**
A: Yes, open source on GitHub: https://github.com/your-org/phishing-detection-extension

**Q: How do I report bugs?**
A: GitHub Issues or email support@phishing-detection.com

### Account Questions

**Q: I forgot my password**
A: Click "Forgot Password" on sign-in screen. Reset link sent to email.

**Q: Can I use one account on multiple devices?**
A: Yes, settings and whitelist sync across devices.

**Q: How do I delete my account?**
A: Settings → Account → Delete Account. All data will be permanently deleted.

---

## Getting Help

### Support Channels

**Documentation**: https://docs.phishing-detection.com
**Email**: support@phishing-detection.com
**GitHub**: https://github.com/your-org/phishing-detection-extension/issues
**Community Forum**: https://community.phishing-detection.com

### Reporting Issues

When reporting issues, include:
- Browser version
- Extension version
- Steps to reproduce
- Screenshots (if applicable)
- Error messages

### Feature Requests

We welcome feature requests!
- Submit on GitHub Issues
- Vote on existing requests
- Join community discussions

---

## Updates & Changelog

The extension updates automatically. View changelog:
- Click extension icon → About → Changelog
- Visit: https://github.com/your-org/phishing-detection-extension/releases

**Recent Updates**:
- v1.2.0: Added offline protection
- v1.1.0: Improved email scanning
- v1.0.0: Initial release

---

## Tips for Staying Safe Online

1. **Always verify URLs** - Check for typos and suspicious domains
2. **Look for HTTPS** - Ensure sites use secure connections
3. **Be skeptical** - If it seems too good to be true, it probably is
4. **Don't click suspicious links** - Hover to preview destination
5. **Use strong passwords** - Unique password for each site
6. **Enable 2FA** - Two-factor authentication adds security
7. **Keep software updated** - Browser and extension updates
8. **Trust your instincts** - If something feels wrong, it probably is

---

**Extension Version**: 1.2.0
**Last Updated**: 2026-04-13
**Support**: support@phishing-detection.com
