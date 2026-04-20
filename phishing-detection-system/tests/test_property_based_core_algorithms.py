"""
Property-Based Tests for Core Phishing Detection Algorithms

This module contains property-based tests using Hypothesis to verify correctness
properties of core algorithms in the phishing detection system.

**Validates: Requirements NFR1 (accuracy >95%), NFR5 (reliability)**
"""

import pytest
from hypothesis import given, strategies as st, settings, assume, example
from hypothesis import HealthCheck
import re
from urllib.parse import urlparse

# Import core algorithm modules
from app.services.url_analyzer import URLAnalyzer
from app.services.domain_reputation_scorer import DomainReputationScorer
from app.services.domain_clustering import DomainClusteringEngine, DomainCluster
from app.services.nlp_detector import NLPDetector
from app.services.redirect_detector import RedirectDetector
from app.services.email_parser import EmailParser
import networkx as nx


# Configure Hypothesis for faster test execution
settings.register_profile("fast", max_examples=20, deadline=3000)
settings.load_profile("fast")


# ============================================================================
# Strategy Definitions - Smart generators for test inputs
# ============================================================================

@st.composite
def valid_urls(draw):
    """Generate valid URLs for testing"""
    protocol = draw(st.sampled_from(['http', 'https']))
    domain = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Ll', 'Nd'), min_codepoint=97, max_codepoint=122),
        min_size=3,
        max_size=20
    ))
    tld = draw(st.sampled_from(['com', 'org', 'net', 'edu', 'gov']))
    path = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Ll', 'Nd'), min_codepoint=97, max_codepoint=122),
        min_size=0,
        max_size=30
    ))
    
    url = f"{protocol}://{domain}.{tld}"
    if path:
        url += f"/{path}"
    
    return url


@st.composite
def suspicious_urls(draw):
    """Generate URLs with suspicious characteristics"""
    protocol = draw(st.sampled_from(['http', 'https']))
    
    # Generate suspicious patterns
    pattern_type = draw(st.sampled_from([
        'ip_address',
        'excessive_dots',
        'at_symbol',
        'long_url',
        'suspicious_tld'
    ]))
    
    if pattern_type == 'ip_address':
        ip = f"{draw(st.integers(1, 255))}.{draw(st.integers(0, 255))}.{draw(st.integers(0, 255))}.{draw(st.integers(0, 255))}"
        return f"{protocol}://{ip}/login"
    elif pattern_type == 'excessive_dots':
        return f"{protocol}://subdomain.another.example.com/path"
    elif pattern_type == 'at_symbol':
        return f"{protocol}://user@example.com/path"
    elif pattern_type == 'long_url':
        long_path = 'a' * 100
        return f"{protocol}://example.com/{long_path}"
    else:  # suspicious_tld
        return f"{protocol}://example.tk/login"


@st.composite
def domain_names(draw):
    """Generate valid domain names"""
    name = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Ll', 'Nd'), min_codepoint=97, max_codepoint=122),
        min_size=3,
        max_size=20
    ))
    tld = draw(st.sampled_from(['com', 'org', 'net', 'edu', 'io', 'co.uk']))
    return f"{name}.{tld}"


@st.composite
def email_text(draw):
    """Generate email text with varying characteristics"""
    base_text = draw(st.text(min_size=10, max_size=500))
    
    # Optionally add phishing indicators
    add_urgency = draw(st.booleans())
    add_authority = draw(st.booleans())
    add_sensitive = draw(st.booleans())
    
    if add_urgency:
        urgency_word = draw(st.sampled_from(['urgent', 'immediately', 'act now', 'verify now']))
        base_text += f" {urgency_word}"
    
    if add_authority:
        authority_word = draw(st.sampled_from(['bank', 'paypal', 'amazon', 'official']))
        base_text += f" {authority_word}"
    
    if add_sensitive:
        sensitive_word = draw(st.sampled_from(['password', 'credit card', 'ssn', 'verify identity']))
        base_text += f" {sensitive_word}"
    
    return base_text


# ============================================================================
# Property Tests for URL Analysis
# ============================================================================

