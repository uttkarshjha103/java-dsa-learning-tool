/**
 * Email Plugin UI Controller
 * Handles email analysis display and user interactions
 */

class EmailPluginUI {
    constructor() {
        this.currentEmail = null;
        this.analysisResult = null;
        this.initializeEventListeners();
    }

    /**
     * Initialize event listeners for email plugin UI
     */
    initializeEventListeners() {
        const reportBtn = document.getElementById('report-phishing-btn');
        const markSafeBtn = document.getElementById('mark-safe-btn');
        const viewDetailsBtn = document.getElementById('view-details-btn');

        if (reportBtn) {
            reportBtn.addEventListener('click', () => this.reportPhishing());
        }
        if (markSafeBtn) {
            markSafeBtn.addEventListener('click', () => this.markAsLegitimate());
        }
        if (viewDetailsBtn) {
            viewDetailsBtn.addEventListener('click', () => this.viewDetailedAnalysis());
        }
    }

    /**
     * Display email analysis results
     * @param {Object} emailData - Email data
     * @param {Object} analysisResult - Analysis result
     */
    displayAnalysis(emailData, analysisResult) {
        this.currentEmail = emailData;
        this.analysisResult = analysisResult;

        // Update email header
        this.updateEmailHeader(emailData);

        // Display threat alert if phishing detected
        if (analysisResult.is_phishing) {
            this.displayThreatAlert(analysisResult);
        } else {
            this.hideThreatAlert();
        }

        // Update analysis results
        this.updateAnalysisResults(analysisResult);

        // Display suspicious links if any
        if (analysisResult.suspicious_urls && analysisResult.suspicious_urls.length > 0) {
            this.displaySuspiciousLinks(analysisResult.suspicious_urls);
        }

        // Display suspicious patterns if any
        if (analysisResult.suspicious_patterns && analysisResult.suspicious_patterns.length > 0) {
            this.displaySuspiciousPatterns(analysisResult.suspicious_patterns);
        }

        // Update analysis time
        this.updateAnalysisTime(analysisResult.analysis_time_ms);
    }

    /**
     * Update email header information
     * @param {Object} emailData - Email data
     */
    updateEmailHeader(emailData) {
        const fromElement = document.getElementById('email-from');
        const subjectElement = document.getElementById('email-subject');

        if (fromElement) {
            fromElement.textContent = `From: ${emailData.sender}`;
        }
        if (subjectElement) {
            subjectElement.textContent = `Subject: ${emailData.subject}`;
        }
    }

    /**
     * Display threat alert
     * @param {Object} analysisResult - Analysis result
     */
    displayThreatAlert(analysisResult) {
        const alertElement = document.getElementById('threat-alert');
        const titleElement = document.getElementById('threat-title');
        const descriptionElement = document.getElementById('threat-description');
        const recommendationsElement = document.getElementById('threat-recommendations');
        const iconElement = document.getElementById('threat-icon');

        if (!alertElement) return;

        // Determine alert level
        const alertLevel = analysisResult.confidence > 0.8 ? 'high' : 'medium';
        const confidence = Math.round(analysisResult.confidence * 100);

        // Update alert styling
        alertElement.classList.remove('medium', 'high');
        alertElement.classList.add(alertLevel);
        alertElement.classList.add('show');

        // Update icon
        iconElement.textContent = alertLevel === 'high' ? '🚨' : '⚠️';

        // Update title
        if (titleElement) {
            titleElement.textContent = `Phishing Email Detected (${confidence}% confidence)`;
        }

        // Update description
        if (descriptionElement) {
            descriptionElement.textContent = 
                `This email appears to be phishing with ${confidence}% confidence. ` +
                'Please be cautious and do not interact with suspicious links or attachments.';
        }

        // Update recommendations
        if (recommendationsElement) {
            const recommendations = [
                'Do not click any links in this email',
                'Do not download attachments',
                'Do not provide personal information',
                'Report this email as phishing'
            ];

            if (analysisResult.sender_spoofing_detected) {
                recommendations.unshift('Sender address appears to be spoofed');
            }

            recommendationsElement.innerHTML = recommendations
                .map(rec => `<li>${rec}</li>`)
                .join('');
        }
    }

