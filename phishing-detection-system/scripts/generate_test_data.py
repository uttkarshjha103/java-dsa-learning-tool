#!/usr/bin/env python3
"""
Automated Test Data Generation Script

This script generates realistic test data for the phishing detection system,
including phishing URLs, legitimate URLs, email samples, and SMS messages.
"""

import json
import random
import string
from datetime import datetime, timedelta
from typing import List, Dict
import argparse


class TestDataGenerator:
    """Generate realistic test data for phishing detection system"""
    
    def __init__(self, seed: int = 42):
        random.seed(seed)
        
        # Legitimate domains
        self.legitimate_domains = [
            "google.com", "microsoft.com", "amazon.com", "apple.com",
            "facebook.com", "twitter.com", "linkedin.com", "github.com",
            "paypal.com", "chase.com", "wellsfargo.com", "bankofamerica.com"
        ]
        
        # Phishing patterns
        self.phishing_patterns = [
            "secure-{domain}", "{domain}-verify", "{domain}-login",
            "{domain}-update", "account-{domain}", "{domain}-security",
            "{domain}-alert", "verify-{domain}", "{domain}-support"
        ]
        
        # Suspicious TLDs
        self.suspicious_tlds = [
            ".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".work"
        ]
        
        # Phishing keywords
        self.phishing_keywords = [
            "urgent", "verify", "suspended", "locked", "confirm",
            "update", "security", "alert", "action required", "expire"
        ]
    
    def generate_phishing_urls(self, count: int = 100) -> List[Dict]:
        """Generate phishing URL samples"""
        urls = []
        
        for i in range(count):
            # Pick a legitimate domain to impersonate
            target_domain = random.choice(self.legitimate_domains)
            domain_name = target_domain.split('.')[0]
            
            # Generate phishing domain
            pattern = random.choice(self.phishing_patterns)
            phishing_domain = pattern.format(domain=domain_name)
            
            # Add suspicious TLD
            tld = random.choice(self.suspicious_tlds)
            full_domain = f"{phishing_domain}{tld}"
            
            # Generate path
            paths = [
                "/login", "/verify", "/account", "/security",
                "/update", "/confirm", "/signin"
            ]
            path = random.choice(paths)
            
            # Add query parameters
            params = []
            if random.random() > 0.5:
                params.append(f"id={self._random_string(16)}")
            if random.random() > 0.5:
                params.append(f"token={self._random_string(32)}")
            
            query = "?" + "&".join(params) if params else ""
            
            url = f"https://{full_domain}{path}{query}"
            
            urls.append({
                "url": url,
                "label": "phishing",
                "target_domain": target_domain,
                "created_at": self._random_datetime().isoformat()
            })
        
        return urls
    
    def generate_legitimate_urls(self, count: int = 100) -> List[Dict]:
        """Generate legitimate URL samples"""
        urls = []
        
        for i in range(count):
            domain = random.choice(self.legitimate_domains)
            
            paths = [
                "/", "/about", "/contact", "/products", "/services",
                "/help", "/support", "/docs", "/blog", "/news"
            ]
            path = random.choice(paths)
            
            url = f"https://{domain}{path}"
            
            urls.append({
                "url": url,
                "label": "legitimate",
                "domain": domain,
                "created_at": self._random_datetime().isoformat()
            })
        
        return urls
    
    def generate_phishing_emails(self, count: int = 50) -> List[Dict]:
        """Generate phishing email samples"""
        emails = []
        
        subjects = [
            "Urgent: Verify Your Account",
            "Your Account Has Been Suspended",
            "Security Alert: Unusual Activity Detected",
            "Action Required: Update Your Information",
            "Your Account Will Be Closed",
            "Confirm Your Identity",
            "Important: Account Verification Needed"
        ]
        
        for i in range(count):
            target_domain = random.choice(self.legitimate_domains)
            sender_domain = self._generate_phishing_domain(target_domain)
            
            subject = random.choice(subjects)
            
            body = self._generate_phishing_email_body(target_domain)
            
            emails.append({
                "sender": f"noreply@{sender_domain}",
                "subject": subject,
                "body": body,
                "label": "phishing",
                "target_domain": target_domain,
                "created_at": self._random_datetime().isoformat()
            })
        
        return emails
    
    def generate_legitimate_emails(self, count: int = 50) -> List[Dict]:
        """Generate legitimate email samples"""
        emails = []
        
        subjects = [
            "Your Order Confirmation",
            "Welcome to Our Service",
            "Monthly Newsletter",
            "Receipt for Your Purchase",
            "Thank You for Your Feedback"
        ]
        
        for i in range(count):
            domain = random.choice(self.legitimate_domains)
            
            subject = random.choice(subjects)
            
            body = f"""
            Thank you for using our service.
            
            This is a legitimate email from {domain}.
            
            If you have any questions, please contact our support team.
            
            Best regards,
            The {domain.split('.')[0].title()} Team
            """
            
            emails.append({
                "sender": f"support@{domain}",
                "subject": subject,
                "body": body.strip(),
                "label": "legitimate",
                "domain": domain,
                "created_at": self._random_datetime().isoformat()
            })
        
        return emails
    
    def generate_sms_messages(self, count: int = 50) -> List[Dict]:
        """Generate SMS message samples (both phishing and legitimate)"""
        messages = []
        
        # Phishing SMS
        phishing_templates = [
            "URGENT: Your {domain} account has been locked. Verify now: {url}",
            "Security alert from {domain}. Click here to secure your account: {url}",
            "{domain}: Unusual activity detected. Confirm your identity: {url}",
            "Your {domain} account will be suspended. Update now: {url}"
        ]
        
        for i in range(count // 2):
            target_domain = random.choice(self.legitimate_domains)
            template = random.choice(phishing_templates)
            phishing_url = self._generate_short_url()
            
            message = template.format(
                domain=target_domain.split('.')[0].title(),
                url=phishing_url
            )
            
            messages.append({
                "message": message,
                "label": "phishing",
                "target_domain": target_domain,
                "created_at": self._random_datetime().isoformat()
            })
        
        # Legitimate SMS
        legitimate_templates = [
            "Your {domain} verification code is: {code}",
            "{domain}: Your order #{order} has been shipped",
            "Welcome to {domain}! Thanks for signing up.",
            "{domain}: Your appointment is confirmed for {date}"
        ]
        
        for i in range(count // 2):
            domain = random.choice(self.legitimate_domains)
            template = random.choice(legitimate_templates)
            
            message = template.format(
                domain=domain.split('.')[0].title(),
                code=random.randint(100000, 999999),
                order=random.randint(1000, 9999),
                date="tomorrow"
            )
            
            messages.append({
                "message": message,
                "label": "legitimate",
                "domain": domain,
                "created_at": self._random_datetime().isoformat()
            })
        
        return messages
    
    def _generate_phishing_domain(self, target_domain: str) -> str:
        """Generate a phishing domain based on target"""
        domain_name = target_domain.split('.')[0]
        pattern = random.choice(self.phishing_patterns)
        phishing_domain = pattern.format(domain=domain_name)
        tld = random.choice(self.suspicious_tlds)
        return f"{phishing_domain}{tld}"
    
    def _generate_phishing_email_body(self, target_domain: str) -> str:
        """Generate phishing email body"""
        domain_name = target_domain.split('.')[0].title()
        phishing_url = f"https://{self._generate_phishing_domain(target_domain)}/verify"
        
        templates = [
            f"""
            Dear Customer,
            
            We have detected unusual activity on your {domain_name} account.
            For your security, we have temporarily suspended your account.
            
            Please verify your identity immediately by clicking the link below:
            {phishing_url}
            
            If you do not verify within 24 hours, your account will be permanently closed.
            
            Regards,
            {domain_name} Security Team
            """,
            f"""
            URGENT: Account Verification Required
            
            Your {domain_name} account needs immediate verification.
            
            Click here to verify: {phishing_url}
            
            Failure to verify will result in account suspension.
            
            {domain_name} Support
            """
        ]
        
        return random.choice(templates).strip()
    
    def _generate_short_url(self) -> str:
        """Generate a shortened URL"""
        services = ["bit.ly", "tinyurl.com", "goo.gl", "t.co"]
        service = random.choice(services)
        code = self._random_string(7)
        return f"https://{service}/{code}"
    
    def _random_string(self, length: int) -> str:
        """Generate random alphanumeric string"""
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))
    
    def _random_datetime(self) -> datetime:
        """Generate random datetime within last 30 days"""
        days_ago = random.randint(0, 30)
        return datetime.now() - timedelta(days=days_ago)


