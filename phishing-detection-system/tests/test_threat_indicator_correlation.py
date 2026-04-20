"""
Tests for Threat Indicator Correlation Engine

Tests correlation algorithms, relationship detection, cluster identification,
and correlation statistics.
"""

import pytest
from datetime import datetime
from app.services.threat_indicator_correlation import (
    ThreatIndicatorCorrelationEngine,
    IndicatorRelationship,
    IndicatorCluster
)


class TestIndicatorRelationship:
    """Tests for IndicatorRelationship class."""
    
    def test_relationship_creation(self):
        """Test creating a relationship."""
        rel = IndicatorRelationship(
            source_indicator="phishing.com",
            target_indicator="phishing-verify.com",
            relationship_type="typosquatting",
            confidence=0.85,
            evidence=["Similar domain structure"]
        )
        
        assert rel.source_indicator == "phishing.com"
        assert rel.target_indicator == "phishing-verify.com"
        assert rel.relationship_type == "typosquatting"
        assert rel.confidence == 0.85
        assert len(rel.evidence) == 1
    
    def test_relationship_to_dict(self):
        """Test converting relationship to dictionary."""
        rel = IndicatorRelationship(
            source_indicator="domain1.com",
            target_indicator="domain2.com",
            relationship_type="subdomain_abuse",
            confidence=0.90
        )
        
        rel_dict = rel.to_dict()
        assert rel_dict["source_indicator"] == "domain1.com"
        assert rel_dict["target_indicator"] == "domain2.com"
        assert rel_dict["relationship_type"] == "subdomain_abuse"
        assert rel_dict["confidence"] == 0.90
        assert "timestamp" in rel_dict


class TestIndicatorCluster:
    """Tests for IndicatorCluster class."""
    
    def test_cluster_creation(self):
        """Test creating a cluster."""
        cluster = IndicatorCluster(
            cluster_id="cluster_1",
            indicators={"domain1.com", "domain2.com", "domain3.com"},
            cluster_type="typosquatting_campaign",
            confidence=0.85,
            threat_level="high"
        )
        
        assert cluster.cluster_id == "cluster_1"
        assert len(cluster.indicators) == 3
        assert cluster.cluster_type == "typosquatting_campaign"
        assert cluster.confidence == 0.85
        assert cluster.threat_level == "high"
    
    def test_cluster_to_dict(self):
        """Test converting cluster to dictionary."""
        cluster = IndicatorCluster(
            cluster_id="cluster_1",
            indicators={"domain1.com", "domain2.com"},
            cluster_type="phishing_infrastructure",
            confidence=0.80,
            patterns=["typosquatting", "subdomain_abuse"],
            threat_level="critical"
        )
        
        cluster_dict = cluster.to_dict()
        assert cluster_dict["cluster_id"] == "cluster_1"
        assert len(cluster_dict["indicators"]) == 2
        assert cluster_dict["cluster_type"] == "phishing_infrastructure"
        assert cluster_dict["confidence"] == 0.80
        assert len(cluster_dict["patterns"]) == 2
        assert cluster_dict["threat_level"] == "critical"


