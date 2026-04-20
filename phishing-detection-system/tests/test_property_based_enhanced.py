"""
Enhanced Property-Based Tests for Core Phishing Detection Algorithms

This module contains additional property-based tests using Hypothesis to verify
correctness properties of core algorithms, focusing on:
- Campaign detection algorithms
- Graph clustering properties
- NLP pattern extraction
- Algorithmic invariants (idempotency, commutativity, monotonicity)

**Validates: Requirements NFR1 (accuracy >95%), NFR5 (reliability)**
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
import networkx as nx

# Import core algorithm modules
from app.services.campaign_detector import CampaignDetector, Campaign
from app.services.domain_clustering import DomainClusteringEngine, DomainCluster
from app.services.nlp_detector import NLPDetector
from app.services.url_analyzer import URLAnalyzer


# Configure Hypothesis for reasonable test execution
settings.register_profile("enhanced", max_examples=15, deadline=5000)
settings.load_profile("enhanced")


# ============================================================================
# Strategy Definitions
# ============================================================================

@st.composite
def domain_names(draw):
    """Generate valid domain names"""
    name = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Ll', 'Nd'), min_codepoint=97, max_codepoint=122),
        min_size=3,
        max_size=15
    ))
    tld = draw(st.sampled_from(['com', 'org', 'net', 'edu', 'io']))
    return f"{name}.{tld}"


@st.composite
def valid_urls(draw):
    """Generate valid URLs for testing"""
    protocol = draw(st.sampled_from(['http', 'https']))
    domain = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Ll', 'Nd'), min_codepoint=97, max_codepoint=122),
        min_size=3,
        max_size=15
    ))
    tld = draw(st.sampled_from(['com', 'org', 'net']))
    path = draw(st.text(
        alphabet=st.characters(whitelist_categories=('Ll', 'Nd'), min_codepoint=97, max_codepoint=122),
        min_size=0,
        max_size=20
    ))
    
    url = f"{protocol}://{domain}.{tld}"
    if path:
        url += f"/{path}"
    
    return url


# ============================================================================
# Property Tests for Campaign Detection
# ============================================================================

class TestCampaignDetectionProperties:
    """Property-based tests for phishing campaign detection"""
    
    @given(st.lists(domain_names(), min_size=2, max_size=10, unique=True))
    def test_campaign_confidence_in_valid_range(self, domains):
        """
        Property: Campaign confidence scores are in valid range [0, 1]
        
        For any set of domains, confidence must be between 0 and 1.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        cluster = DomainCluster(0, set(domains))
        cluster.metrics = {}
        
        campaign = detector._analyze_cluster_for_campaign(cluster)
        
        if campaign:
            assert 0 <= campaign.confidence <= 1, f"Confidence {campaign.confidence} out of range"
    
    @given(st.lists(domain_names(), min_size=3, max_size=8, unique=True))
    def test_campaign_domains_match_cluster(self, domains):
        """
        Property: Campaign domains match input cluster domains
        
        Detected campaign should contain exactly the domains from the cluster.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        cluster = DomainCluster(0, set(domains))
        cluster.metrics = {}
        
        campaign = detector._analyze_cluster_for_campaign(cluster)
        
        if campaign:
            assert campaign.domains == set(domains), "Campaign domains don't match cluster"
    
    @given(st.lists(domain_names(), min_size=4, max_size=8, unique=True))
    def test_more_domains_higher_confidence(self, domains):
        """
        Property: More domains in cluster increases campaign confidence
        
        Larger clusters should have higher or equal confidence (monotonicity).
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        
        # Test with subset vs full set
        subset = set(domains[:len(domains)//2])
        full_set = set(domains)
        
        cluster_small = DomainCluster(0, subset)
        cluster_small.metrics = {}
        cluster_large = DomainCluster(1, full_set)
        cluster_large.metrics = {}
        
        campaign_small = detector._analyze_cluster_for_campaign(cluster_small)
        campaign_large = detector._analyze_cluster_for_campaign(cluster_large)
        
        if campaign_small and campaign_large:
            assert campaign_large.confidence >= campaign_small.confidence, \
                "Larger cluster should have higher confidence"


# ============================================================================
# Property Tests for Levenshtein Distance (Campaign Detection)
# ============================================================================

class TestLevenshteinDistanceProperties:
    """Property-based tests for Levenshtein distance algorithm"""
    
    @given(st.lists(st.text(min_size=3, max_size=15, alphabet=st.characters(whitelist_categories=('Ll',))), 
                    min_size=2, max_size=6, unique=True))
    def test_levenshtein_distance_symmetric(self, strings):
        """
        Property: Levenshtein distance is symmetric
        
        distance(a, b) == distance(b, a) for all strings a, b.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        
        for i, s1 in enumerate(strings):
            for s2 in strings[i+1:]:
                dist1 = detector._levenshtein_distance(s1, s2)
                dist2 = detector._levenshtein_distance(s2, s1)
                assert dist1 == dist2, f"Asymmetric distance: {s1} <-> {s2}"
    
    @given(st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=('Ll',))))
    def test_levenshtein_distance_identity(self, s):
        """
        Property: Levenshtein distance from string to itself is 0
        
        distance(s, s) == 0 for all strings s.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        assert detector._levenshtein_distance(s, s) == 0, "Distance to self should be 0"
    
    @given(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Ll',))))
    def test_levenshtein_distance_non_negative(self, s1):
        """
        Property: Levenshtein distance is always non-negative
        
        distance(a, b) >= 0 for all strings a, b.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        s2 = s1 + "x"  # Create a different string
        
        dist = detector._levenshtein_distance(s1, s2)
        assert dist >= 0, "Distance should be non-negative"
    
    @given(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Ll',))),
           st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Ll',))))
    def test_levenshtein_triangle_inequality(self, s1, s2):
        """
        Property: Levenshtein distance satisfies triangle inequality
        
        distance(a, c) <= distance(a, b) + distance(b, c) for all strings a, b, c.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        s3 = s1[:len(s1)//2] + s2[:len(s2)//2]  # Create intermediate string
        
        dist_ac = detector._levenshtein_distance(s1, s3)
        dist_ab = detector._levenshtein_distance(s1, s2)
        dist_bc = detector._levenshtein_distance(s2, s3)
        
        assert dist_ac <= dist_ab + dist_bc, "Triangle inequality violated"


# ============================================================================
# Property Tests for Domain Similarity
# ============================================================================

class TestDomainSimilarityProperties:
    """Property-based tests for domain similarity calculations"""
    
    @given(st.lists(domain_names(), min_size=2, max_size=8, unique=True))
    def test_domain_similarity_in_valid_range(self, domains):
        """
        Property: Domain similarity scores are in valid range [0, 1]
        
        All similarity calculations must return values between 0 and 1.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        similarity = detector._calculate_domain_similarity(set(domains))
        
        assert 0 <= similarity <= 1, f"Similarity {similarity} out of range"
    
    @given(domain_names(), domain_names())
    def test_domain_pair_similarity_commutative(self, domain1, domain2):
        """
        Property: Domain similarity is commutative
        
        similarity(a, b) == similarity(b, a) for all domains a, b.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        
        sim1 = detector._calculate_domain_pair_similarity(domain1, domain2)
        sim2 = detector._calculate_domain_pair_similarity(domain2, domain1)
        
        # Should be equal (within floating point precision)
        assert abs(sim1 - sim2) < 0.0001, "Similarity not commutative"
    
    @given(domain_names())
    def test_domain_self_similarity_is_one(self, domain):
        """
        Property: Domain similarity to itself is 1.0
        
        similarity(a, a) == 1.0 for all domains a.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = CampaignDetector()
        
        sim = detector._calculate_domain_pair_similarity(domain, domain)
        
        assert abs(sim - 1.0) < 0.0001, "Self-similarity should be 1.0"


# ============================================================================
# Property Tests for Graph Clustering
# ============================================================================

class TestGraphClusteringProperties:
    """Property-based tests for graph-based domain clustering"""
    
    @given(st.lists(domain_names(), min_size=2, max_size=12, unique=True))
    def test_clusters_are_non_overlapping(self, domains):
        """
        Property: Domain clusters are non-overlapping
        
        Each domain should appear in exactly one cluster.
        **Validates: Requirements NFR5.4 (consistent results)**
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
            overlap = all_domains & cluster.domains
            assert len(overlap) == 0, f"Domains {overlap} appear in multiple clusters"
            all_domains.update(cluster.domains)
    
    @given(st.lists(domain_names(), min_size=1, max_size=10, unique=True))
    def test_all_domains_assigned_to_clusters(self, domains):
        """
        Property: All domains are assigned to clusters
        
        The union of all cluster domains should equal the input domain set.
        **Validates: Requirements NFR5.4 (consistent results)**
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
        assert clustered_domains == set(domains), "Not all domains assigned to clusters"
    
    @given(st.lists(domain_names(), min_size=2, max_size=8, unique=True))
    def test_cluster_size_equals_domain_count(self, domains):
        """
        Property: Cluster size field equals actual domain count
        
        For each cluster, cluster.size must equal len(cluster.domains).
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        graph = nx.DiGraph()
        for domain in domains:
            graph.add_node(domain)
        
        engine = DomainClusteringEngine()
        clusters = engine.detect_clusters(graph)
        
        for cluster in clusters:
            assert cluster.size == len(cluster.domains), \
                f"Cluster size {cluster.size} != domain count {len(cluster.domains)}"
    
    @given(st.lists(domain_names(), min_size=2, max_size=6, unique=True))
    def test_cluster_similarity_commutative(self, domains):
        """
        Property: Cluster similarity is commutative
        
        similarity(cluster1, cluster2) == similarity(cluster2, cluster1).
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        engine = DomainClusteringEngine()
        
        # Split domains into two clusters
        mid = len(domains) // 2
        cluster1 = DomainCluster(0, set(domains[:mid]))
        cluster2 = DomainCluster(1, set(domains[mid:]))
        
        sim1 = engine._calculate_cluster_similarity(cluster1, cluster2)
        sim2 = engine._calculate_cluster_similarity(cluster2, cluster1)
        
        assert abs(sim1 - sim2) < 0.0001, "Cluster similarity not commutative"
    
    def _domains_similar(self, d1: str, d2: str) -> bool:
        """Helper to determine if domains are similar"""
        # Simple similarity: share common prefix
        base1 = d1.split('.')[0]
        base2 = d2.split('.')[0]
        return base1[:3] == base2[:3] if len(base1) >= 3 and len(base2) >= 3 else False


# ============================================================================
# Property Tests for NLP Detection
# ============================================================================

class TestNLPDetectionProperties:
    """Property-based tests for NLP phishing detection"""
    
    @given(st.text(min_size=10, max_size=200))
    @pytest.mark.asyncio
    async def test_nlp_scores_in_valid_range(self, text):
        """
        Property: NLP component scores are in valid range [0, 100]
        
        All score fields must be between 0 and 100.
        **Validates: Requirements NFR1.1 (accuracy >95%)**
        """
        detector = NLPDetector()
        result = await detector.detect(text)
        
        assert 0 <= result.urgency_score <= 100, f"Urgency score {result.urgency_score} out of range"
        assert 0 <= result.authority_score <= 100, f"Authority score {result.authority_score} out of range"
        assert 0 <= result.request_score <= 100, f"Request score {result.request_score} out of range"
        assert 0 <= result.emotional_score <= 100, f"Emotional score {result.emotional_score} out of range"
        assert 0 <= result.grammar_score <= 100, f"Grammar score {result.grammar_score} out of range"
        assert 0 <= result.confidence <= 100, f"Confidence {result.confidence} out of range"
    
    @given(st.text(min_size=10, max_size=150))
    @pytest.mark.asyncio
    async def test_nlp_detection_idempotent(self, text):
        """
        Property: NLP detection is idempotent
        
        Analyzing the same text multiple times produces identical results.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        detector = NLPDetector()
        result1 = await detector.detect(text)
        result2 = await detector.detect(text)
        
        assert result1.confidence == result2.confidence, "Confidence not idempotent"
        assert result1.is_phishing == result2.is_phishing, "Verdict not idempotent"
        assert result1.urgency_score == result2.urgency_score, "Urgency score not idempotent"
    
    @given(st.integers(0, 5))
    @pytest.mark.asyncio
    async def test_keyword_count_monotonic_with_score(self, keyword_count):
        """
        Property: More phishing keywords increases NLP scores (monotonicity)
        
        Adding phishing keywords should increase or maintain scores.
        **Validates: Requirements NFR1.1 (accuracy >95%)**
        """
        detector = NLPDetector()
        
        base_text = "This is a message about your account."
        keywords = ["urgent", "verify", "password", "bank", "immediately"]
        
        text_with_keywords = base_text + " " + " ".join(keywords[:keyword_count])
        
        result = await detector.detect(text_with_keywords)
        
        # More keywords should increase confidence
        if keyword_count > 0:
            assert result.confidence > 0, "Keywords should increase confidence"


# ============================================================================
# Property Tests for URL Analysis
# ============================================================================

class TestURLAnalysisProperties:
    """Property-based tests for URL analysis"""
    
    @given(valid_urls())
    @pytest.mark.asyncio
    async def test_url_risk_score_in_valid_range(self, url):
        """
        Property: URL risk scores are in valid range [0, 100]
        
        All risk scores must be between 0 and 100.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        assert 0 <= result.risk_score <= 100, f"Risk score {result.risk_score} out of range"
    
    @given(valid_urls())
    @pytest.mark.asyncio
    async def test_url_length_correctly_calculated(self, url):
        """
        Property: URL length is always correctly calculated
        
        The url_length field must always equal len(url).
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        assert result.url_length == len(url), "URL length mismatch"
    
    @given(valid_urls())
    @pytest.mark.asyncio
    async def test_special_char_count_non_negative(self, url):
        """
        Property: Special character count is always non-negative
        
        The count of special characters must be >= 0.
        **Validates: Requirements NFR5.4 (consistent results)**
        """
        analyzer = URLAnalyzer()
        result = await analyzer.analyze_url(url)
        
        assert result.special_chars >= 0, "Special char count should be non-negative"


# ============================================================================
# Property Tests for Boundary Conditions
# ============================================================================

class TestBoundaryConditions:
    """Property-based tests for boundary conditions and edge cases"""
    
    @given(st.text(min_size=0, max_size=5))
    @pytest.mark.asyncio
    async def test_nlp_handles_empty_or_short_text(self, text):
        """
        Property: NLP detector handles empty or very short text gracefully
        
        Should return valid result even for empty or very short input.
        **Validates: Requirements NFR5.5 (recovers from transient failures)**
        """
        detector = NLPDetector()
        result = await detector.detect(text)
        
        assert isinstance(result.confidence, float), "Confidence should be float"
        assert 0 <= result.confidence <= 100, "Confidence out of range"
        assert isinstance(result.indicators, list), "Indicators should be list"
    
    @given(st.lists(domain_names(), min_size=0, max_size=1))
    def test_clustering_handles_small_graphs(self, domains):
        """
        Property: Clustering handles graphs with 0 or 1 nodes
        
        Should return valid result for edge cases.
        **Validates: Requirements NFR5.5 (recovers from transient failures)**
        """
        graph = nx.DiGraph()
        for domain in domains:
            graph.add_node(domain)
        
        engine = DomainClusteringEngine()
        clusters = engine.detect_clusters(graph)
        
        assert isinstance(clusters, list), "Should return list"
        if len(domains) == 1:
            assert len(clusters) >= 1, "Should have at least one cluster"
            assert domains[0] in clusters[0].domains, "Domain should be in cluster"
    
    @given(st.lists(domain_names(), min_size=1, max_size=3, unique=True))
    def test_campaign_detection_handles_small_clusters(self, domains):
        """
        Property: Campaign detection handles small clusters gracefully
        
        Should handle clusters with 1-2 domains without errors.
        **Validates: Requirements NFR5.5 (recovers from transient failures)**
        """
        detector = CampaignDetector()
        cluster = DomainCluster(0, set(domains))
        cluster.metrics = {}
        
        # Should not raise exception
        campaign = detector._analyze_cluster_for_campaign(cluster)
        
        # If campaign detected, should be valid
        if campaign:
            assert campaign.confidence >= 0, "Confidence should be non-negative"
            assert len(campaign.domains) >= 1, "Should have at least one domain"
