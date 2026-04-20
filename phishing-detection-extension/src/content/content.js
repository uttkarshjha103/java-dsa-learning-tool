/**
 * Content Script - Real-Time Threat Alert Display
 * Runs in the context of web pages to intercept URLs, display threat alerts,
 * and block form submissions with comprehensive visual indicators
 * 
 * Features:
 * - Fixed banner alerts for phishing detection with threat levels
 * - Modal dialogs for form submission blocking
 * - Visual indicators for suspicious links
 * - Remediation guidance and reporting options
 * - Non-intrusive but visible alert design
 * - Multiple alert handling
 * - Threat level-based styling (red for phishing, yellow for suspicious)
 * - Alert dismissal and user interaction
 */

const ALERT_CONTAINER_ID = 'phishing-alert-container';
const FORM_BLOCK_CONTAINER_ID = 'form-block-container';
const LINK_INDICATOR_CLASS = 'phishing-link-indicator';
const THREAT_LEVEL = {
  PHISHING: 'phishing',
  SUSPICIOUS: 'suspicious',
  LEGITIMATE: 'legitimate'
};

// Track active alerts to handle multiple threats
const activeAlerts = new Map();

/**
 * Initialize content script
 */
function initializeContentScript() {
  console.log('[Phishing Detection] Content script initialized');
  
  // Intercept form submissions
  interceptFormSubmissions();
  
  // Listen for messages from background script
  chrome.runtime.onMessage.addListener(handleBackgroundMessage);
  
  // Scan current page URL on load
  scanCurrentPage();
  
  // Highlight suspicious links on page
  highlightSuspiciousLinks();
}

/**
 * Scan current page URL
 */
function scanCurrentPage() {
  const url = window.location.href;
  chrome.runtime.sendMessage(
    { action: 'analyzeURL', url: url },
    (response) => {
      if (response && response.success && response.data) {
        if (response.data.verdict === 'PHISHING' || response.data.verdict === 'SUSPICIOUS') {
          displayThreatAlert(response.data);
        }
      }
    }
  );
}

/**
 * Handle messages from background script
 */
function handleBackgroundMessage(request, sender, sendResponse) {
  if (request.action === 'displayThreatAlert') {
    displayThreatAlert(request.result);
    sendResponse({ success: true });
  }

  if (request.action === 'blockFormSubmission') {
    blockFormSubmission(request.result);
    sendResponse({ success: true });
  }
}

/**
 * Determine threat level and styling based on verdict and confidence
 */
function getThreatLevelInfo(verdict, confidence) {
  if (verdict === 'PHISHING') {
    return {
      level: THREAT_LEVEL.PHISHING,
      color: '#ff4444',
      bgGradient: 'linear-gradient(135deg, #ff4444 0%, #cc0000 100%)',
      icon: '🚨',
      title: 'Phishing Alert',
      description: 'This website appears to be a phishing attempt'
    };
  } else if (verdict === 'SUSPICIOUS') {
    return {
      level: THREAT_LEVEL.SUSPICIOUS,
      color: '#ff9800',
      bgGradient: 'linear-gradient(135deg, #ff9800 0%, #f57c00 100%)',
      icon: '⚠️',
      title: 'Suspicious Website',
      description: 'This website shows signs of suspicious activity'
    };
  }
  return {
    level: THREAT_LEVEL.LEGITIMATE,
    color: '#4CAF50',
    bgGradient: 'linear-gradient(135deg, #4CAF50 0%, #388E3C 100%)',
    icon: '✓',
    title: 'Safe Website',
    description: 'This website appears to be legitimate'
  };
}

/**
 * Display threat alert banner at top of page
 * Handles multiple alerts gracefully
 */