    /**
     * Hide threat alert
     */
    hideThreatAlert() {
        const alertElement = document.getElementById('threat-alert');
        if (alertElement) {
            alertElement.classList.remove('show');
        }
    }

    /**
     * Update analysis results display
     * @param {Object} analysisResult - Analysis result
     */
    updateAnalysisResults(analysisResult) {
        const verdictElement = document.getElementById('phishing-verdict');
        const confidenceBadge = document.getElementById('confidence-badge');
        const senderStatusElement = document.getElementById('sender-status');

        // Update verdict
        if (verdictElement) {
            const verdict = analysisResult.is_phishing ? '🚨 Phishing' : '✓ Legitimate';
            verdictElement.textContent = verdict;
        }

        // Update confidence badge
        if (confidenceBadge) {
            const confidence = Math.round(analysisResult.confidence * 100);
            let level = 'low';
            if (confidence > 70) level = 'high';
            else if (confidence > 40) level = 'medium';

            confidenceBadge.textContent = `${confidence}% confidence`;
            confidenceBadge.className = `confidence-badge ${level}`;
        }

        // Update sender status
        if (senderStatusElement) {
            if (analysisResult.sender_spoofing_detected) {
                senderStatusElement.innerHTML = '⚠️ <span style="color: #dc3545;">Sender spoofing detected</span>';
            } else {
                senderStatusElement.innerHTML = '✓ <span style="color: #28a745;">Sender verified</span>';
            }
        }
    }

    /**
     * Display suspicious links
     * @param {Array} suspiciousUrls - List of suspicious URLs
     */
    displaySuspiciousLinks(suspiciousUrls) {
        const section = document.getElementById('suspicious-links-section');
        const listElement = document.getElementById('suspicious-links-list');

        if (!section || !listElement) return;

        if (suspiciousUrls.length === 0) {
            section.style.display = 'none';
            return;
        }

        section.style.display = 'block';
        listElement.innerHTML = suspiciousUrls
            .map(url => `<div class="suspicious-link-item">${this.escapeHtml(url)}</div>`)
            .join('');
    }

    /**
     * Display suspicious patterns
     * @param {Array} patterns - List of suspicious patterns
     */
    displaySuspiciousPatterns(patterns) {
        const section = document.getElementById('suspicious-patterns-section');
        const listElement = document.getElementById('suspicious-patterns-list');

        if (!section || !listElement) return;

        if (patterns.length === 0) {
            section.style.display = 'none';
            return;
        }

        section.style.display = 'block';
        listElement.innerHTML = patterns
            .map(pattern => `<li class="pattern-list-item">${this.escapeHtml(pattern)}</li>`)
            .join('');
    }

    /**
     * Update analysis time display
     * @param {number} timeMs - Analysis time in milliseconds
     */
    updateAnalysisTime(timeMs) {
        const timeElement = document.getElementById('analysis-time');
        if (timeElement) {
            timeElement.textContent = `${timeMs}ms`;
        }
    }

