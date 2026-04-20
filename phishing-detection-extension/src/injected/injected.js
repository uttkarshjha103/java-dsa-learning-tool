/**
 * Injected Script
 * Runs in the page context to intercept form submissions and sensitive data
 */

(function() {
  'use strict';

  /**
   * Monitor form submissions
   */
  function monitorFormSubmissions() {
    document.addEventListener('submit', (event) => {
      const form = event.target;
      const formData = new FormData(form);
      
      // Check for sensitive fields
      const sensitiveFields = ['password', 'credit_card', 'ssn', 'pin', 'cvv'];
      let hasSensitiveData = false;
      
      for (const [key] of formData) {
        if (sensitiveFields.some(field => key.toLowerCase().includes(field))) {
          hasSensitiveData = true;
          break;
        }
      }
      
      if (hasSensitiveData) {
        // Notify content script about sensitive form submission
        window.postMessage({
          type: 'SENSITIVE_FORM_SUBMISSION',
          url: form.action || window.location.href,
          timestamp: Date.now()
        }, '*');
      }
    }, true);
  }

  /**
   * Monitor password field focus
   */
  function monitorPasswordFields() {
    document.addEventListener('focus', (event) => {
      if (event.target.type === 'password') {
        // Notify about password field interaction
        window.postMessage({
          type: 'PASSWORD_FIELD_FOCUS',
          url: window.location.href,
          timestamp: Date.now()
        }, '*');
      }
    }, true);
  }

  /**
   * Monitor clipboard access attempts
   */
  function monitorClipboardAccess() {
    const originalRead = navigator.clipboard.readText;
    navigator.clipboard.readText = function() {
      window.postMessage({
        type: 'CLIPBOARD_ACCESS',
        url: window.location.href,
        timestamp: Date.now()
      }, '*');
      return originalRead.apply(this, arguments);
    };
  }

  /**
   * Detect login forms
   */
  function detectLoginForms() {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
      const hasPasswordField = form.querySelector('input[type="password"]');
      const hasEmailField = form.querySelector('input[type="email"], input[name*="email"], input[name*="user"]');
      
      if (hasPasswordField && hasEmailField) {
        // Mark as login form
        form.setAttribute('data-login-form', 'true');
        
        // Notify content script
        window.postMessage({
          type: 'LOGIN_FORM_DETECTED',
          url: window.location.href,
          formAction: form.action,
          timestamp: Date.now()
        }, '*');
      }
    });
  }

  /**
   * Listen for messages from content script
   */
  window.addEventListener('message', (event) => {
    if (event.source !== window) return;
    
    if (event.data.type === 'CHECK_LOGIN_FORMS') {
      detectLoginForms();
    }
  });

  /**
   * Initialize injected script
   */
  function initialize() {
    monitorFormSubmissions();
    monitorPasswordFields();
    monitorClipboardAccess();
    detectLoginForms();
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize);
  } else {
    initialize();
  }
})();
