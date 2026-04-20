/**
 * API Client Utility
 * Handles communication with backend API
 */

class APIClient {
  constructor(baseUrl, timeout = 5000) {
    this.baseUrl = baseUrl;
    this.timeout = timeout;
    this.retryAttempts = 3;
    this.retryDelay = 1000;
  }

  /**
   * Make API request with retry logic
   */
  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const config = {
      method: options.method || 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      timeout: this.timeout
    };

    if (options.body) {
      config.body = JSON.stringify(options.body);
    }

    let lastError;
    for (let attempt = 0; attempt < this.retryAttempts; attempt++) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), this.timeout);

        const response = await fetch(url, {
          ...config,
          signal: controller.signal
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        return await response.json();
      } catch (error) {
        lastError = error;
        
        if (attempt < this.retryAttempts - 1) {
          await this.delay(this.retryDelay * Math.pow(2, attempt));
        }
      }
    }

    throw lastError;
  }

  /**
   * Analyze URL
   */
  async analyzeURL(url, context = {}) {
    return this.request('/analyze/url', {
      method: 'POST',
      body: { url, context }
    });
  }

  /**
   * Analyze email
   */
  async analyzeEmail(email) {
    return this.request('/analyze/email', {
      method: 'POST',
      body: email
    });
  }

  /**
   * Analyze SMS
   */
  async analyzeSMS(sms) {
    return this.request('/analyze/sms', {
      method: 'POST',
      body: sms
    });
  }

  /**
   * Get domain reputation
   */
  async getReputation(domain) {
    return this.request(`/reputation/${encodeURIComponent(domain)}`);
  }

  /**
   * Submit feedback
   */
  async submitFeedback(scanId, feedback) {
    return this.request('/feedback', {
      method: 'POST',
      body: { scanId, ...feedback }
    });
  }

  /**
   * Report phishing
   */
  async reportPhishing(url, details) {
    return this.request('/report', {
      method: 'POST',
      body: { url, ...details }
    });
  }

  /**
   * Health check
   */
  async healthCheck() {
    return this.request('/health');
  }

  /**
   * Set authorization header
   */
  setAuthToken(token) {
    this.authToken = token;
  }

  /**
   * Delay helper for retry logic
   */
  delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}

// Export
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { APIClient };
}