function displayThreatAlert(result) {
  // Check if alert already exists for this URL
  const alertKey = result.url || window.location.href;
  if (activeAlerts.has(alertKey)) {
    console.log('[Phishing Detection] Alert already displayed for this URL');
    return;
  }

  // Get threat level info
  const threatInfo = getThreatLevelInfo(result.verdict, result.confidence);

  // Create alert container
  const alertContainer = document.createElement('div');
  alertContainer.id = ALERT_CONTAINER_ID;
  alertContainer.className = `phishing-alert phishing-alert-${threatInfo.level}`;
  alertContainer.setAttribute('data-threat-level', threatInfo.level);
  alertContainer.setAttribute('data-url', alertKey);
  
  // Apply base styles
  alertContainer.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    background: ${threatInfo.bgGradient};
    color: white;
    padding: 16px 20px;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 14px;
    z-index: 2147483647;
    box-shadow: 0 4px 12px rgba(0,0,0,0.25);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 20px;
    animation: slideDown 0.3s ease-out;
  `;

  // Add animation keyframes if not already present
  if (!document.getElementById('phishing-alert-styles')) {
    const style = document.createElement('style');
    style.id = 'phishing-alert-styles';
    style.textContent = `
      @keyframes slideDown {
        from {
          transform: translateY(-100%);
          opacity: 0;
        }
        to {
          transform: translateY(0);
          opacity: 1;
        }
      }
      
      @keyframes slideUp {
        from {
          transform: translateY(0);
          opacity: 1;
        }
        to {
          transform: translateY(-100%);
          opacity: 0;
        }
      }
      
      .phishing-alert-dismiss {
        animation: slideUp 0.3s ease-out forwards;
      }
      
      .phishing-link-indicator {
        position: relative;
        text-decoration: underline !important;
      }
      
      .phishing-link-indicator::after {
        content: '⚠️';
        position: absolute;
        right: -18px;
        top: -2px;
        font-size: 12px;
      }
    `;
    document.head.appendChild(style);
  }

  // Alert content section
  const content = document.createElement('div');
  content.style.cssText = `
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 4px;
  `;
  
  const title = document.createElement('strong');
  title.style.cssText = 'font-size: 15px; display: flex; align-items: center; gap: 8px;';
  title.innerHTML = `${threatInfo.icon} ${threatInfo.title}`;
  
  const description = document.createElement('div');
  description.style.cssText = 'font-size: 13px; opacity: 0.95;';
  description.textContent = threatInfo.description;
  
  const details = document.createElement('div');
  details.style.cssText = 'font-size: 12px; opacity: 0.85; margin-top: 4px;';
  details.innerHTML = `
    <strong>Confidence:</strong> ${(result.confidence * 100).toFixed(1)}% | 
    <strong>Risk Score:</strong> ${(result.riskScore || 0).toFixed(1)}/100
  `;
  
  content.appendChild(title);
  content.appendChild(description);
  content.appendChild(details);

  // Remediation guidance section
  const guidance = document.createElement('div');
  guidance.style.cssText = `
    font-size: 12px;
    opacity: 0.9;
    padding: 0 10px;
    border-left: 2px solid rgba(255,255,255,0.3);
    max-width: 300px;
  `;
  
  let guidanceText = '';
  if (threatInfo.level === THREAT_LEVEL.PHISHING) {
    guidanceText = '🔒 Do not enter personal information. Go back to the legitimate website.';
  } else if (threatInfo.level === THREAT_LEVEL.SUSPICIOUS) {
    guidanceText = '⚠️ Proceed with caution. Verify the website URL before entering information.';
  }
  
  guidance.textContent = guidanceText;

  // Action buttons section
  const actions = document.createElement('div');
  actions.style.cssText = `
    display: flex;
    gap: 10px;
    align-items: center;
    flex-shrink: 0;
  `;

  // Report button
  const reportBtn = document.createElement('button');
  reportBtn.textContent = '📋 Report';
  reportBtn.style.cssText = `
    background: white;
    color: ${threatInfo.color};
    border: none;
    padding: 8px 14px;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 600;
    font-size: 12px;
    transition: all 0.2s ease;
    white-space: nowrap;
  `;
  reportBtn.onmouseover = () => {
    reportBtn.style.transform = 'translateY(-2px)';
    reportBtn.style.boxShadow = '0 4px 8px rgba(0,0,0,0.2)';
  };
  reportBtn.onmouseout = () => {
    reportBtn.style.transform = 'translateY(0)';
    reportBtn.style.boxShadow = 'none';
  };
  reportBtn.onclick = () => reportPhishing(result, alertContainer);

  // Dismiss button
  const dismissBtn = document.createElement('button');
  dismissBtn.textContent = '✕';
  dismissBtn.style.cssText = `
    background: rgba(255,255,255,0.2);
    color: white;
    border: none;
    padding: 8px 12px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 18px;
    transition: all 0.2s ease;
    font-weight: bold;
  `;
  dismissBtn.onmouseover = () => {
    dismissBtn.style.background = 'rgba(255,255,255,0.3)';
  };
  dismissBtn.onmouseout = () => {
    dismissBtn.style.background = 'rgba(255,255,255,0.2)';
  };
  dismissBtn.onclick = () => dismissAlert(alertContainer, alertKey);

  actions.appendChild(reportBtn);
  actions.appendChild(dismissBtn);

  // Assemble alert
  alertContainer.appendChild(content);
  alertContainer.appendChild(guidance);
  alertContainer.appendChild(actions);

  // Insert at top of page
  document.body.insertBefore(alertContainer, document.body.firstChild);
  
  // Track active alert
  activeAlerts.set(alertKey, {
    container: alertContainer,
    result: result,
    threatInfo: threatInfo
  });

  console.log(`[Phishing Detection] Alert displayed for ${alertKey} (${threatInfo.level})`);
}

/**
 * Dismiss alert with animation
 */
function dismissAlert(alertContainer, alertKey) {
  alertContainer.classList.add('phishing-alert-dismiss');
  setTimeout(() => {
    if (alertContainer.parentNode) {
      alertContainer.remove();
    }
    activeAlerts.delete(alertKey);
    console.log(`[Phishing Detection] Alert dismissed for ${alertKey}`);
  }, 300);
}

/**
 * Block form submission with modal warning
 */
function blockFormSubmission(result) {
  // Create blocking overlay
  const overlay = document.createElement('div');
  overlay.id = FORM_BLOCK_CONTAINER_ID;
  overlay.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0,0,0,0.7);
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 2147483648;
    animation: fadeIn 0.2s ease-out;
  `;

  // Modal dialog
  const modal = document.createElement('div');
  modal.style.cssText = `
    background: white;
    border-radius: 12px;
    padding: 32px;
    max-width: 450px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    text-align: center;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    animation: scaleIn 0.3s ease-out;
  `;

  // Add animation keyframes
  if (!document.getElementById('phishing-modal-styles')) {
    const style = document.createElement('style');
    style.id = 'phishing-modal-styles';
    style.textContent = `
      @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
      }
      
      @keyframes scaleIn {
        from {
          transform: scale(0.9);
          opacity: 0;
        }
        to {
          transform: scale(1);
          opacity: 1;
        }
      }
    `;
    document.head.appendChild(style);
  }

  // Modal header
  const header = document.createElement('div');
  header.style.cssText = `
    margin-bottom: 20px;
    padding-bottom: 16px;
    border-bottom: 2px solid #f0f0f0;
  `;
  
  const headerIcon = document.createElement('div');
  headerIcon.style.cssText = 'font-size: 48px; margin-bottom: 12px;';
  headerIcon.textContent = '🚨';
  
  const headerTitle = document.createElement('h2');
  headerTitle.style.cssText = `
    color: #ff4444;
    margin: 0;
    font-size: 22px;
    font-weight: 700;
  `;
  headerTitle.textContent = 'Phishing Detected';
  
  header.appendChild(headerIcon);
  header.appendChild(headerTitle);

  // Modal body
  const body = document.createElement('div');
  body.style.cssText = 'margin-bottom: 24px; text-align: left;';
  
  const warning = document.createElement('p');
  warning.style.cssText = `
    color: #333;
    font-size: 14px;
    line-height: 1.6;
    margin-bottom: 12px;
  `;
  warning.innerHTML = `
    <strong>⚠️ Warning:</strong> This website appears to be a phishing attempt. 
    Submitting your personal information could compromise your security and lead to identity theft.
  `;
  
  const confidence = document.createElement('p');
  confidence.style.cssText = `
    color: #666;
    font-size: 13px;
    margin-bottom: 12px;
    padding: 12px;
    background: #f5f5f5;
    border-radius: 6px;
    border-left: 4px solid #ff4444;
  `;
  confidence.innerHTML = `
    <strong>Detection Confidence:</strong> ${(result.confidence * 100).toFixed(1)}%<br>
    <strong>Risk Score:</strong> ${(result.riskScore || 0).toFixed(1)}/100
  `;
  
  const recommendation = document.createElement('p');
  recommendation.style.cssText = `
    color: #333;
    font-size: 13px;
    line-height: 1.6;
  `;
  recommendation.innerHTML = `
    <strong>Recommended Actions:</strong><br>
    • Go back to the legitimate website<br>
    • Report this phishing attempt<br>
    • Do not enter any personal information
  `;
  
  body.appendChild(warning);
  body.appendChild(confidence);
  body.appendChild(recommendation);

  // Modal footer with buttons
  const footer = document.createElement('div');
  footer.style.cssText = `
    display: flex;
    gap: 12px;
    justify-content: center;
  `;

  const goBackBtn = document.createElement('button');
  goBackBtn.textContent = '← Go Back (Recommended)';
  goBackBtn.style.cssText = `
    background: #4CAF50;
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: 600;
    font-size: 13px;
    flex: 1;
    transition: all 0.2s ease;
  `;
  goBackBtn.onmouseover = () => {
    goBackBtn.style.background = '#45a049';
    goBackBtn.style.transform = 'translateY(-2px)';
  };
  goBackBtn.onmouseout = () => {
    goBackBtn.style.background = '#4CAF50';
    goBackBtn.style.transform = 'translateY(0)';
  };
  goBackBtn.onclick = () => {
    overlay.remove();
    window.history.back();
  };

  const reportBtn = document.createElement('button');
  reportBtn.textContent = '📋 Report Phishing';
  reportBtn.style.cssText = `
    background: #ff9800;
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: 600;
    font-size: 13px;
    flex: 1;
    transition: all 0.2s ease;
  `;
  reportBtn.onmouseover = () => {
    reportBtn.style.background = '#f57c00';
    reportBtn.style.transform = 'translateY(-2px)';
  };
  reportBtn.onmouseout = () => {
    reportBtn.style.background = '#ff9800';
    reportBtn.style.transform = 'translateY(0)';
  };
  reportBtn.onclick = () => {
    reportPhishing(result, overlay);
    overlay.remove();
  };

  const proceedBtn = document.createElement('button');
  proceedBtn.textContent = 'Proceed Anyway';
  proceedBtn.style.cssText = `
    background: #f0f0f0;
    color: #333;
    border: 1px solid #ddd;
    padding: 12px 24px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: 600;
    font-size: 13px;
    flex: 1;
    transition: all 0.2s ease;
  `;
  proceedBtn.onmouseover = () => {
    proceedBtn.style.background = '#e0e0e0';
  };
  proceedBtn.onmouseout = () => {
    proceedBtn.style.background = '#f0f0f0';
  };
  proceedBtn.onclick = () => {
    overlay.remove();
  };

  footer.appendChild(goBackBtn);
  footer.appendChild(reportBtn);
  footer.appendChild(proceedBtn);

  // Assemble modal
  modal.appendChild(header);
  modal.appendChild(body);
  modal.appendChild(footer);
  overlay.appendChild(modal);
  document.body.appendChild(overlay);

  console.log('[Phishing Detection] Form submission blocked with modal');
}

