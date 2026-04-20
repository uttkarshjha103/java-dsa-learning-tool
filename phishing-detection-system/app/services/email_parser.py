"""Email content extraction and parsing service."""

import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from urllib.parse import urlparse
from email.utils import parseaddr

logger = logging.getLogger(__name__)

# URL regex pattern
URL_PATTERN = r'https?://[^\s<>"{}|\\^`\[\]]+'


class EmailParser:
    """Parse and extract content from email messages."""

    @staticmethod
    def extract_urls(text: str) -> List[str]:
        """Extract all URLs from email text.
        
        Args:
            text: Email body or subject text
            
        Returns:
            List of unique URLs found
        """
        if not text:
            return []
        
        try:
            urls = re.findall(URL_PATTERN, text)
            # Remove duplicates while preserving order
            seen = set()
            unique_urls = []
            for url in urls:
                if url not in seen:
                    seen.add(url)
                    unique_urls.append(url)
            
            logger.debug(f"Extracted {len(unique_urls)} URLs from email")
            return unique_urls
        except Exception as e:
            logger.error(f"Failed to extract URLs: {str(e)}")
            return []

    @staticmethod
    def extract_sender_domain(sender_email: str) -> str:
        """Extract domain from sender email address.
        
        Args:
            sender_email: Sender email address
            
        Returns:
            Domain name or empty string if invalid
        """
        try:
            if '@' in sender_email:
                return sender_email.split('@')[1].lower()
            return ""
        except Exception as e:
            logger.error(f"Failed to extract sender domain: {str(e)}")
            return ""

    @staticmethod
    def extract_recipients(recipients_list: List[str]) -> List[str]:
        """Extract email addresses from recipients list.
        
        Args:
            recipients_list: List of recipient strings
            
        Returns:
            List of email addresses
        """
        emails = []
        try:
            for recipient in recipients_list:
                # Handle "Name <email@domain.com>" format
                name, email = parseaddr(recipient)
                if email:
                    emails.append(email.lower())
                elif '@' in recipient:
                    emails.append(recipient.lower())
            
            return list(set(emails))  # Remove duplicates
        except Exception as e:
            logger.error(f"Failed to extract recipients: {str(e)}")
            return []

    @staticmethod
    def detect_suspicious_patterns(text: str) -> List[str]:
        """Detect suspicious patterns in email text.
        
        Args:
            text: Email body text
            
        Returns:
            List of detected suspicious patterns
        """
        patterns = []
        
        if not text:
            return patterns
        
        text_lower = text.lower()
        
        # Urgency indicators
        urgency_keywords = [
            'urgent', 'immediate action', 'act now', 'verify immediately',
            'confirm now', 'update required', 'action required', 'expire',
            'expired', 'suspended', 'locked', 'disabled', 'compromised'
        ]
        
        for keyword in urgency_keywords:
            if keyword in text_lower:
                patterns.append(f"urgency_indicator: {keyword}")
        
        # Threat indicators
        threat_keywords = [
            'unauthorized access', 'suspicious activity', 'unusual activity',
            'confirm identity', 'verify account', 'click here', 'click link',
            'update payment', 'billing problem', 'account problem'
        ]
        
        for keyword in threat_keywords:
            if keyword in text_lower:
                patterns.append(f"threat_indicator: {keyword}")
        
        # Request indicators
        request_keywords = [
            'click here', 'click link', 'download', 'open attachment',
            'provide password', 'provide credentials', 'confirm password',
            'verify identity', 'update information'
        ]
        
        for keyword in request_keywords:
            if keyword in text_lower:
                patterns.append(f"request_indicator: {keyword}")
        
        # Financial indicators
        financial_keywords = [
            'payment', 'invoice', 'billing', 'refund', 'transfer',
            'wire transfer', 'bank account', 'credit card'
        ]
        
        for keyword in financial_keywords:
            if keyword in text_lower:
                patterns.append(f"financial_indicator: {keyword}")
        
        logger.debug(f"Detected {len(patterns)} suspicious patterns")
        return patterns

    @staticmethod
    def detect_sender_spoofing(sender_email: str, sender_domain: str, 
                               body: str) -> Tuple[bool, List[str]]:
        """Detect potential sender spoofing.
        
        Args:
            sender_email: Sender email address
            sender_domain: Sender domain
            body: Email body text
            
        Returns:
            Tuple of (is_spoofed, evidence_list)
        """
        evidence = []
        
        try:
            # Check for domain mismatch
            if '@' in sender_email:
                email_domain = sender_email.split('@')[1].lower()
                if email_domain != sender_domain.lower():
                    evidence.append("domain_mismatch")
            
            # Check for suspicious domain patterns
            suspicious_patterns = [
                r'.*-.*-.*\..*',  # Multiple hyphens
                r'.*\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}.*',  # IP address
                r'.*\.tk$|.*\.ml$|.*\.ga$|.*\.cf$',  # Free TLDs
            ]
            
            for pattern in suspicious_patterns:
                if re.match(pattern, sender_domain):
                    evidence.append(f"suspicious_domain_pattern: {pattern}")
            
            # Check for homograph attacks (similar looking domains)
            homograph_patterns = [
                ('rn', 'm'),  # rn looks like m
                ('0', 'o'),   # 0 looks like o
                ('1', 'l'),   # 1 looks like l
                ('5', 's'),   # 5 looks like s
            ]
            
            for char1, char2 in homograph_patterns:
                if char1 in sender_domain and char2 in sender_domain:
                    evidence.append(f"potential_homograph: {char1}/{char2}")
            
            # Check if body mentions different company
            if body:
                body_lower = body.lower()
                common_companies = ['paypal', 'amazon', 'apple', 'microsoft', 'google', 'bank']
                
                for company in common_companies:
                    if company in body_lower and company not in sender_domain.lower():
                        evidence.append(f"company_mismatch: {company}")
            
            is_spoofed = len(evidence) > 0
            logger.debug(f"Sender spoofing check: spoofed={is_spoofed}, evidence={evidence}")
            return is_spoofed, evidence

        except Exception as e:
            logger.error(f"Failed to detect sender spoofing: {str(e)}")
            return False, []

    @staticmethod
    def extract_attachments_info(attachments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract and analyze attachment information.
        
        Args:
            attachments: List of attachment objects
            
        Returns:
            List of attachment info with risk assessment
        """
        attachment_info = []
        
        try:
            dangerous_extensions = [
                '.exe', '.bat', '.cmd', '.com', '.pif', '.scr',
                '.vbs', '.js', '.jar', '.zip', '.rar', '.7z'
            ]
            
            for attachment in attachments:
                filename = attachment.get('filename', '')
                mime_type = attachment.get('mime_type', '')
                size = attachment.get('size', 0)
                
                # Check for dangerous extensions
                is_dangerous = any(filename.lower().endswith(ext) 
                                 for ext in dangerous_extensions)
                
                # Check for suspicious patterns
                suspicious = False
                if filename.count('.') > 1:  # Multiple dots
                    suspicious = True
                if len(filename) > 100:  # Very long filename
                    suspicious = True
                
                attachment_info.append({
                    'filename': filename,
                    'mime_type': mime_type,
                    'size': size,
                    'is_dangerous': is_dangerous,
                    'is_suspicious': suspicious,
                    'risk_level': 'high' if is_dangerous else ('medium' if suspicious else 'low')
                })
            
            logger.debug(f"Analyzed {len(attachment_info)} attachments")
            return attachment_info

        except Exception as e:
            logger.error(f"Failed to extract attachment info: {str(e)}")
            return []

    @staticmethod
    def parse_email_headers(headers: Dict[str, str]) -> Dict[str, Any]:
        """Parse email headers for analysis.
        
        Args:
            headers: Dictionary of email headers
            
        Returns:
            Parsed header information
        """
        parsed = {
            'from': headers.get('From', ''),
            'to': headers.get('To', ''),
            'subject': headers.get('Subject', ''),
            'date': headers.get('Date', ''),
            'message_id': headers.get('Message-ID', ''),
            'reply_to': headers.get('Reply-To', ''),
            'content_type': headers.get('Content-Type', ''),
            'authentication_results': headers.get('Authentication-Results', ''),
            'dkim_signature': headers.get('DKIM-Signature', ''),
            'spf_result': headers.get('Received-SPF', ''),
        }
        
        # Check for missing authentication headers
        missing_auth = []
        if not parsed['authentication_results']:
            missing_auth.append('Authentication-Results')
        if not parsed['dkim_signature']:
            missing_auth.append('DKIM-Signature')
        if not parsed['spf_result']:
            missing_auth.append('SPF')
        
        parsed['missing_authentication'] = missing_auth
        
        return parsed

    @staticmethod
    def extract_links_with_text(html_body: str) -> List[Dict[str, str]]:
        """Extract links and their display text from HTML email body.
        
        Args:
            html_body: HTML email body
            
        Returns:
            List of links with display text
        """
        links = []
        
        if not html_body:
            return links
        
        try:
            # Extract href links
            href_pattern = r'href=["\']([^"\']+)["\']'
            hrefs = re.findall(href_pattern, html_body)
            
            for href in hrefs:
                if href.startswith('http'):
                    links.append({
                        'url': href,
                        'type': 'href'
                    })
            
            # Extract plain URLs
            plain_urls = re.findall(URL_PATTERN, html_body)
            for url in plain_urls:
                if not any(link['url'] == url for link in links):
                    links.append({
                        'url': url,
                        'type': 'plain'
                    })
            
            logger.debug(f"Extracted {len(links)} links from HTML")
            return links

        except Exception as e:
            logger.error(f"Failed to extract links: {str(e)}")
            return []

    @staticmethod
    def calculate_email_risk_score(email_data: Dict[str, Any]) -> float:
        """Calculate overall risk score for email.
        
        Args:
            email_data: Email data dictionary
            
        Returns:
            Risk score between 0 and 1
        """
        risk_score = 0.0
        
        try:
            # URL risk
            urls = email_data.get('urls', [])
            if urls:
                risk_score += 0.2 * min(len(urls) / 5, 1.0)  # Multiple URLs increase risk
            
            # Suspicious patterns
            patterns = email_data.get('suspicious_patterns', [])
            if patterns:
                risk_score += 0.3 * min(len(patterns) / 5, 1.0)
            
            # Sender spoofing
            if email_data.get('sender_spoofing_detected'):
                risk_score += 0.3
            
            # Dangerous attachments
            attachments = email_data.get('attachments', [])
            dangerous_count = sum(1 for a in attachments if a.get('is_dangerous'))
            if dangerous_count > 0:
                risk_score += 0.2
            
            # Missing authentication
            headers = email_data.get('headers', {})
            missing_auth = headers.get('missing_authentication', [])
            if missing_auth:
                risk_score += 0.1 * min(len(missing_auth) / 3, 1.0)
            
            return min(risk_score, 1.0)

        except Exception as e:
            logger.error(f"Failed to calculate risk score: {str(e)}")
            return 0.0
