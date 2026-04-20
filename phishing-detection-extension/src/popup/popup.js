/**
 * Popup Script - Enhanced Feedback Collection
 * Handles popup UI interactions and comprehensive user feedback collection
 * 
 * Features:
 * - Feedback modal with verdict options (correct, false positive, false negative)
 * - Confidence slider (0-100%)
 * - Optional reason text field
 * - Feedback validation before submission
 * - Duplicate feedback prevention per scan
 * - Success/error notifications
 * - Feedback metadata tracking (timestamp, user, confidence)
 * - Feedback accuracy tracking over time
 */

let currentTab = null;
let currentAnalysisResult = null;
let feedbackInProgress = false;
let isOnline = navigator.onLine;
let offlineMode = false;

// Feedback tracking for duplicate prevention
const feedbackTracker = {
  submittedScans: new Set(),
  feedbackHistory: []
};

/**
 * Initialize popup on load
 */
document.addEventListener('DOMContentLoaded', () => {
  initializePopup();
  setupEventListeners();
  loadSettings();
  updateCacheStatus();
  loadFeedbackHistory();
  setupNetworkListener();
  updateNetworkStatus();
});

/**
 * Initialize popup with current tab info
 */
async function initializePopup() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  currentTab = tab;
  
  // Display current URL
  const urlDisplay = document.getElementById('current-url');
  urlDisplay.textContent = tab.url;
  
  // Check connection status
  updateConnectionStatus();
  
  // Auto-scan if enabled
  const autoScan = await getSetting('autoScan', true);
  if (autoScan) {
    scanCurrentPage();
  }
}

/**
 * Update connection status indicator
 */
function updateConnectionStatus() {
  const statusElement = document.getElementById('connection-status');
  
  // Check if online
  if (navigator.onLine) {
    statusElement.textContent = 'Connected';
    statusElement.classList.remove('offline');
  } else {
    statusElement.textContent = 'Offline';
    statusElement.classList.add('offline');
  }
}

// Listen for online/offline events
window.addEventListener('online', updateConnectionStatus);
window.addEventListener('offline', updateConnectionStatus);

/**
 * Setup event listeners
 */
function setupEventListeners() {
  // Scan button
  document.getElementById('scan-btn').addEventListener('click', scanCurrentPage);
  
  // Report button
  document.getElementById('report-btn').addEventListener('click', openReportDialog);
  
  // Feedback button
  document.getElementById('feedback-btn').addEventListener('click', openFeedbackModal);
  
  // Settings checkboxes
  document.getElementById('auto-scan').addEventListener('change', (e) => {
    setSetting('autoScan', e.target.checked);
  });
  
  document.getElementById('show-alerts').addEventListener('change', (e) => {
    setSetting('showAlerts', e.target.checked);
  });
  
  document.getElementById('offline-mode').addEventListener('change', (e) => {
    offlineMode = e.target.checked;
    setSetting('offlineMode', e.target.checked);
    
    // Notify background script of offline mode change
    chrome.runtime.sendMessage({
      action: 'setOfflineMode',
      enabled: e.target.checked
    }, (response) => {
      if (response && response.success) {
        updateNetworkStatus();
        showNotification(
          e.target.checked ? 'Offline mode enabled' : 'Offline mode disabled',
          'info'
        );
      }
    });
  });
  
  // Clear cache button
  document.getElementById('clear-cache-btn').addEventListener('click', clearCache);
  
  // Modal close button
  document.querySelector('.close').addEventListener('click', closeFeedbackModal);
  
  // Modal close button (new close button)
  document.querySelector('.modal-close').addEventListener('click', closeFeedbackModal);
  
  // Cancel button in form
  document.getElementById('feedback-cancel').addEventListener('click', closeFeedbackModal);
  
  // Feedback form
  document.getElementById('feedback-form').addEventListener('submit', submitFeedback);
  
  // Confidence slider with real-time update
  document.getElementById('feedback-confidence').addEventListener('input', (e) => {
    updateConfidenceDisplay(e.target.value);
  });
  
  // Character count for textarea
  document.getElementById('feedback-reason').addEventListener('input', (e) => {
    const charCount = e.target.value.length;
    document.getElementById('char-count').textContent = charCount;
  });
  
  // Verdict selection change handler
  document.getElementById('feedback-verdict').addEventListener('change', (e) => {
    updateVerdictDescription(e.target.value);
  });
  
  // Footer links
  document.getElementById('settings-link').addEventListener('click', (e) => {
    e.preventDefault();
    chrome.runtime.openOptionsPage();
  });
  
  document.getElementById('help-link').addEventListener('click', (e) => {
    e.preventDefault();
    chrome.tabs.create({ url: 'https://example.com/help' });
  });
}