def main():
    parser = argparse.ArgumentParser(description='Generate test data for phishing detection system')
    parser.add_argument('--output', '-o', default='test_data.json', help='Output file path')
    parser.add_argument('--urls', type=int, default=200, help='Number of URLs to generate')
    parser.add_argument('--emails', type=int, default=100, help='Number of emails to generate')
    parser.add_argument('--sms', type=int, default=50, help='Number of SMS messages to generate')
    parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducibility')
    
    args = parser.parse_args()
    
    print(f"Generating test data with seed {args.seed}...")
    generator = TestDataGenerator(seed=args.seed)
    
    # Generate data
    phishing_urls = generator.generate_phishing_urls(args.urls // 2)
    legitimate_urls = generator.generate_legitimate_urls(args.urls // 2)
    
    phishing_emails = generator.generate_phishing_emails(args.emails // 2)
    legitimate_emails = generator.generate_legitimate_emails(args.emails // 2)
    
    sms_messages = generator.generate_sms_messages(args.sms)
    
    # Combine and shuffle
    all_urls = phishing_urls + legitimate_urls
    random.shuffle(all_urls)
    
    all_emails = phishing_emails + legitimate_emails
    random.shuffle(all_emails)
    
    random.shuffle(sms_messages)
    
    # Create output
    test_data = {
        "generated_at": datetime.now().isoformat(),
        "seed": args.seed,
        "statistics": {
            "total_urls": len(all_urls),
            "phishing_urls": len(phishing_urls),
            "legitimate_urls": len(legitimate_urls),
            "total_emails": len(all_emails),
            "phishing_emails": len(phishing_emails),
            "legitimate_emails": len(legitimate_emails),
            "total_sms": len(sms_messages)
        },
        "urls": all_urls,
        "emails": all_emails,
        "sms_messages": sms_messages
    }
    
    # Save to file
    with open(args.output, 'w') as f:
        json.dump(test_data, f, indent=2)
    
    print(f"\n✅ Test data generated successfully!")
    print(f"Output file: {args.output}")
    print(f"\nStatistics:")
    print(f"  URLs: {len(all_urls)} ({len(phishing_urls)} phishing, {len(legitimate_urls)} legitimate)")
    print(f"  Emails: {len(all_emails)} ({len(phishing_emails)} phishing, {len(legitimate_emails)} legitimate)")
    print(f"  SMS: {len(sms_messages)}")


if __name__ == "__main__":
    main()
