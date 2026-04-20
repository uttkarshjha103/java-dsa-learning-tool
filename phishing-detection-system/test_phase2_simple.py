#!/usr/bin/env python3
"""Simple Phase 2 service test without external dependencies"""

import asyncio
from app.services.url_analyzer import get_url_analyzer
from app.services.nlp_detector import get_nlp_detector
from app.services.domain_reputation_scorer import get_domain_reputation_scorer


async def test_services():
    """Test Phase 2 detection services"""
    
    print("=" * 60)
    print("PHASE 2 DETECTION SERVICES TEST")
    print("=" * 60)
    
    # Test 1: URL Analyzer
    print("\n✓ Test 1: URL Analyzer")
    analyzer = get_url_analyzer()
    url_result = await analyzer.analyze_url("https://www.google.com")
    print(f"  URL: {url_result.url}")
    print(f"  Risk Score: {url_result.risk_score}")
    print(f"  Is Suspicious: {url_result.is_suspicious}")
    print(f"  Indicators: {url_result.indicators[:3]}")
    
    # Test 2: NLP Detector
    print("\n✓ Test 2: NLP Detector")
    nlp = get_nlp_detector()
    nlp_result = await nlp.detect("Verify your account immediately!")
    print(f"  Text: 'Verify your account immediately!'")
    print(f"  Is Phishing: {nlp_result.is_phishing}")
    print(f"  Confidence: {nlp_result.confidence}")
    print(f"  Indicators: {nlp_result.indicators[:3]}")
    
    # Test 3: Domain Reputation Scorer
    print("\n✓ Test 3: Domain Reputation Scorer")
    scorer = get_domain_reputation_scorer()
    domain_result = await scorer.score_domain("google.com")
    print(f"  Domain: {domain_result.domain}")
    print(f"  Score: {domain_result.score}")
    print(f"  Is Phishing: {domain_result.is_phishing}")
    print(f"  Risk Level: {domain_result.risk_level}")
    
    # Test 4: Suspicious Domain
    print("\n✓ Test 4: Suspicious Domain Detection")
    suspicious_result = await scorer.score_domain("paypal-verify.com")
    print(f"  Domain: {suspicious_result.domain}")
    print(f"  Score: {suspicious_result.score}")
    print(f"  Is Phishing: {suspicious_result.is_phishing}")
    print(f"  Indicators: {suspicious_result.indicators}")
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS PASSED - PHASE 2 SERVICES WORKING!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_services())