/**
 * Intercept form submissions and block if phishing detected
 */
function interceptFormSubmissions() {
  document.addEventListener('submit', (event) => {
    const form = event.target;
    const formAction = form.action || window.location.href;

    // Analyze form submission URL
    chrome.runtime.sendMessage(
      { action: 'analyzeURL', url: formAction },
      (response) => {
        if (response && response.success && response.data) {
          if (response.data.verdict === 'PHISHING') {
            event.preventDefault();
            blockFormSubmission(response.data);
            console.log('[Phishing Detection] Form submission blocked');
          }
        }
      }
    );
  }, true);
}

/**
 * Report phishing URL to backend
 */
function reportPhishing(result, sourceElement) {
  chrome.runtime.sendMessage(
    {
      action: 'reportPhishing',
      url: result.url || window.location.href,
      details: {
        type: 'phishing',
        description: 'User reported phishing from extension alert',
        confidence: result.confidence,
        riskScore: result.riskScore
      }
    },
    (response) => {
      if (response && response.success) {
        // Show success notification
        showNotification('✓ Thank you for reporting this phishing attempt. We will investigate it.', 'success');
        console.log('[Phishing Detection] Phishing report submitted');
      } else {
        showNotification('✗ Failed to submit report. Please try again.', 'error');
        console.error('[Phishing Detection] Failed to submit phishing report');
      }
    }
  );
}

