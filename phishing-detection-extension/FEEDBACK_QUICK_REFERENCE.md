# Feedback Collection - Quick Reference

## Key Functions

### User-Facing Functions

| Function | Purpose | Location |
|----------|---------|----------|
| `openFeedbackModal()` | Opens feedback modal | popup.js:223 |
| `closeFeedbackModal()` | Closes feedback modal | popup.js:245 |
| `submitFeedback(e)` | Submits feedback to backend | popup.js:301 |
| `showNotification()` | Displays notification | popup.js:451 |

### Validation Functions

| Function | Purpose | Location |
|----------|---------|----------|
| `validateFeedback()` | Validates all feedback fields | popup.js:273 |
| `updateConfidenceDisplay()` | Updates confidence slider display | popup.js:252 |
| `updateVerdictDescription()` | Updates verdict description | popup.js:259 |

### Tracking Functions

| Function | Purpose | Location |
|----------|---------|----------|
| `trackFeedback()` | Tracks submitted feedback | popup.js:380 |
| `hasFeedbackForScan()` | Checks for duplicate feedback | popup.js:373 |
| `loadFeedbackHistory()` | Loads feedback from storage | popup.js:401 |
| `checkFeedbackStatus()` | Updates button state | popup.js:416 |

### Utility Functions

| Function | Purpose | Location |
|----------|---------|----------|
| `resetFeedbackForm()` | Resets form to initial state | popup.js:440 |
| `updateFeedbackButtonState()` | Updates feedback button | popup.js:431 |

## Data Structures

### Feedback Tracker
```javascript
const feedbackTracker = {
  submittedScans: new Set(),      // O(1) lookup for duplicates
  feedbackHistory: []              // Array of feedback objects
};
```

### Feedback Data
```javascript
{
  scanId: string,                  // Unique scan identifier
  userVerdict: string,             // 'correct' | 'false_positive' | 'false_negative'
  confidence: number,              // 0-1 decimal range
  reason: string | null,           // Optional explanation
  originalVerdict: string,         // System's original verdict
  originalConfidence: number,      // System's original confidence
  timestamp: string,               // ISO 8601 timestamp
  url: string                      // URL that was analyzed
}
```

## Validation Rules

| Field | Rule | Error Message |
|-------|------|---------------|
| verdict | Must be 'correct', 'false_positive', or 'false_negative' | "Please select a verdict" |
| confidence | Must be integer 0-100 | "Confidence must be between 0 and 100" |
| reason | Must be ≤ 500 characters | "Reason must be 500 characters or less" |

## Notification Types

| Type | Color | Use Case |
|------|-------|----------|
| success | Green | Feedback submitted successfully |
| error | Red | Submission failed |
| warning | Orange | Duplicate feedback or missing data |
| info | Blue | General information |

## API Integration

### Endpoint
```
POST /api/v1/feedback
Authorization: Bearer {token}
Content-Type: application/json
```

### Request Body
```json
{
  "scanId": "uuid-string",
  "userVerdict": "correct|false_positive|false_negative",
  "confidence": 0.0-1.0,
  "reason": "optional text",
  "originalVerdict": "PHISHING|LEGITIMATE|SUSPICIOUS",
  "originalConfidence": 0.0-1.0,
  "timestamp": "2024-01-15T10:30:00Z",
  "url": "https://example.com"
}
```

### Response
```json
{
  "success": true,
  "feedbackId": "uuid-string",
  "message": "Feedback received"
}
```

## User Flow

```
1. User scans page
   ↓
2. Result displayed
   ↓
3. User clicks "Send Feedback"
   ↓
4. Modal opens (if not already submitted)
   ↓
5. User fills form:
   - Select verdict
   - Adjust confidence
   - Enter reason (optional)
   ↓
6. User clicks "Submit Feedback"
   ↓
7. Validation occurs
   ↓
8. Duplicate check
   ↓
9. Feedback sent to backend
   ↓
10. Success notification
    ↓
11. Modal closes, button disabled
```

## Testing

### Run Tests
```bash
npm test -- popup.test.js
```

### Test Coverage
- Feedback validation: 7 tests
- Duplicate prevention: 3 tests
- Confidence display: 2 tests
- Form reset: 1 test
- Feedback metadata: 1 test
- Modal management: 3 tests
- Button state: 2 tests
- Property-based tests: 5 tests

## Storage

### Chrome Local Storage
```javascript
{
  feedbackHistory: [
    { scanId, userVerdict, confidence, ... },
    // ... up to 100 entries
  ]
}
```

### Persistence
- Survives browser restart
- Cleared when user clears cache
- Limited to 100 most recent entries

## Performance

| Operation | Time |
|-----------|------|
| Form validation | <10ms |
| Duplicate check | <1ms |
| Notification display | <100ms |
| Feedback submission | <500ms |

## Security

- ✅ HTTPS/TLS 1.3 encryption
- ✅ Bearer token authentication
- ✅ Input validation and sanitization
- ✅ No sensitive data in logs
- ✅ Reason field limited to 500 chars

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Feedback button disabled | Feedback already submitted for this scan |
| Validation error | Check error message and correct field |
| Submission failed | Check internet connection and retry |
| Modal won't open | Scan page first to get analysis result |

## Files

| File | Purpose |
|------|---------|
| popup.js | Main feedback collection logic |
| popup.html | Feedback modal UI |
| popup.css | Feedback modal styling |
| popup.test.js | Unit and property-based tests |
| background.js | Backend API integration |
| FEEDBACK_COLLECTION_GUIDE.md | Detailed documentation |
| TASK_6_4_IMPLEMENTATION.md | Implementation summary |

## Related Requirements

- **FR9**: User Feedback Collection
- **Design**: Continuous Learning Pipeline component
- **API**: `/api/v1/feedback` endpoint

## Next Steps

1. Run tests: `npm test -- popup.test.js`
2. Test in browser extension
3. Verify backend integration
4. Monitor feedback submissions
5. Analyze feedback for model improvement