class TestCorrelationEngine:
    """Tests for ThreatIndicatorCorrelationEngine."""
    
    def test_engine_initialization(self):
        """Test engine initialization."""
        engine = ThreatIndicatorCorrelationEngine()
        
        assert engine is not None
        assert len(engine.relationships) == 0
        assert len(engine.clusters) == 0
        assert engine.correlation_graph.number_of_nodes() == 0
    
    def test_correlate_empty_indicators(self):
        """Test correlating empty indicator list."""
        engine = ThreatIndicatorCorrelationEngine()
        
        result = engine.correlate_indicators([])
        
        assert result["status"] == "success"
        assert result["total_indicators"] == 0
        assert result["relationships_found"] == 0
        assert result["clusters_identified"] == 0
    
    def test_correlate_single_indicator(self):
        """Test correlating single indicator."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "phishing.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["total_indicators"] == 1
        assert result["relationships_found"] == 0
        assert result["clusters_identified"] == 0
    
    def test_typosquatting_detection(self):
        """Test detecting typosquatting relationships."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",  # Typosquatting
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["total_indicators"] == 2
        assert result["relationships_found"] > 0
    
    def test_subdomain_detection(self):
        """Test detecting subdomain relationships."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "example.com",
                "indicator_type": "domain",
                "threat_level": "medium",
                "confidence": 0.85,
                "source": "MISP"
            },
            {
                "indicator": "phishing.example.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["relationships_found"] > 0
    
    def test_url_domain_relationship(self):
        """Test detecting URL-domain relationships."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "https://phishing.com/login",
                "indicator_type": "url",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "phishing.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["relationships_found"] > 0
    
    def test_email_domain_relationship(self):
        """Test detecting email-domain relationships."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "attacker@phishing.com",
                "indicator_type": "email",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "MISP"
            },
            {
                "indicator": "phishing.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["relationships_found"] > 0
    
    def test_cluster_identification(self):
        """Test identifying clusters of related indicators."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            },
            {
                "indicator": "paypa1-verify.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.88,
                "source": "MISP"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["clusters_identified"] > 0
    
    def test_typosquatting_score_calculation(self):
        """Test typosquatting score calculation."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Very similar domains
        score1 = engine._calculate_typosquatting_score("paypal.com", "paypa1.com")
        assert score1 > 0.7
        
        # Completely different domains
        score2 = engine._calculate_typosquatting_score("paypal.com", "google.com")
        assert score2 < 0.5
    
    def test_subdomain_score_calculation(self):
        """Test subdomain score calculation."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Subdomain relationship
        score1 = engine._calculate_subdomain_score("example.com", "phishing.example.com")
        assert score1 == 0.95
        
        # No subdomain relationship
        score2 = engine._calculate_subdomain_score("example.com", "google.com")
        assert score2 == 0.0
    
    def test_tld_variation_score_calculation(self):
        """Test TLD variation score calculation."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Same base domain, different TLD
        score1 = engine._calculate_tld_variation_score("paypal.com", "paypal.co")
        assert score1 == 0.95
        
        # Different base domains
        score2 = engine._calculate_tld_variation_score("paypal.com", "google.com")
        assert score2 == 0.0
    
    def test_levenshtein_distance(self):
        """Test Levenshtein distance calculation."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Identical strings
        dist1 = engine._levenshtein_distance("paypal", "paypal")
        assert dist1 == 0
        
        # One character difference
        dist2 = engine._levenshtein_distance("paypal", "paypa1")
        assert dist2 == 1
        
        # Completely different
        dist3 = engine._levenshtein_distance("paypal", "google")
        assert dist3 > 3
    
    def test_get_indicator_relationships(self):
        """Test retrieving relationships for an indicator."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        engine.correlate_indicators(indicators)
        
        relationships = engine.get_indicator_relationships("paypal.com")
        assert isinstance(relationships, list)
    
    def test_get_cluster_details(self):
        """Test retrieving cluster details."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        if result["clusters_identified"] > 0:
            cluster_id = list(engine.clusters.keys())[0]
            details = engine.get_cluster_details(cluster_id)
            
            assert details is not None
            assert "cluster_id" in details
            assert "indicators" in details
            assert "relationships" in details
    
    def test_get_correlation_graph_stats(self):
        """Test getting correlation graph statistics."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        engine.correlate_indicators(indicators)
        
        stats = engine.get_correlation_graph_stats()
        
        assert "total_nodes" in stats
        assert "total_edges" in stats
        assert "connected_components" in stats
        assert "average_degree" in stats
        assert "density" in stats
    
    def test_export_correlations(self):
        """Test exporting all correlations."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        engine.correlate_indicators(indicators)
        
        export = engine.export_correlations()
        
        assert "relationships" in export
        assert "clusters" in export
        assert "graph_statistics" in export
        assert "timestamp" in export
    
    def test_cluster_type_determination(self):
        """Test determining cluster type."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Typosquatting cluster
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        if result["clusters_identified"] > 0:
            cluster_id = list(engine.clusters.keys())[0]
            cluster = engine.clusters[cluster_id]
            
            assert cluster.cluster_type in [
                "typosquatting_campaign",
                "subdomain_abuse_campaign",
                "phishing_infrastructure",
                "email_spoofing_campaign",
                "infrastructure_cluster",
                "unknown"
            ]
    
    def test_threat_level_determination(self):
        """Test determining cluster threat level."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "critical",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        if result["clusters_identified"] > 0:
            cluster_id = list(engine.clusters.keys())[0]
            cluster = engine.clusters[cluster_id]
            
            assert cluster.threat_level in ["critical", "high", "medium", "low"]
    
    def test_pattern_identification(self):
        """Test identifying patterns in clusters."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        if result["clusters_identified"] > 0:
            cluster_id = list(engine.clusters.keys())[0]
            cluster = engine.clusters[cluster_id]
            
            assert isinstance(cluster.patterns, list)
    
    def test_cluster_confidence_calculation(self):
        """Test calculating cluster confidence."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        if result["clusters_identified"] > 0:
            cluster_id = list(engine.clusters.keys())[0]
            cluster = engine.clusters[cluster_id]
            
            assert 0.0 <= cluster.confidence <= 1.0
    
    def test_multiple_relationship_types(self):
        """Test handling multiple relationship types."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "https://phishing.com/login",
                "indicator_type": "url",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "phishing.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "OTX"
            },
            {
                "indicator": "attacker@phishing.com",
                "indicator_type": "email",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "MISP"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["relationships_found"] > 0
    
    def test_error_handling(self):
        """Test error handling in correlation."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Invalid indicator structure
        indicators = [
            {
                "indicator": None,
                "indicator_type": "domain"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"  # Should handle gracefully
    
    def test_large_indicator_set(self):
        """Test correlating large indicator set."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Create 50 related indicators
        indicators = []
        for i in range(50):
            indicators.append({
                "indicator": f"paypa{i}.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "MISP" if i % 2 == 0 else "OTX"
            })
        
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["total_indicators"] == 50
        assert result["relationships_found"] > 0
        assert result["clusters_identified"] > 0
    
    def test_cluster_statistics(self):
        """Test cluster statistics calculation."""
        engine = ThreatIndicatorCorrelationEngine()
        
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            }
        ]
        
        result = engine.correlate_indicators(indicators)
        
        if "cluster_statistics" in result:
            stats = result["cluster_statistics"]
            assert "total_clusters" in stats
            assert "average_cluster_size" in stats
            assert "cluster_types" in stats
            assert "threat_level_distribution" in stats


class TestCorrelationEngineIntegration:
    """Integration tests for correlation engine."""
    
    def test_full_correlation_workflow(self):
        """Test complete correlation workflow."""
        engine = ThreatIndicatorCorrelationEngine()
        
        # Create diverse indicators
        indicators = [
            {
                "indicator": "paypal.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.95,
                "source": "MISP"
            },
            {
                "indicator": "paypa1.com",
                "indicator_type": "domain",
                "threat_level": "high",
                "confidence": 0.90,
                "source": "OTX"
            },
            {
                "indicator": "https://paypa1.com/verify",
                "indicator_type": "url",
                "threat_level": "high",
                "confidence": 0.92,
                "source": "MISP"
            },
            {
                "indicator": "attacker@paypa1.com",
                "indicator_type": "email",
                "threat_level": "high",
                "confidence": 0.88,
                "source": "OTX"
            }
        ]
        
        # Correlate
        result = engine.correlate_indicators(indicators)
        
        assert result["status"] == "success"
        assert result["total_indicators"] == 4
        assert result["relationships_found"] > 0
        assert result["clusters_identified"] > 0
        
        # Get relationships
        relationships = engine.get_indicator_relationships("paypal.com")
        assert isinstance(relationships, list)
        
        # Get graph stats
        stats = engine.get_correlation_graph_stats()
        assert stats["total_nodes"] == 4
        
        # Export
        export = engine.export_correlations()
        assert "relationships" in export
        assert "clusters" in export
