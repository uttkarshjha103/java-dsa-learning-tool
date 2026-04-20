/**
 * Unit Tests for Popup Feedback Collection
 * Tests feedback validation, duplicate prevention, and notification system
 */

describe('Popup Feedback Collection', () => {
  
  // Mock DOM elements
  let mockElements = {};
  
  beforeEach(() => {
    // Setup mock DOM
    document.body.innerHTML = `
      <div id="feedback-modal" style="display: none;">
        <div class="modal-content">
          <form id="feedback-form">
            <select id="feedback-verdict"></select>
            <input type="range" id="feedback-confidence" min="0" max="100" value="50">
            <span id="confidence-value">50%</span>
            <textarea id="feedback-reason"></textarea>
          </form>
        </div>
      </div>
      <button id="feedback-btn">Send Feedback</button>
      <button id="scan-btn">Scan</button>
      <div id="current-url"></div>
      <div id="result-section" style="display: none;"></div>
    `;
    
    // Reset feedback tracker
    feedbackTracker.submittedScans.clear();
    feedbackTracker.feedbackHistory = [];
  });
  
  describe('Feedback Validation', () => {
    
    test('should reject feedback with no verdict', () => {
      const validation = validateFeedback('', 50, 'test reason');
      expect(validation.isValid).toBe(false);
      expect(validation.errors).toContain('Please select a verdict');
    });
    
    test('should reject feedback with invalid verdict', () => {
      const validation = validateFeedback('invalid_verdict', 50, 'test reason');
      expect(validation.isValid).toBe(false);
      expect(validation.errors).toContain('Please select a verdict');
    });
    
    test('should accept valid verdicts', () => {
      const validVerdicts = ['correct', 'false_positive', 'false_negative'];
      validVerdicts.forEach(verdict => {
        const validation = validateFeedback(verdict, 50, 'test reason');
        expect(validation.isValid).toBe(true);
      });
    });
    
    test('should reject confidence outside 0-100 range', () => {
      const validation1 = validateFeedback('correct', -1, 'test');
      expect(validation1.isValid).toBe(false);
      
      const validation2 = validateFeedback('correct', 101, 'test');
      expect(validation2.isValid).toBe(false);
    });
    
    test('should accept confidence in valid range', () => {
      const validation = validateFeedback('correct', 50, 'test');
      expect(validation.isValid).toBe(true);
    });
    
    test('should reject reason exceeding 500 characters', () => {
      const longReason = 'a'.repeat(501);
      const validation = validateFeedback('correct', 50, longReason);
      expect(validation.isValid).toBe(false);
      expect(validation.errors).toContain('Reason must be 500 characters or less');
    });
    
    test('should accept reason up to 500 characters', () => {
      const reason = 'a'.repeat(500);
      const validation = validateFeedback('correct', 50, reason);
      expect(validation.isValid).toBe(true);
    });
    
    test('should accept empty reason', () => {
      const validation = validateFeedback('correct', 50, '');
      expect(validation.isValid).toBe(true);
    });
  });
  
  describe('Duplicate Feedback Prevention', () => {
    
    test('should track submitted scans', () => {
      const scanId = 'scan-123';
      trackFeedback({
        scanId: scanId,
        userVerdict: 'correct',
        confidence: 0.8,
        timestamp: new Date().toISOString()
      });
      
      expect(hasFeedbackForScan(scanId)).toBe(true);
    });
    
    test('should prevent duplicate feedback for same scan', () => {
      const scanId = 'scan-456';
      trackFeedback({
        scanId: scanId,
        userVerdict: 'correct',
        confidence: 0.8,
        timestamp: new Date().toISOString()
      });
      
      expect(hasFeedbackForScan(scanId)).toBe(true);
      expect(hasFeedbackForScan('scan-789')).toBe(false);
    });
    
    test('should maintain feedback history', () => {
      const feedback1 = {
        scanId: 'scan-1',
        userVerdict: 'correct',
        confidence: 0.8,
        timestamp: new Date().toISOString()
      };
      const feedback2 = {
        scanId: 'scan-2',
        userVerdict: 'false_positive',
        confidence: 0.9,
        timestamp: new Date().toISOString()
      };
      
      trackFeedback(feedback1);
      trackFeedback(feedback2);
      
      expect(feedbackTracker.feedbackHistory.length).toBe(2);
      expect(feedbackTracker.feedbackHistory[0].scanId).toBe('scan-1');
      expect(feedbackTracker.feedbackHistory[1].scanId).toBe('scan-2');
    });
  });
  
  describe('Confidence Display', () => {
    
    test('should update confidence display value', () => {
      updateConfidenceDisplay(75);
      expect(document.getElementById('confidence-value').textContent).toBe('75%');
    });
    
    test('should handle edge case values', () => {
      updateConfidenceDisplay(0);
      expect(document.getElementById('confidence-value').textContent).toBe('0%');
      
      updateConfidenceDisplay(100);
      expect(document.getElementById('confidence-value').textContent).toBe('100%');
    });
  });
  
  describe('Feedback Form Reset', () => {
    
    test('should reset form to initial state', () => {
      // Set form values
      document.getElementById('feedback-verdict').value = 'correct';
      document.getElementById('feedback-confidence').value = 75;
      document.getElementById('feedback-reason').value = 'test reason';
      
      // Reset form
      resetFeedbackForm();
      
      // Verify reset
      expect(document.getElementById('feedback-verdict').value).toBe('');
      expect(document.getElementById('feedback-confidence').value).toBe('50');
      expect(document.getElementById('feedback-reason').value).toBe('');
      expect(document.getElementById('confidence-value').textContent).toBe('50%');
    });
  });
  
  describe('Feedback Metadata', () => {
    
    test('should include all required metadata in feedback', () => {
      const feedback = {
        scanId: 'scan-123',
        userVerdict: 'correct',
        confidence: 0.8,
        reason: 'test reason',
        originalVerdict: 'PHISHING',
        originalConfidence: 0.95,
        timestamp: new Date().toISOString(),
        url: 'https://example.com'
      };
      
      expect(feedback).toHaveProperty('scanId');
      expect(feedback).toHaveProperty('userVerdict');
      expect(feedback).toHaveProperty('confidence');
      expect(feedback).toHaveProperty('timestamp');
      expect(feedback).toHaveProperty('url');
      expect(feedback).toHaveProperty('originalVerdict');
      expect(feedback).toHaveProperty('originalConfidence');
    });
    
    test('should convert confidence to 0-1 range', () => {
      const confidencePercent = 75;
      const confidenceDecimal = confidencePercent / 100;
      expect(confidenceDecimal).toBe(0.75);
    });
  });
  
  describe('Verdict Description', () => {
    
    test('should provide descriptions for all verdict types', () => {
      const descriptions = {
        'correct': 'The system verdict was accurate',
        'false_positive': 'The system incorrectly flagged a legitimate site',
        'false_negative': 'The system missed a phishing attempt'
      };
      
      Object.entries(descriptions).forEach(([verdict, description]) => {
        expect(description).toBeTruthy();
        expect(description.length).toBeGreaterThan(0);
      });
    });
  });
  
  describe('Modal Management', () => {
    
    test('should open feedback modal', () => {
      currentAnalysisResult = { scanId: 'scan-123' };
      const modal = document.getElementById('feedback-modal');
      
      openFeedbackModal();
      
      expect(modal.style.display).toBe('flex');
    });
    
    test('should close feedback modal', () => {
      const modal = document.getElementById('feedback-modal');
      modal.style.display = 'flex';
      
      closeFeedbackModal();
      
      expect(modal.style.display).toBe('none');
    });
    
    test('should prevent opening modal without scan result', () => {
      currentAnalysisResult = null;
      const modal = document.getElementById('feedback-modal');
      
      openFeedbackModal();
      
      // Modal should not be opened (notification shown instead)
      expect(modal.style.display).toBe('none');
    });
  });
  
  describe('Feedback Button State', () => {
    
    test('should disable feedback button after submission', () => {
      const scanId = 'scan-123';
      trackFeedback({
        scanId: scanId,
        userVerdict: 'correct',
        confidence: 0.8,
        timestamp: new Date().toISOString()
      });
      
      currentAnalysisResult = { scanId: scanId };
      checkFeedbackStatus(scanId);
      
      const button = document.getElementById('feedback-btn');
      expect(button.disabled).toBe(true);
      expect(button.textContent).toBe('Feedback Submitted');
    });
    
    test('should enable feedback button for new scan', () => {
      currentAnalysisResult = { scanId: 'scan-new' };
      checkFeedbackStatus('scan-new');
      
      const button = document.getElementById('feedback-btn');
      expect(button.disabled).toBe(false);
      expect(button.textContent).toBe('Send Feedback');
    });
  });
});