/**
 * Scan current page with loading state
 */
function scanCurrentPage() {
  const url = currentTab.url;
  const scanBtn = document.getElementById('scan-btn');
  const scanLoading = document.getElementById('scan-loading');
  
  // Show loading state
  scanBtn.style.display = 'none';
  scanLoading.style.display = 'flex';
  
  chrome.runtime.sendMessage(
    { action: 'analyzeURL', url: url },
    (response) => {
      // Hide loading state
      scanBtn.style.display = 'flex';
      scanLoading.style.display = 'none';
      
      if (response.success) {
        currentAnalysisResult = response.data;
        displayResult(response.data);
        checkFeedbackStatus(response.data.scanId);
        showNotification('Analysis complete', 'success');
      } else {
        displayError(response.error);
        showNotification('Analysis failed: ' + response.error, 'error');
      }
    }
  );
}

/**
 * Display analysis result with enhanced formatting
 */
function displayResult(result) {
  const resultSection = document.getElementById('result-section');
  const resultContent = document.getElementById('result-content');
  
  let verdictClass = 'verdict-legitimate';
  let verdictIcon = '✓';
  if (result.verdict === 'PHISHING') {
    verdictClass = 'verdict-phishing';
    verdictIcon = '⚠️';
  } else if (result.verdict === 'SUSPICIOUS') {
    verdictClass = 'verdict-suspicious';
    verdictIcon = '⚡';
  }
  
  // Calculate confidence bar width
  const confidencePercent = Math.round(result.confidence * 100);
  
  // Add offline mode warnings if applicable
  const offlineModeWarning = result.offlineMode ? `
    <div class="result-item" style="background: #fff3e0; padding: 8px; border-radius: 4px; border-left: 3px solid #e65100; margin-bottom: 10px;">
      <strong style="color: #e65100;">⚠️ Offline Mode:</strong> <span style="color: #e65100;">Using cached data only</span>
    </div>
  ` : '';
  
  const fallbackWarning = result.fallbackUsed ? `
    <div class="result-item" style="background: #ffebee; padding: 8px; border-radius: 4px; border-left: 3px solid #c62828; margin-bottom: 10px;">
      <strong style="color: #c62828;">🔴 Offline:</strong> <span style="color: #c62828;">Using cached data - network unavailable</span>
    </div>
  ` : '';
  
  const html = `
    ${offlineModeWarning}
    ${fallbackWarning}
    <div class="result-item">
      <strong>Verdict:</strong>
      <span class="${verdictClass}">${verdictIcon} ${result.verdict}</span>
    </div>
    <div class="result-item">
      <strong>Confidence:</strong>
      <div class="result-confidence">
        <div class="confidence-bar">
          <div class="confidence-fill" style="width: ${confidencePercent}%"></div>
        </div>
        <span>${confidencePercent}%</span>
      </div>
    </div>
    <div class="result-item">
      <strong>Risk Score:</strong>
      <span>${result.riskScore.toFixed(1)}/100</span>
    </div>
    ${result.analysisTimeMs ? `
    <div class="result-item">
      <strong>Analysis Time:</strong>
      <span>${result.analysisTimeMs}ms</span>
    </div>
    ` : ''}
    ${result.threatIntelMatches && result.threatIntelMatches.length > 0 ? `
    <div class="result-item">
      <strong>Threat Matches:</strong>
      <span>${result.threatIntelMatches.length}</span>
    </div>
    ` : ''}
  `;
  
  resultContent.innerHTML = html;
  resultSection.style.display = 'block';
}

/**
 * Display error message
 */
function displayError(error) {
  const resultSection = document.getElementById('result-section');
  const resultContent = document.getElementById('result-content');
  
  resultContent.innerHTML = `
    <div class="result-item" style="color: #ff9800;">
      <strong>Error:</strong> ${error}
    </div>
  `;
  
  resultSection.style.display = 'block';
}

/**
 * Open report dialog
 */
