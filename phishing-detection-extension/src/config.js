/**
 * Extension Configuration
 * Centralized configuration for the phishing detection extension
 */

const CONFIG = {
  // API Configuration
  api: {
    baseUrl: process.env.API_BASE_URL || 'http://localhost:8000/api/v1',
    timeout: 5000,
    retryAttempts: 3,
    retryDelay: 1000
  },

  // Cache Configuration
  cache: {
    duration: 24 * 60 * 60 * 1000, // 24 hours
    cleanupInterval: 6 * 60 * 60 * 1000, // 6 hours
    maxSize: 1000 // Maximum cached items
  },

  // Detection Thresholds
  detection: {
    phishingThreshold: 0.6, // Confidence threshold for phishing verdict
    suspiciousThreshold: 0.4, // Confidence threshold for suspicious verdict
    minConfidence: 0.3 // Minimum confidence to display alert
  },

  // UI Configuration
  ui: {
    alertDuration: 10000, // Alert display duration (ms)
    animationDuration: 300, // Animation duration (ms)
    zIndex: 2147483647 // Maximum z-index for overlays
  },

  // Feature Flags
  features: {
    autoScan: true,
    showAlerts: true,
    offlineMode: false,
    highlightLinks: true,
    blockFormSubmission: true,
    collectFeedback: true
  },

  // Logging Configuration
  logging: {
    enabled: true,
    level: 'info', // 'debug', 'info', 'warn', 'error'
    maxLogs: 100
  },

  // Endpoints
  endpoints: {
    analyzeUrl: '/analyze/url',
    analyzeEmail: '/analyze/email',
    analyzeSms: '/analyze/sms',
    getReputation: '/reputation/{domain}',
    submitFeedback: '/feedback',
    reportPhishing: '/report',
    healthCheck: '/health'
  }
};

/**
 * Get configuration value
 */
function getConfig(path, defaultValue) {
  const keys = path.split('.');
  let value = CONFIG;
  
  for (const key of keys) {
    if (value && typeof value === 'object' && key in value) {
      value = value[key];
    } else {
      return defaultValue;
    }
  }
  
  return value;
}

/**
 * Set configuration value
 */
function setConfig(path, value) {
  const keys = path.split('.');
  const lastKey = keys.pop();
  let obj = CONFIG;
  
  for (const key of keys) {
    if (!(key in obj)) {
      obj[key] = {};
    }
    obj = obj[key];
  }
  
  obj[lastKey] = value;
}

// Export for use in extension
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { CONFIG, getConfig, setConfig };
}