/**
 * Show temporary notification
 */
function showNotification(message, type = 'info') {
  const notification = document.createElement('div');
  notification.style.cssText = `
    position: fixed;
    bottom: 20px;
    right: 20px;
    background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#ff4444' : '#667eea'};
    color: white;
    padding: 16px 20px;
    border-radius: 6px;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 13px;
    z-index: 2147483646;
    box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    animation: slideInUp 0.3s ease-out;
  `;
  
  notification.textContent = message;
  document.body.appendChild(notification);

  // Auto-remove after 4 seconds
  setTimeout(() => {
    notification.style.animation = 'slideOutDown 0.3s ease-out forwards';
    setTimeout(() => notification.remove(), 300);
  }, 4000);
}

/**
 * Highlight suspicious links with visual indicators
 */
function highlightSuspiciousLinks() {
  const links = document.querySelectorAll('a[href]');
  let linksToCheck = [];

  links.forEach(link => {
    const href = link.getAttribute('href');
    if (href && href.startsWith('http')) {
      linksToCheck.push({ link, href });
    }
  });

  // Batch check links to avoid too many concurrent requests
  linksToCheck.forEach(({ link, href }, index) => {
    // Stagger requests to avoid overwhelming the background script
    setTimeout(() => {
      chrome.runtime.sendMessage(
        { action: 'analyzeURL', url: href },
        (response) => {
          if (response && response.success && response.data) {
            if (response.data.verdict === 'PHISHING') {
              // Apply phishing styling
              link.classList.add(LINK_INDICATOR_CLASS);
              link.style.backgroundColor = '#ffcccc';
              link.style.borderBottom = '2px solid #ff4444';
              link.style.borderRadius = '2px';
              link.style.padding = '2px 4px';
              link.title = `🚨 Phishing Risk: ${(response.data.confidence * 100).toFixed(1)}%`;
              console.log(`[Phishing Detection] Suspicious link highlighted: ${href}`);
            } else if (response.data.verdict === 'SUSPICIOUS') {
              // Apply suspicious styling
              link.style.backgroundColor = '#fff3cd';
              link.style.borderBottom = '2px solid #ff9800';
              link.style.borderRadius = '2px';
              link.style.padding = '2px 4px';
              link.title = `⚠️ Suspicious: ${(response.data.confidence * 100).toFixed(1)}%`;
            }
          }
        }
      );
    }, index * 100); // Stagger by 100ms
  });
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializeContentScript);
} else {
  initializeContentScript();
}