function openReportDialog() {
  if (!currentTab) return;
  
  const confirmed = confirm(
    'Report this page as phishing?\n\n' +
    'URL: ' + currentTab.url
  );
  
  if (confirmed) {
    chrome.runtime.sendMessage(
      {
        action: 'reportPhishing',
        url: currentTab.url,
        details: {
          type: 'phishing',
          description: 'User reported from popup'
        }
      },
      (response) => {
        if (response.success) {
          showNotification('Thank you for reporting this phishing attempt!', 'success');
        } else {
          showNotification('Failed to submit report: ' + response.error, 'error');
        }
      }
    );
  }
}

/**
 * Open feedback modal with validation
 */
function openFeedbackModal() {
  if (!currentAnalysisResult) {
    showNotification('Please scan the page first', 'warning');
    return;
  }
  
  // Check if feedback already submitted for this scan
  if (hasFeedbackForScan(currentAnalysisResult.scanId)) {
    showNotification('Feedback already submitted for this scan', 'info');
    return;
  }
  
  // Reset form
  resetFeedbackForm();
  
  // Show modal
  document.getElementById('feedback-modal').style.display = 'flex';
}

/**
 * Close feedback modal
 */
function closeFeedbackModal() {
  document.getElementById('feedback-modal').style.display = 'none';
}

/**
 * Update confidence display value
 */
function updateConfidenceDisplay(value) {
  document.getElementById('confidence-value').textContent = value + '%';
}

/**
 * Update verdict description based on selection
 */
function updateVerdictDescription(verdict) {
  const descriptions = {
    'correct': 'The system verdict was accurate',
    'false_positive': 'The system incorrectly flagged a legitimate site',
    'false_negative': 'The system missed a phishing attempt'
  };
  
  // Could add a description element if needed
  console.log('Verdict selected:', verdict, descriptions[verdict]);
}

/**
 * Validate feedback data before submission
 */
function validateFeedback(verdict, confidence, reason) {
  const errors = [];
  
  // Validate verdict
  if (!verdict || !['correct', 'false_positive', 'false_negative'].includes(verdict)) {
    errors.push('Please select a verdict');
  }
  
  // Validate confidence
  const confValue = parseInt(confidence);
  if (isNaN(confValue) || confValue < 0 || confValue > 100) {
    errors.push('Confidence must be between 0 and 100');
  }
  
  // Validate reason if provided
  if (reason && reason.trim().length > 500) {
    errors.push('Reason must be 500 characters or less');
  }
  
  return {
    isValid: errors.length === 0,
    errors: errors
  };
}

/**
 * Submit feedback with comprehensive validation and tracking
 */
function submitFeedback(e) {
  e.preventDefault();
  
  if (!currentAnalysisResult || feedbackInProgress) return;
  
  // Get form values
  const verdict = document.getElementById('feedback-verdict').value;
  const confidence = parseInt(document.getElementById('feedback-confidence').value);
  const reason = document.getElementById('feedback-reason').value.trim();
  
  // Validate feedback
  const validation = validateFeedback(verdict, confidence, reason);
  if (!validation.isValid) {
    showNotification(validation.errors.join(', '), 'error');
    return;
  }
  
  // Check for duplicate feedback
  if (hasFeedbackForScan(currentAnalysisResult.scanId)) {
    showNotification('Feedback already submitted for this scan', 'warning');
    closeFeedbackModal();
    return;
  }
  
  feedbackInProgress = true;
  
  // Prepare feedback data with metadata
  const feedbackData = {
    scanId: currentAnalysisResult.scanId,
    userVerdict: verdict,
    confidence: confidence / 100, // Convert to 0-1 range
    reason: reason || null,
    originalVerdict: currentAnalysisResult.verdict,
    originalConfidence: currentAnalysisResult.confidence,
    timestamp: new Date().toISOString(),
    url: currentTab.url
  };
  
  // Send feedback to backend
  chrome.runtime.sendMessage(
    {
      action: 'submitFeedback',
      scanId: currentAnalysisResult.scanId,
      feedback: feedbackData
    },
    (response) => {
      feedbackInProgress = false;
      
      if (response.success) {
        // Track submitted feedback
        trackFeedback(feedbackData);
        
        // Show success notification
        showNotification('Thank you for your feedback! It helps improve our detection.', 'success');
        
        // Close modal and reset form
        closeFeedbackModal();
        document.getElementById('feedback-form').reset();
        updateConfidenceDisplay(50);
        
        // Update feedback button state
        updateFeedbackButtonState();
      } else {
        showNotification('Failed to submit feedback: ' + response.error, 'error');
      }
    }
  );
}