    /**
     * Report email as phishing
     */
    async reportPhishing() {
        if (!this.currentEmail || !this.analysisResult) {
            this.showNotification('No email to report', 'error');
            return;
        }

        try {
            const report = {
                message_id: this.currentEmail.message_id,
                sender: this.currentEmail.sender,
                subject: this.currentEmail.subject,
                is_phishing: this.analysisResult.is_phishing,
                confidence: this.analysisResult.confidence,
                urls: this.analysisResult.suspicious_urls,
                timestamp: new Date().toISOString()
            };

            // Send report to backend
            const response = await fetch('http://localhost:8000/api/v1/report', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${await this.getAuthToken()}`
                },
                body: JSON.stringify(report)
            });

            if (response.ok) {
                this.showNotification('Phishing report submitted successfully', 'success');
                
                // Mark email as spam in Gmail/Outlook if available
                await this.markEmailAsSpam();
            } else {
                this.showNotification('Failed to submit report', 'error');
            }
        } catch (error) {
            console.error('Error reporting phishing:', error);
            this.showNotification('Error submitting report', 'error');
        }
    }

    /**
     * Mark email as legitimate
     */
    async markAsLegitimate() {
        if (!this.currentEmail || !this.analysisResult) {
            this.showNotification('No email to mark', 'error');
            return;
        }

        try {
            const feedback = {
                scan_id: this.analysisResult.message_id,
                user_verdict: false,  // false = legitimate
                confidence: 0.9,
                reason: 'User marked as legitimate'
            };

            // Send feedback to backend
            const response = await fetch('http://localhost:8000/api/v1/feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${await this.getAuthToken()}`
                },
                body: JSON.stringify(feedback)
            });

            if (response.ok) {
                this.showNotification('Email marked as safe', 'success');
            } else {
                this.showNotification('Failed to mark email', 'error');
            }
        } catch (error) {
            console.error('Error marking email:', error);
            this.showNotification('Error marking email', 'error');
        }
    }

    /**
     * View detailed analysis
     */
    viewDetailedAnalysis() {
        if (!this.analysisResult) {
            this.showNotification('No analysis available', 'error');
            return;
        }

        // Create detailed view
        const details = {
            'Message ID': this.currentEmail?.message_id,
            'Sender': this.currentEmail?.sender,
            'Subject': this.currentEmail?.subject,
            'Is Phishing': this.analysisResult.is_phishing ? 'Yes' : 'No',
            'Confidence': `${Math.round(this.analysisResult.confidence * 100)}%`,
            'Sender Spoofing': this.analysisResult.sender_spoofing_detected ? 'Detected' : 'Not detected',
            'Suspicious URLs': this.analysisResult.suspicious_urls?.length || 0,
            'Suspicious Patterns': this.analysisResult.suspicious_patterns?.length || 0,
            'Analysis Time': `${this.analysisResult.analysis_time_ms}ms`
        };

        // Log details (in real implementation, would open a modal)
        console.log('Email Analysis Details:', details);
        this.showNotification('See console for detailed analysis', 'info');
    }

    /**
     * Mark email as spam in email client
     */
    async markEmailAsSpam() {
        try {
            // This would integrate with Gmail/Outlook APIs
            // For now, just log the action
            console.log('Marking email as spam:', this.currentEmail?.message_id);
        } catch (error) {
            console.error('Error marking as spam:', error);
        }
    }

    /**
     * Get authentication token
     */
    async getAuthToken() {
        return new Promise((resolve) => {
            chrome.storage.local.get(['authToken'], (result) => {
                resolve(result.authToken || '');
            });
        });
    }

    /**
     * Show notification
     * @param {string} message - Notification message
     * @param {string} type - Notification type (success, error, info)
     */
    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 10px;
            right: 10px;
            padding: 12px 16px;
            background-color: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#17a2b8'};
            color: white;
            border-radius: 4px;
            z-index: 1000;
            animation: slideIn 0.3s ease-in-out;
        `;

        document.body.appendChild(notification);

        // Remove after 3 seconds
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }

    /**
     * Escape HTML special characters
     * @param {string} text - Text to escape
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize email plugin UI when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const emailPlugin = new EmailPluginUI();

    // Listen for messages from background script
    chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
        if (request.type === 'DISPLAY_EMAIL_ANALYSIS') {
            emailPlugin.displayAnalysis(request.emailData, request.analysisResult);
            sendResponse({ success: true });
        }
    });

    // Request current email analysis from background script
    chrome.runtime.sendMessage(
        { type: 'GET_CURRENT_EMAIL_ANALYSIS' },
        (response) => {
            if (response && response.emailData && response.analysisResult) {
                emailPlugin.displayAnalysis(response.emailData, response.analysisResult);
            }
        }
    );
});