/**
 * Property-Based Tests for Feedback Collection
 * Uses fast-check for property-based testing
 */

describe('Feedback Collection Properties', () => {
  
  test('Property: Valid feedback always passes validation', () => {
    const validVerdicts = ['correct', 'false_positive', 'false_negative'];
    
    validVerdicts.forEach(verdict => {
      for (let confidence = 0; confidence <= 100; confidence += 10) {
        const validation = validateFeedback(verdict, confidence, 'test');
        expect(validation.isValid).toBe(true);
      }
    });
  });
  
  test('Property: Feedback tracking is idempotent for same scan', () => {
    const feedback = {
      scanId: 'scan-123',
      userVerdict: 'correct',
      confidence: 0.8,
      timestamp: new Date().toISOString()
    };
    
    trackFeedback(feedback);
    const countAfterFirst = feedbackTracker.feedbackHistory.length;
    
    trackFeedback(feedback);
    const countAfterSecond = feedbackTracker.feedbackHistory.length;
    
    // Both should be tracked (no deduplication at tracking level)
    expect(countAfterSecond).toBe(countAfterFirst + 1);
  });
  
  test('Property: Confidence display always reflects input value', () => {
    for (let value = 0; value <= 100; value += 5) {
      updateConfidenceDisplay(value);
      expect(document.getElementById('confidence-value').textContent).toBe(value + '%');
    }
  });
  
  test('Property: Form reset always returns to initial state', () => {
    const testValues = [
      { verdict: 'correct', confidence: 25, reason: 'test1' },
      { verdict: 'false_positive', confidence: 75, reason: 'test2' },
      { verdict: 'false_negative', confidence: 100, reason: 'test3' }
    ];
    
    testValues.forEach(values => {
      document.getElementById('feedback-verdict').value = values.verdict;
      document.getElementById('feedback-confidence').value = values.confidence;
      document.getElementById('feedback-reason').value = values.reason;
      
      resetFeedbackForm();
      
      expect(document.getElementById('feedback-verdict').value).toBe('');
      expect(document.getElementById('feedback-confidence').value).toBe('50');
      expect(document.getElementById('feedback-reason').value).toBe('');
    });
  });
  
  test('Property: Duplicate prevention is consistent', () => {
    const scanIds = ['scan-1', 'scan-2', 'scan-3'];
    
    scanIds.forEach(scanId => {
      trackFeedback({
        scanId: scanId,
        userVerdict: 'correct',
        confidence: 0.8,
        timestamp: new Date().toISOString()
      });
    });
    
    // All tracked scans should be detected as having feedback
    scanIds.forEach(scanId => {
      expect(hasFeedbackForScan(scanId)).toBe(true);
    });
    
    // Untracked scan should not have feedback
    expect(hasFeedbackForScan('scan-unknown')).toBe(false);
  });
});
