"""Email plugin service for phishing detection."""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.models.email import EmailData, EmailAnalysisResult, Attachment
from app.services.email_parser import EmailParser
from app.services.detection_engine import DetectionEngine
from app.services.nlp_detector import NLPDetector

logger = logging.getLogger(__name__)


class EmailPlugin:
    """Email plugin for analyzing emails for phishing."""

    def __init__(self, detection_engine: DetectionEngine = None,
                 nlp_detector: NLPDetector = None):
        """Initialize email plugin.
        
        Args:
            detection_engine: Detection engine instance
            nlp_detector: NLP detector instance
        """
        self.detection_engine = detection_engine
        self.nlp_detector = nlp_detector
        self.parser = EmailParser()

    async def analyze_email(self, email_data: EmailData) -> EmailAnalysisResult:
        """Analyze email for phishing indicators.
        
        Args:
            email_data: Email data to analyze
            
        Returns:
            Email analysis result
        """
        start_time = datetime.utcnow()
        
        try:
            # Extract URLs from email
            urls = self.parser.extract_urls(email_data.body)
            if email_data.html_body:
                html_urls = self.parser.extract_urls(email_data.html_body)
                urls.extend(html_urls)
            urls = list(set(urls))  # Remove duplicates
            
            # Detect sender spoofing
            sender_domain = self.parser.extract_sender_domain(email_data.sender)
            is_spoofed, spoofing_evidence = self.parser.detect_sender_spoofing(
                email_data.sender, sender_domain, email_data.body
            )
            
            # Extract suspicious patterns
            suspicious_patterns = self.parser.detect_suspicious_patterns(email_data.body)
            if email_data.html_body:
                html_patterns = self.parser.detect_suspicious_patterns(email_data.html_body)
                suspicious_patterns.extend(html_patterns)
            suspicious_patterns = list(set(suspicious_patterns))  # Remove duplicates
            
            # Analyze with NLP if available
            nlp_confidence = 0.0
            if self.nlp_detector:
                try:
                    nlp_result = await self.nlp_detector.classify_email(email_data)
                    nlp_confidence = nlp_result.get('confidence', 0.0)
                except Exception as e:
                    logger.error(f"NLP analysis failed: {str(e)}")
            
            # Analyze URLs with detection engine
            url_risks = []
            if self.detection_engine and urls:
                for url in urls:
                    try:
                        url_result = await self.detection_engine.analyze_url(url)
                        url_risks.append({
                            'url': url,
                            'is_phishing': url_result.get('is_phishing', False),
                            'confidence': url_result.get('confidence', 0.0)
                        })
                    except Exception as e:
                        logger.error(f"URL analysis failed for {url}: {str(e)}")
            
            # Calculate overall phishing probability
            is_phishing = False
            confidence = 0.0
            
            if nlp_confidence > 0.7:
                is_phishing = True
                confidence = nlp_confidence
            
            # Check if any URL is phishing
            phishing_urls = [u for u in url_risks if u.get('is_phishing')]
            if phishing_urls:
                is_phishing = True
                confidence = max(confidence, max(u.get('confidence', 0.0) for u in phishing_urls))
            
            # Check for sender spoofing
            if is_spoofed:
                confidence = min(confidence + 0.2, 1.0)
            
            # Check for suspicious patterns
            if len(suspicious_patterns) > 3:
                confidence = min(confidence + 0.15, 1.0)
            
            # Calculate analysis time
            analysis_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            result = EmailAnalysisResult(
                message_id=email_data.message_id,
                is_phishing=is_phishing,
                confidence=confidence,
                suspicious_urls=[u['url'] for u in phishing_urls],
                suspicious_patterns=suspicious_patterns,
                sender_spoofing_detected=is_spoofed,
                analysis_time_ms=analysis_time_ms
            )
            
            logger.info(f"Email analysis complete: {email_data.message_id}, "
                       f"is_phishing={is_phishing}, confidence={confidence:.2f}")
            
            return result

        except Exception as e:
            logger.error(f"Email analysis failed: {str(e)}")
            analysis_time_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            return EmailAnalysisResult(
                message_id=email_data.message_id,
                is_phishing=False,
                confidence=0.0,
                analysis_time_ms=analysis_time_ms
            )

    def extract_urls_from_email(self, email_data: EmailData) -> List[str]:
        """Extract all URLs from email.
        
        Args:
            email_data: Email data
            
        Returns:
            List of URLs
        """
        urls = self.parser.extract_urls(email_data.body)
        if email_data.html_body:
            html_urls = self.parser.extract_urls(email_data.html_body)
            urls.extend(html_urls)
        return list(set(urls))

    def highlight_suspicious_links(self, email_data: EmailData) -> Dict[str, Any]:
        """Highlight suspicious links in email.
        
        Args:
            email_data: Email data
            
        Returns:
            Dictionary with highlighted links and annotations
        """
        try:
            links = self.parser.extract_links_with_text(email_data.html_body or "")
            
            highlighted_links = []
            for link in links:
                url = link.get('url', '')
                
                # Check if URL is suspicious
                is_suspicious = False
                risk_level = 'low'
                
                # Check for common phishing patterns
                if any(pattern in url.lower() for pattern in 
                       ['verify', 'confirm', 'update', 'secure', 'login', 'account']):
                    is_suspicious = True
                    risk_level = 'medium'
                
                # Check for URL shorteners
                if any(shortener in url for shortener in 
                       ['bit.ly', 'tinyurl', 'short.link', 'goo.gl']):
                    is_suspicious = True
                    risk_level = 'high'
                
                # Check for IP addresses
                if any(c.isdigit() for c in url.split('://')[1].split('/')[0] if c in '0123456789.'):
                    is_suspicious = True
                    risk_level = 'high'
                
                highlighted_links.append({
                    'url': url,
                    'type': link.get('type'),
                    'is_suspicious': is_suspicious,
                    'risk_level': risk_level
                })
            
            return {
                'message_id': email_data.message_id,
                'links': highlighted_links,
                'total_links': len(highlighted_links),
                'suspicious_count': sum(1 for l in highlighted_links if l['is_suspicious'])
            }

        except Exception as e:
            logger.error(f"Failed to highlight links: {str(e)}")
            return {
                'message_id': email_data.message_id,
                'links': [],
                'error': str(e)
            }

    def detect_sender_spoofing(self, email_data: EmailData) -> Dict[str, Any]:
        """Detect sender spoofing in email.
        
        Args:
            email_data: Email data
            
        Returns:
            Dictionary with spoofing detection results
        """
        try:
            sender_domain = self.parser.extract_sender_domain(email_data.sender)
            is_spoofed, evidence = self.parser.detect_sender_spoofing(
                email_data.sender, sender_domain, email_data.body
            )
            
            # Parse headers for authentication
            headers_info = self.parser.parse_email_headers(email_data.headers)
            
            return {
                'message_id': email_data.message_id,
                'sender': email_data.sender,
                'sender_domain': sender_domain,
                'is_spoofed': is_spoofed,
                'evidence': evidence,
                'missing_authentication': headers_info.get('missing_authentication', []),
                'has_dkim': bool(headers_info.get('dkim_signature')),
                'has_spf': bool(headers_info.get('spf_result'))
            }

        except Exception as e:
            logger.error(f"Failed to detect sender spoofing: {str(e)}")
            return {
                'message_id': email_data.message_id,
                'error': str(e)
            }

    def create_phishing_report(self, email_data: EmailData, 
                              analysis_result: EmailAnalysisResult) -> Dict[str, Any]:
        """Create phishing report for email.
        
        Args:
            email_data: Email data
            analysis_result: Analysis result
            
        Returns:
            Phishing report dictionary
        """
        try:
            urls = self.extract_urls_from_email(email_data)
            spoofing_info = self.detect_sender_spoofing(email_data)
            
            report = {
                'message_id': email_data.message_id,
                'timestamp': datetime.utcnow().isoformat(),
                'sender': email_data.sender,
                'subject': email_data.subject,
                'is_phishing': analysis_result.is_phishing,
                'confidence': analysis_result.confidence,
                'urls': urls,
                'suspicious_urls': analysis_result.suspicious_urls,
                'suspicious_patterns': analysis_result.suspicious_patterns,
                'sender_spoofing_detected': analysis_result.sender_spoofing_detected,
                'spoofing_evidence': spoofing_info.get('evidence', []),
                'attachments_count': len(email_data.attachments),
                'analysis_time_ms': analysis_result.analysis_time_ms
            }
            
            return report

        except Exception as e:
            logger.error(f"Failed to create phishing report: {str(e)}")
            return {
                'message_id': email_data.message_id,
                'error': str(e)
            }

    def get_threat_alert(self, analysis_result: EmailAnalysisResult) -> Optional[Dict[str, Any]]:
        """Get threat alert for email if phishing detected.
        
        Args:
            analysis_result: Analysis result
            
        Returns:
            Threat alert dictionary or None
        """
        if not analysis_result.is_phishing:
            return None
        
        try:
            alert_level = 'high' if analysis_result.confidence > 0.8 else 'medium'
            
            alert = {
                'message_id': analysis_result.message_id,
                'alert_level': alert_level,
                'title': 'Phishing Email Detected',
                'description': f'This email appears to be phishing with {analysis_result.confidence*100:.0f}% confidence',
                'recommendations': [
                    'Do not click any links in this email',
                    'Do not download attachments',
                    'Do not provide personal information',
                    'Report this email as phishing'
                ],
                'suspicious_indicators': analysis_result.suspicious_patterns,
                'suspicious_urls': analysis_result.suspicious_urls
            }
            
            if analysis_result.sender_spoofing_detected:
                alert['recommendations'].insert(0, 'Sender address appears to be spoofed')
            
            return alert

        except Exception as e:
            logger.error(f"Failed to create threat alert: {str(e)}")
            return None