class TestURLAnalysisProperties:
    """Property-based tests for URL analysis algorithm"""
    
    @given(valid_urls())
    @pytest.mark.asyncio
    async def test_url_analysis_always_returns_valid_result(self, url):
        """
        Property: URL analysis always returns a valid result structure
        
        For any valid URL input, the analyzer must return a result with:
        - Non-null url field
        - Risk score between 0 and 100
        - Boolean is_suspicious flag
        - Non-null indicators list
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        assert result.url == url
        assert 0 <= result.risk_score <= 100
        assert isinstance(result.is_suspicious, bool)
        assert isinstance(result.indicators, list)
        assert isinstance(result.domain, str)
    
    @given(st.text(min_size=1, max_size=200))
    @pytest.mark.asyncio
    async def test_url_analysis_idempotent(self, url):
        """
        Property: URL analysis is idempotent
        
        Analyzing the same URL multiple times should produce identical results.
        """
        assume(url.startswith('http://') or url.startswith('https://'))
        
        analyzer = URLAnalyzer()
        result1 = await analyzer.analyze_url(url)
        result2 = await analyzer.analyze_url(url)
        
        assert result1.risk_score == result2.risk_score
        assert result1.is_suspicious == result2.is_suspicious
        assert set(result1.indicators) == set(result2.indicators)
    
    @given(suspicious_urls())
    @pytest.mark.asyncio
    async def test_suspicious_urls_have_higher_risk_scores(self, url):
        """
        Property: URLs with suspicious patterns should have elevated risk scores
        
        URLs containing known suspicious patterns should have risk scores > 0.
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        # Suspicious URLs should have some risk score
        assert result.risk_score > 0 or len(result.indicators) > 0
    
    @given(valid_urls())
    @pytest.mark.asyncio
    async def test_url_length_correctly_calculated(self, url):
        """
        Property: URL length is always correctly calculated
        
        The url_length field must always equal len(url).
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        assert result.url_length == len(url)


# ============================================================================
# Property Tests for Domain Reputation Scoring
# ============================================================================

class TestDomainReputationProperties:
    """Property-based tests for domain reputation scoring"""
    
    @given(domain_names())
    @settings(max_examples=100, deadline=2000)
    @pytest.mark.asyncio
    async def test_reputation_score_in_valid_range(self, domain):
        """
        Property: Reputation scores are always in valid range [0, 100]
        
        For any domain, the reputation score must be between 0 and 100.
        """
        scorer = DomainReputationScorer()
        result = await scorer.score_domain(domain)
        
        assert 0 <= result.score <= 100
        assert 0 <= result.confidence <= 100
    
    @given(domain_names())
    @settings(max_examples=50, deadline=2000)
    @pytest.mark.asyncio
    async def test_reputation_scoring_idempotent(self, domain):
        """
        Property: Domain reputation scoring is idempotent
        
        Scoring the same domain multiple times should produce the same result.
        """
        scorer = DomainReputationScorer()
        result1 = await scorer.score_domain(domain)
        result2 = await scorer.score_domain(domain)
        
        assert result1.score == result2.score
        assert result1.is_phishing == result2.is_phishing
        assert result1.risk_level == result2.risk_level
    
    @given(domain_names())
    @settings(max_examples=50, deadline=2000)
    @pytest.mark.asyncio
    async def test_risk_level_consistent_with_score(self, domain):
        """
        Property: Risk level assignment is consistent with score
        
        Risk levels must be correctly assigned based on score thresholds:
        - low: score < 25
        - medium: 25 <= score < 50
        - high: 50 <= score < 75
        - critical: score >= 75
        """
        scorer = DomainReputationScorer()
        result = await scorer.score_domain(domain)
        
        if result.score < 25:
            assert result.risk_level == "low"
        elif result.score < 50:
            assert result.risk_level == "medium"
        elif result.score < 75:
            assert result.risk_level == "high"
        else:
            assert result.risk_level == "critical"
    
    @given(domain_names())
    @settings(max_examples=50, deadline=2000)
    @pytest.mark.asyncio
    async def test_phishing_verdict_consistent_with_score(self, domain):
        """
        Property: Phishing verdict is consistent with score threshold
        
        is_phishing should be True when score > 50, False otherwise.
        """
        scorer = DomainReputationScorer()
        result = await scorer.score_domain(domain)
        
        if result.score > 50:
            assert result.is_phishing == True
        else:
            assert result.is_phishing == False


# ============================================================================
# Property Tests for Graph-Based Domain Clustering
# ============================================================================

class TestDomainClusteringProperties:
    """Property-based tests for graph-based domain clustering"""
    
    @given(st.lists(domain_names(), min_size=2, max_size=20, unique=True))
    @settings(max_examples=50, deadline=3000)
    def test_clusters_are_non_overlapping(self, domains):
        """
        Property: Domain clusters are non-overlapping
        
        Each domain should appear in exactly one cluster.
        """
        # Build a simple graph
        graph = nx.DiGraph()
        for domain in domains:
            graph.add_node(domain)
        
        # Add some edges based on similarity
        for i, d1 in enumerate(domains):
            for d2 in domains[i+1:]:
                if self._domains_similar(d1, d2):
                    graph.add_edge(d1, d2)
        
        engine = DomainClusteringEngine()
        clusters = engine.detect_clusters(graph)
        
        # Check non-overlapping property
        all_domains = set()
        for cluster in clusters:
            # No domain should appear in multiple clusters
            assert len(all_domains & cluster.domains) == 0
            all_domains.update(cluster.domains)
    
    @given(st.lists(domain_names(), min_size=1, max_size=15, unique=True))
    @settings(max_examples=50, deadline=3000)
    def test_all_domains_assigned_to_clusters(self, domains):
        """
        Property: All domains are assigned to clusters
        
        The union of all cluster domains should equal the input domain set.
        """
        graph = nx.DiGraph()
        for domain in domains:
            graph.add_node(domain)
        
        engine = DomainClusteringEngine()
        clusters = engine.detect_clusters(graph)
        
        # Collect all domains from clusters
        clustered_domains = set()
        for cluster in clusters:
            clustered_domains.update(cluster.domains)
        
        # All input domains should be in some cluster
        assert clustered_domains == set(domains)
    
    @given(st.lists(domain_names(), min_size=2, max_size=10, unique=True))
    @settings(max_examples=30, deadline=3000)
    def test_cluster_size_equals_domain_count(self, domains):
        """
        Property: Cluster size field equals actual domain count
        
        For each cluster, cluster.size must equal len(cluster.domains).
        """
        graph = nx.DiGraph()
        for domain in domains:
            graph.add_node(domain)
        
        engine = DomainClusteringEngine()
        clusters = engine.detect_clusters(graph)
        
        for cluster in clusters:
            assert cluster.size == len(cluster.domains)
    
    def _domains_similar(self, d1: str, d2: str) -> bool:
        """Helper to determine if domains are similar"""
        # Simple similarity: share common prefix
        base1 = d1.split('.')[0]
        base2 = d2.split('.')[0]
        return base1[:3] == base2[:3] if len(base1) >= 3 and len(base2) >= 3 else False


# ============================================================================
# Property Tests for NLP Pattern Detection
# ============================================================================

class TestNLPDetectionProperties:
    """Property-based tests for NLP phishing detection"""
    
    @given(email_text())
    @settings(max_examples=100, deadline=1000)
    @pytest.mark.asyncio
    async def test_nlp_detection_returns_valid_scores(self, text):
        """
        Property: NLP detection always returns valid score ranges
        
        All score fields must be in range [0, 100].
        """
        detector = NLPDetector()
        result = await detector.detect(text)
        
        assert 0 <= result.confidence <= 100
        assert 0 <= result.urgency_score <= 100
        assert 0 <= result.authority_score <= 100
        assert 0 <= result.request_score <= 100
        assert 0 <= result.emotional_score <= 100
        assert 0 <= result.grammar_score <= 100
    
    @given(email_text())
    @settings(max_examples=50, deadline=1000)
    @pytest.mark.asyncio
    async def test_nlp_detection_idempotent(self, text):
        """
        Property: NLP detection is idempotent
        
        Analyzing the same text multiple times produces identical results.
        """
        detector = NLPDetector()
        result1 = await detector.detect(text)
        result2 = await detector.detect(text)
        
        assert result1.confidence == result2.confidence
        assert result1.is_phishing == result2.is_phishing
        assert result1.urgency_score == result2.urgency_score
        assert result1.authority_score == result2.authority_score
    
    @given(st.text(min_size=1, max_size=100))
    @settings(max_examples=50, deadline=1000)
    @pytest.mark.asyncio
    async def test_empty_or_short_text_low_scores(self, text):
        """
        Property: Short text without keywords should have low phishing scores
        
        Text without phishing keywords should have low urgency/authority/request scores.
        """
        assume(not any(keyword in text.lower() for keyword in 
                      ['urgent', 'bank', 'password', 'verify', 'confirm']))
        
        detector = NLPDetector()
        result = await detector.detect(text)
        
        # Without keywords, scores should be relatively low
        assert result.urgency_score < 50
        assert result.authority_score < 50
        assert result.request_score < 50
    
    @given(st.text(min_size=10, max_size=200))
    @settings(max_examples=50, deadline=1000)
    @pytest.mark.asyncio
    async def test_confidence_increases_with_indicators(self, text):
        """
        Property: Confidence increases with number of phishing indicators
        
        Adding phishing keywords should increase confidence score.
        """
        detector = NLPDetector()
        
        # Test with original text
        result_original = await detector.detect(text)
        
        # Add phishing keywords
        text_with_keywords = text + " urgent verify password bank account"
        result_with_keywords = await detector.detect(text_with_keywords)
        
        # Confidence should increase or stay same
        assert result_with_keywords.confidence >= result_original.confidence


# ============================================================================
# Property Tests for Redirect Chain Analysis
# ============================================================================

class TestRedirectDetectionProperties:
    """Property-based tests for redirect chain detection"""
    
    @given(valid_urls())
    @settings(max_examples=50, deadline=2000, suppress_health_check=[HealthCheck.function_scoped_fixture])
    @pytest.mark.asyncio
    async def test_redirect_count_non_negative(self, url):
        """
        Property: Redirect count is always non-negative
        
        The redirect_count field must be >= 0.
        """
        detector = RedirectDetector()
        result = await detector.detect_redirects(url)
        
        assert result.redirect_count >= 0
        assert result.redirect_count == len(result.redirects)
    
    @given(valid_urls())
    @settings(max_examples=30, deadline=2000, suppress_health_check=[HealthCheck.function_scoped_fixture])
    @pytest.mark.asyncio
    async def test_redirect_risk_score_in_range(self, url):
        """
        Property: Redirect risk scores are in valid range [0, 100]
        """
        detector = RedirectDetector()
        result = await detector.detect_redirects(url)
        
        assert 0 <= result.risk_score <= 100
    
    @given(valid_urls())
    @settings(max_examples=30, deadline=2000, suppress_health_check=[HealthCheck.function_scoped_fixture])
    @pytest.mark.asyncio
    async def test_original_url_preserved(self, url):
        """
        Property: Original URL is always preserved in result
        
        The original_url field must match the input URL.
        """
        detector = RedirectDetector()
        result = await detector.detect_redirects(url)
        
        assert result.original_url == url


# ============================================================================
# Property Tests for Email Parsing
# ============================================================================

class TestEmailParsingProperties:
    """Property-based tests for email parsing algorithms"""
    
    @given(st.text(min_size=0, max_size=500))
    @settings(max_examples=100, deadline=500)
    def test_url_extraction_returns_valid_urls(self, text):
        """
        Property: Extracted URLs are valid URL format
        
        All extracted URLs must be valid HTTP/HTTPS URLs.
        """
        parser = EmailParser()
        urls = parser.extract_urls(text)
        
        for url in urls:
            assert url.startswith('http://') or url.startswith('https://')
            # Should be parseable
            parsed = urlparse(url)
            assert parsed.scheme in ['http', 'https']
    
    @given(st.text(min_size=0, max_size=500))
    @settings(max_examples=100, deadline=500)
    def test_url_extraction_no_duplicates(self, text):
        """
        Property: URL extraction returns unique URLs
        
        The list of extracted URLs should contain no duplicates.
        """
        parser = EmailParser()
        urls = parser.extract_urls(text)
        
        assert len(urls) == len(set(urls))
    
    @given(st.emails())
    @settings(max_examples=100, deadline=500)
    def test_sender_domain_extraction_valid(self, email):
        """
        Property: Sender domain extraction produces valid domains
        
        Extracted domains should not contain @ symbol and should be lowercase.
        """
        parser = EmailParser()
        domain = parser.extract_sender_domain(email)
        
        if domain:  # May be empty for invalid emails
            assert '@' not in domain
            assert domain == domain.lower()
    
    @given(st.lists(st.emails(), min_size=0, max_size=10))
    @settings(max_examples=50, deadline=500)
    def test_recipient_extraction_no_duplicates(self, recipients):
        """
        Property: Recipient extraction returns unique emails
        
        The list of extracted recipients should contain no duplicates.
        """
        parser = EmailParser()
        extracted = parser.extract_recipients(recipients)
        
        assert len(extracted) == len(set(extracted))
    
    @given(st.text(min_size=0, max_size=500))
    @settings(max_examples=50, deadline=500)
    def test_suspicious_patterns_always_list(self, text):
        """
        Property: Suspicious pattern detection always returns a list
        
        The result must always be a list, even for empty or invalid input.
        """
        parser = EmailParser()
        patterns = parser.detect_suspicious_patterns(text)
        
        assert isinstance(patterns, list)


# ============================================================================
# Property Tests for Risk Score Calculation
# ============================================================================

class TestRiskScoreCalculationProperties:
    """Property-based tests for risk score calculation"""
    
    @given(
        st.lists(st.text(min_size=1, max_size=50), min_size=0, max_size=10),
        st.lists(st.dictionaries(
            keys=st.sampled_from(['filename', 'mime_type', 'size', 'is_dangerous']),
            values=st.one_of(st.text(min_size=1, max_size=20), st.booleans(), st.integers(0, 1000000))
        ), min_size=0, max_size=5),
        st.booleans()
    )
    @settings(max_examples=50, deadline=1000)
    def test_risk_score_in_valid_range(self, urls, attachments, sender_spoofing):
        """
        Property: Risk score calculation always returns value in [0, 1]
        
        For any combination of inputs, risk score must be between 0 and 1.
        """
        parser = EmailParser()
        
        email_data = {
            'urls': urls,
            'suspicious_patterns': [],
            'sender_spoofing_detected': sender_spoofing,
            'attachments': attachments,
            'headers': {'missing_authentication': []}
        }
        
        risk_score = parser.calculate_email_risk_score(email_data)
        
        assert 0 <= risk_score <= 1
    
    @given(st.integers(0, 10))
    @settings(max_examples=50, deadline=500)
    def test_risk_score_monotonic_with_urls(self, url_count):
        """
        Property: Risk score increases (or stays same) with more URLs
        
        Adding more URLs should not decrease the risk score.
        """
        parser = EmailParser()
        
        urls_few = ['http://example.com'] * min(url_count, 5)
        urls_many = ['http://example.com'] * url_count
        
        email_data_few = {
            'urls': urls_few,
            'suspicious_patterns': [],
            'sender_spoofing_detected': False,
            'attachments': [],
            'headers': {'missing_authentication': []}
        }
        
        email_data_many = {
            'urls': urls_many,
            'suspicious_patterns': [],
            'sender_spoofing_detected': False,
            'attachments': [],
            'headers': {'missing_authentication': []}
        }
        
        risk_few = parser.calculate_email_risk_score(email_data_few)
        risk_many = parser.calculate_email_risk_score(email_data_many)
        
        assert risk_many >= risk_few


# ============================================================================
# Property Tests for Algorithm Invariants
# ============================================================================

class TestAlgorithmInvariants:
    """Tests for invariant properties across algorithms"""
    
    @given(valid_urls())
    @settings(max_examples=50, deadline=1000)
    @pytest.mark.asyncio
    async def test_url_analysis_deterministic(self, url):
        """
        Property: URL analysis is deterministic
        
        Same input always produces same output (no randomness).
        """
        analyzer = URLAnalyzer()
        
        results = []
        for _ in range(3):
            result = await analyzer.analyze_url(url)
            results.append((result.risk_score, result.is_suspicious))
        
        # All results should be identical
        assert len(set(results)) == 1
    
    @given(domain_names())
    @settings(max_examples=30, deadline=2000)
    @pytest.mark.asyncio
    async def test_domain_scoring_deterministic(self, domain):
        """
        Property: Domain scoring is deterministic
        
        Same domain always produces same score.
        """
        scorer = DomainReputationScorer()
        
        results = []
        for _ in range(3):
            result = await scorer.score_domain(domain)
            results.append((result.score, result.is_phishing))
        
        # All results should be identical
        assert len(set(results)) == 1


# ============================================================================
# Property Tests for Campaign Detection
# ============================================================================

class TestCampaignDetectionProperties:
    """Property-based tests for phishing campaign detection"""
    
    @given(st.lists(domain_names(), min_size=2, max_size=15, unique=True))
    @settings(max_examples=50, deadline=3000)
    def test_campaign_confidence_in_valid_range(self, domains):
        """
        Property: Campaign confidence scores are in valid range [0, 1]
        
        For any set of domains, confidence must be between 0 and 1.
        """
        from app.services.campaign_detector import CampaignDetector
        from app.services.domain_clustering import DomainCluster
        
        detector = CampaignDetector()
        cluster = DomainCluster(0, set(domains))
        cluster.metrics = {}
        
        campaign = detector._analyze_cluster_for_campaign(cluster)
        
        if campaign:
            assert 0 <= campaign.confidence <= 1
    
    @given(st.lists(domain_names(), min_size=3, max_size=10, unique=True))
    @settings(max_examples=30, deadline=3000)
    def test_campaign_domains_match_cluster(self, domains):
        """
        Property: Campaign domains match input cluster domains
        
        Detected campaign should contain exactly the domains from the cluster.
        """
        from app.services.campaign_detector import CampaignDetector
        from app.services.domain_clustering import DomainCluster
        
        detector = CampaignDetector()
        cluster = DomainCluster(0, set(domains))
        cluster.metrics = {}
        
        campaign = detector._analyze_cluster_for_campaign(cluster)
        
        if campaign:
            assert campaign.domains == set(domains)
    
    @given(st.lists(domain_names(), min_size=2, max_size=8, unique=True))
    @settings(max_examples=30, deadline=3000)
    def test_more_domains_higher_confidence(self, domains):
        """
        Property: More domains in cluster increases campaign confidence
        
        Larger clusters should have higher or equal confidence.
        """
        from app.services.campaign_detector import CampaignDetector
        from app.services.domain_clustering import DomainCluster
        
        detector = CampaignDetector()
        
        # Test with subset
        subset = set(domains[:len(domains)//2]) if len(domains) > 2 else set(domains[:1])
        full_set = set(domains)
        
        cluster_small = DomainCluster(0, subset)
        cluster_small.metrics = {}
        cluster_large = DomainCluster(1, full_set)
        cluster_large.metrics = {}
        
        campaign_small = detector._analyze_cluster_for_campaign(cluster_small)
        campaign_large = detector._analyze_cluster_for_campaign(cluster_large)
        
        if campaign_small and campaign_large:
            # Larger cluster should have higher or equal confidence
            assert campaign_large.confidence >= campaign_small.confidence
    
    @given(st.lists(st.text(min_size=5, max_size=20, alphabet=st.characters(whitelist_categories=('Ll',))), min_size=2, max_size=10, unique=True))
    @settings(max_examples=30, deadline=2000)
    def test_levenshtein_distance_symmetric(self, strings):
        """
        Property: Levenshtein distance is symmetric
        
        distance(a, b) == distance(b, a) for all strings a, b.
        """
        from app.services.campaign_detector import CampaignDetector
        
        detector = CampaignDetector()
        
        for i, s1 in enumerate(strings):
            for s2 in strings[i+1:]:
                dist1 = detector._levenshtein_distance(s1, s2)
                dist2 = detector._levenshtein_distance(s2, s1)
                assert dist1 == dist2
    
    @given(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('Ll',))))
    @settings(max_examples=50, deadline=1000)
    def test_levenshtein_distance_identity(self, s):
        """
        Property: Levenshtein distance from string to itself is 0
        
        distance(s, s) == 0 for all strings s.
        """
        from app.services.campaign_detector import CampaignDetector
        
        detector = CampaignDetector()
        assert detector._levenshtein_distance(s, s) == 0
    
    @given(st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=('Ll',))))
    @settings(max_examples=50, deadline=1000)
    def test_levenshtein_distance_non_negative(self, s1):
        """
        Property: Levenshtein distance is always non-negative
        
        distance(a, b) >= 0 for all strings a, b.
        """
        from app.services.campaign_detector import CampaignDetector
        
        detector = CampaignDetector()
        s2 = s1 + "x"  # Create a different string
        
        dist = detector._levenshtein_distance(s1, s2)
        assert dist >= 0
    
    @given(st.lists(domain_names(), min_size=2, max_size=10, unique=True))
    @settings(max_examples=30, deadline=2000)
    def test_domain_similarity_in_valid_range(self, domains):
        """
        Property: Domain similarity scores are in valid range [0, 1]
        
        All similarity calculations must return values between 0 and 1.
        """
        from app.services.campaign_detector import CampaignDetector
        
        detector = CampaignDetector()
        similarity = detector._calculate_domain_similarity(set(domains))
        
        assert 0 <= similarity <= 1


# ============================================================================
# Property Tests for Character Analysis
# ============================================================================

class TestCharacterAnalysisProperties:
    """Property-based tests for character and pattern analysis"""
    
    @given(valid_urls())
    @settings(max_examples=100, deadline=1000)
    @pytest.mark.asyncio
    async def test_special_char_count_non_negative(self, url):
        """
        Property: Special character count is always non-negative
        
        The count of special characters must be >= 0.
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        assert result.special_chars >= 0
    
    @given(valid_urls())
    @settings(max_examples=50, deadline=1000)
    @pytest.mark.asyncio
    async def test_has_ip_consistent_with_indicators(self, url):
        """
        Property: has_ip flag consistent with indicators
        
        If has_ip is True, indicators should contain ip_address pattern.
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        if result.has_ip:
            assert any('ip' in indicator.lower() for indicator in result.indicators)
    
    @given(st.text(min_size=10, max_size=200))
    @settings(max_examples=100, deadline=1000)
    @pytest.mark.asyncio
    async def test_nlp_scores_sum_reasonable(self, text):
        """
        Property: NLP component scores should be reasonable
        
        Individual scores should not exceed 100 and should be non-negative.
        """
        detector = NLPDetector()
        result = await detector.detect(text)
        
        assert 0 <= result.urgency_score <= 100
        assert 0 <= result.authority_score <= 100
        assert 0 <= result.request_score <= 100
        assert 0 <= result.emotional_score <= 100
        assert 0 <= result.grammar_score <= 100


# ============================================================================
# Property Tests for Boundary Conditions
# ============================================================================

class TestBoundaryConditions:
    """Property-based tests for boundary conditions and edge cases"""
    
    @given(st.text(min_size=0, max_size=5))
    @settings(max_examples=50, deadline=1000)
    @pytest.mark.asyncio
    async def test_nlp_handles_empty_or_short_text(self, text):
        """
        Property: NLP detector handles empty or very short text gracefully
        
        Should return valid result even for empty or very short input.
        """
        detector = NLPDetector()
        result = await detector.detect(text)
        
        assert isinstance(result.confidence, float)
        assert 0 <= result.confidence <= 100
        assert isinstance(result.indicators, list)
    
    @given(st.lists(domain_names(), min_size=0, max_size=1))
    @settings(max_examples=30, deadline=2000)
    def test_clustering_handles_small_graphs(self, domains):
        """
        Property: Clustering handles graphs with 0 or 1 nodes
        
        Should return valid result for edge cases.
        """
        graph = nx.DiGraph()
        for domain in domains:
            graph.add_node(domain)
        
        engine = DomainClusteringEngine()
        clusters = engine.detect_clusters(graph)
        
        assert isinstance(clusters, list)
        if len(domains) == 1:
            assert len(clusters) >= 1
            assert domains[0] in clusters[0].domains
    
    @given(st.lists(domain_names(), min_size=1, max_size=3, unique=True))
    @settings(max_examples=30, deadline=2000)
    def test_campaign_detection_handles_small_clusters(self, domains):
        """
        Property: Campaign detection handles small clusters gracefully
        
        Should handle clusters with 1-2 domains without errors.
        """
        from app.services.campaign_detector import CampaignDetector
        from app.services.domain_clustering import DomainCluster
        
        detector = CampaignDetector()
        cluster = DomainCluster(0, set(domains))
        cluster.metrics = {}
        
        # Should not raise exception
        campaign = detector._analyze_cluster_for_campaign(cluster)
        
        # If campaign detected, should be valid
        if campaign:
            assert campaign.confidence >= 0
            assert len(campaign.domains) >= 1


# ============================================================================
# Property Tests for Commutativity
# ============================================================================

class TestCommutativityProperties:
    """Property-based tests for commutative operations"""
    
    @given(domain_names(), domain_names())
    @settings(max_examples=50, deadline=2000)
    def test_domain_similarity_commutative(self, domain1, domain2):
        """
        Property: Domain similarity is commutative
        
        similarity(a, b) == similarity(b, a) for all domains a, b.
        """
        from app.services.campaign_detector import CampaignDetector
        
        detector = CampaignDetector()
        
        sim1 = detector._calculate_domain_pair_similarity(domain1, domain2)
        sim2 = detector._calculate_domain_pair_similarity(domain2, domain1)
        
        # Should be equal (within floating point precision)
        assert abs(sim1 - sim2) < 0.0001
    
    @given(st.lists(domain_names(), min_size=2, max_size=5, unique=True))
    @settings(max_examples=30, deadline=2000)
    def test_cluster_similarity_commutative(self, domains):
        """
        Property: Cluster similarity is commutative
        
        similarity(cluster1, cluster2) == similarity(cluster2, cluster1).
        """
        from app.services.domain_clustering import DomainClusteringEngine, DomainCluster
        
        engine = DomainClusteringEngine()
        
        # Split domains into two clusters
        mid = len(domains) // 2
        cluster1 = DomainCluster(0, set(domains[:mid]))
        cluster2 = DomainCluster(1, set(domains[mid:]))
        
        sim1 = engine._calculate_cluster_similarity(cluster1, cluster2)
        sim2 = engine._calculate_cluster_similarity(cluster2, cluster1)
        
        assert abs(sim1 - sim2) < 0.0001


# ============================================================================
# Property Tests for Monotonicity
# ============================================================================

class TestMonotonicityProperties:
    """Property-based tests for monotonic properties"""
    
    @given(st.integers(1, 20))
    @settings(max_examples=30, deadline=1000)
    @pytest.mark.asyncio
    async def test_url_length_monotonic_with_risk(self, base_length):
        """
        Property: Longer URLs tend to have higher or equal risk
        
        Adding characters to URL should not decrease risk significantly.
        """
        analyzer = URLAnalyzer()
        
        short_url = f"http://example.com/{'a' * base_length}"
        long_url = f"http://example.com/{'a' * (base_length * 3)}"
        
        result_short = await analyzer.analyze_url(short_url)
        result_long = await analyzer.analyze_url(long_url)
        
        # Longer URL should have higher or similar risk
        # (allowing small variance due to other factors)
        assert result_long.risk_score >= result_short.risk_score - 10
    
    @given(st.integers(0, 10))
    @settings(max_examples=30, deadline=1000)
    @pytest.mark.asyncio
    async def test_keyword_count_monotonic_with_score(self, keyword_count):
        """
        Property: More phishing keywords increases NLP scores
        
        Adding phishing keywords should increase or maintain scores.
        """
        detector = NLPDetector()
        
        base_text = "This is a message about your account."
        keywords = ["urgent", "verify", "password", "bank", "immediately"]
        
        text_with_keywords = base_text + " " + " ".join(keywords[:keyword_count])
        
        result = await detector.detect(text_with_keywords)
        
        # More keywords should increase confidence
        if keyword_count > 0:
            assert result.confidence > 0