/**
 * Check if feedback already exists for this scan
 */
function hasFeedbackForScan(scanId) {
  return feedbackTracker.submittedScans.has(scanId);
}

/**
 * Track submitted feedback for duplicate prevention
 */
function trackFeedback(feedbackData) {
  feedbackTracker.submittedScans.add(feedbackData.scanId);
  feedbackTracker.feedbackHistory.push(feedbackData);
  
  // Persist to storage
  chrome.storage.local.get(['feedbackHistory'], (result) => {
    const history = result.feedbackHistory || [];
    history.push(feedbackData);
    
    // Keep only last 100 feedback entries
    if (history.length > 100) {
      history.shift();
    }
    
    chrome.storage.local.set({ feedbackHistory: history });
  });
}

/**
 * Load feedback history from storage
 */
function loadFeedbackHistory() {
  chrome.storage.local.get(['feedbackHistory'], (result) => {
    const history = result.feedbackHistory || [];
    feedbackTracker.feedbackHistory = history;
    
    // Populate submitted scans set
    history.forEach(feedback => {
      feedbackTracker.submittedScans.add(feedback.scanId);
    });
  });
}

/**
 * Check feedback status for current scan
 */
function checkFeedbackStatus(scanId) {
  if (hasFeedbackForScan(scanId)) {
    document.getElementById('feedback-btn').disabled = true;
    document.getElementById('feedback-btn').textContent = 'Feedback Submitted';
    document.getElementById('feedback-btn').style.opacity = '0.6';
  } else {
    document.getElementById('feedback-btn').disabled = false;
    document.getElementById('feedback-btn').textContent = 'Send Feedback';
    document.getElementById('feedback-btn').style.opacity = '1';
  }
}

/**
 * Update feedback button state
 */
function updateFeedbackButtonState() {
  if (currentAnalysisResult) {
    checkFeedbackStatus(currentAnalysisResult.scanId);
  }
}

/**
 * Reset feedback form to initial state
 */
function resetFeedbackForm() {
  document.getElementById('feedback-form').reset();
  document.getElementById('feedback-verdict').value = '';
  document.getElementById('feedback-confidence').value = 50;
  document.getElementById('feedback-reason').value = '';
  updateConfidenceDisplay(50);
}

/**
 * Show notification to user with improved styling
 */
function showNotification(message, type = 'info') {
  const container = document.getElementById('notification-container');
  
  // Create notification element
  const notification = document.createElement('div');
  notification.className = `notification notification-${type}`;
  notification.textContent = message;
  
  container.appendChild(notification);
  
  // Make clickable to dismiss
  notification.addEventListener('click', () => {
    dismissNotification(notification);
  });
  
  // Auto-remove after 4 seconds
  const timeout = setTimeout(() => {
    dismissNotification(notification);
  }, 4000);
  
  // Store timeout for manual dismissal
  notification.dataset.timeout = timeout;
}

/**
 * Dismiss notification with animation
 */
function dismissNotification(notification) {
  if (notification.dataset.timeout) {
    clearTimeout(parseInt(notification.dataset.timeout));
  }
  
  notification.classList.add('removing');
  setTimeout(() => {
    notification.remove();
  }, 300);
}

/**
 * Update cache status with timestamp
 */
function updateCacheStatus() {
  chrome.storage.local.get(['urlCache', 'cacheUpdated'], (result) => {
    const cache = result.urlCache || {};
    const count = Object.keys(cache).length;
    const lastUpdated = result.cacheUpdated || 'Never';
    
    document.getElementById('cache-count').textContent = count;
    
    // Format timestamp
    let updatedText = 'Never';
    if (lastUpdated !== 'Never') {
      const date = new Date(lastUpdated);
      const now = new Date();
      const diffMs = now - date;
      const diffMins = Math.floor(diffMs / 60000);
      
      if (diffMins < 1) {
        updatedText = 'Just now';
      } else if (diffMins < 60) {
        updatedText = `${diffMins}m ago`;
      } else {
        const diffHours = Math.floor(diffMins / 60);
        updatedText = `${diffHours}h ago`;
      }
    }
    
    document.getElementById('cache-updated').textContent = updatedText;
  });
}

/**
 * Clear cache with confirmation
 */
function clearCache() {
  if (confirm('Clear all cached data? This will remove all stored domain reputation data.')) {
    chrome.storage.local.set({
      urlCache: {},
      domainCache: {},
      cacheUpdated: new Date().toISOString()
    }, () => {
      showNotification('Cache cleared successfully', 'success');
      updateCacheStatus();
    });
  }
}

/**
 * Get setting from storage
 */
async function getSetting(key, defaultValue) {
  return new Promise((resolve) => {
    chrome.storage.sync.get([key], (result) => {
      resolve(result[key] !== undefined ? result[key] : defaultValue);
    });
  });
}

/**
 * Set setting in storage
 */
function setSetting(key, value) {
  chrome.storage.sync.set({ [key]: value });
}

/**
 * Load settings into UI
 */
async function loadSettings() {
  const autoScan = await getSetting('autoScan', true);
  const showAlerts = await getSetting('showAlerts', true);
  const offlineMode = await getSetting('offlineMode', false);
  
  document.getElementById('auto-scan').checked = autoScan;
  document.getElementById('show-alerts').checked = showAlerts;
  document.getElementById('offline-mode').checked = offlineMode;
}

// Close modal when clicking outside
window.addEventListener('click', (event) => {
  const modal = document.getElementById('feedback-modal');
  if (event.target === modal) {
    closeFeedbackModal();
  }
});

// Add CSS animation styles
const style = document.createElement('style');
style.textContent = `
  @keyframes slideIn {
    from {
      transform: translateX(400px);
      opacity: 0;
    }
    to {
      transform: translateX(0);
      opacity: 1;
    }
  }
  
  @keyframes slideOut {
    from {
      transform: translateX(0);
      opacity: 1;
    }
    to {
      transform: translateX(400px);
      opacity: 0;
    }
  }
`;
document.head.appendChild(style);


/**
 * Setup network connectivity listener
 */
function setupNetworkListener() {
  // Listen for online/offline events
  window.addEventListener('online', handleOnline);
  window.addEventListener('offline', handleOffline);
  
  // Listen for messages from background script
  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'networkStatusChanged') {
      isOnline = request.isOnline;
      offlineMode = request.offlineMode;
      updateNetworkStatus();
    }
  });
}

/**
 * Handle online event
 */
function handleOnline() {
  isOnline = true;
  updateNetworkStatus();
  showNotification('Network is online', 'success');
}

/**
 * Handle offline event
 */
function handleOffline() {
  isOnline = false;
  updateNetworkStatus();
  showNotification('Network is offline - using cached data', 'warning');
}

/**
 * Update network status display
 */
function updateNetworkStatus() {
  // Get network status from background script
  chrome.runtime.sendMessage(
    { action: 'getNetworkStatus' },
    (response) => {
      if (response && response.success) {
        isOnline = response.data.isOnline;
        offlineMode = response.data.offlineMode;
        
        // Update UI indicator
        updateNetworkIndicator();
      }
    }
  );
}

/**
 * Update network indicator in UI
 */
function updateNetworkIndicator() {
  const urlDisplay = document.getElementById('current-url');
  
  // Remove existing indicator if present
  const existingIndicator = urlDisplay.parentElement.querySelector('.network-indicator');
  if (existingIndicator) {
    existingIndicator.remove();
  }
  
  // Add network status indicator
  if (!isOnline || offlineMode) {
    const indicator = document.createElement('div');
    indicator.className = 'network-indicator';
    indicator.style.cssText = `
      display: flex;
      align-items: center;
      gap: 6px;
      padding: 8px;
      margin-top: 8px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 500;
      ${!isOnline ? 'background: #ffebee; color: #c62828;' : ''}
      ${offlineMode && isOnline ? 'background: #fff3e0; color: #e65100;' : ''}
    `;
    
    if (!isOnline) {
      indicator.innerHTML = '🔴 Offline - Using cached data only';
    } else if (offlineMode) {
      indicator.innerHTML = '⚠️ Offline mode enabled - Using cached data only';
    }
    
    urlDisplay.parentElement.appendChild(indicator);
  }
}
