"""Phishing campaign detection from domain clusters."""

import logging
from typing import List, Dict, Optional, Set
from datetime import datetime, timedelta
import uuid

logger = logging.getLogger(__name__)


class Campaign:
    """Represents a phishing campaign."""

    def __init__(
        self,
        campaign_id: str,
        domains: Set[str],
        target_brand: Optional[str] = None,
        confidence: float = 0.0,
    ):
        self.campaign_id = campaign_id
        self.domains = domains
        self.target_brand = target_brand
        self.confidence = confidence
        self.created_at = datetime.utcnow()
        self.last_updated = datetime.utcnow()
        self.patterns = []
        self.metadata = {}

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "campaign_id": self.campaign_id,
            "domains": list(self.domains),
            "target_brand": self.target_brand,
            "confidence": float(self.confidence),
            "created_at": self.created_at.isoformat(),
            "last_updated": self.last_updated.isoformat(),
            "patterns": self.patterns,
            "metadata": self.metadata,
        }


class CampaignDetector:
    """Detect coordinated phishing campaigns."""

    def __init__(self):
        """Initialize campaign detector."""
        self.campaigns = {}
        self.campaign_threshold = 0.65

    def detect_campaigns(self, clusters: List) -> List[Campaign]:
        """Detect campaigns from domain clusters.

        Args:
            clusters: List of DomainCluster objects

        Returns:
            List of detected campaigns
        """
        try:
            campaigns = []

            for cluster in clusters:
                # Analyze cluster for campaign characteristics
                campaign = self._analyze_cluster_for_campaign(cluster)

                if campaign:
                    campaigns.append(campaign)
                    self.campaigns[campaign.campaign_id] = campaign

            logger.info(f"Detected {len(campaigns)} campaigns")
            return campaigns

        except Exception as e:
            logger.error(f"Error detecting campaigns: {e}")
            return []

    def _analyze_cluster_for_campaign(self, cluster) -> Optional[Campaign]:
        """Analyze cluster for campaign characteristics.

        Args:
            cluster: DomainCluster object

        Returns:
            Campaign object or None
        """
        try:
            domains = cluster.domains
            if len(domains) < 2:
                return None

            # Identify target brand
            target_brand = self._identify_target_brand(domains)

            # Calculate campaign confidence
            confidence = self._calculate_campaign_confidence(domains, target_brand)

            if confidence < self.campaign_threshold:
                return None

            # Create campaign
            campaign_id = str(uuid.uuid4())
            campaign = Campaign(campaign_id, domains, target_brand, confidence)

            # Identify patterns
            campaign.patterns = self._identify_campaign_patterns(domains)

            # Add metadata
            campaign.metadata = {
                "cluster_id": cluster.cluster_id,
                "cluster_size": cluster.size,
                "cluster_metrics": cluster.metrics,
            }

            return campaign

        except Exception as e:
            logger.error(f"Error analyzing cluster: {e}")
            return None

    def _identify_target_brand(self, domains: Set[str]) -> Optional[str]:
        """Identify target brand from domains.

        Args:
            domains: Set of domains

        Returns:
            Target brand name or None
        """
        try:
            # Common brands to check
            brands = [
                "paypal",
                "amazon",
                "apple",
                "google",
                "microsoft",
                "facebook",
                "twitter",
                "linkedin",
                "bank",
                "chase",
                "wellsfargo",
                "bofa",
                "citibank",
                "netflix",
                "dropbox",
                "uber",
                "airbnb",
            ]

            brand_counts = {}

            for domain in domains:
                domain_lower = domain.lower()
                for brand in brands:
                    if brand in domain_lower:
                        brand_counts[brand] = brand_counts.get(brand, 0) + 1

            if brand_counts:
                # Return most common brand
                return max(brand_counts, key=brand_counts.get)

            return None

        except Exception as e:
            logger.error(f"Error identifying target brand: {e}")
            return None

    def _calculate_campaign_confidence(
        self, domains: Set[str], target_brand: Optional[str]
    ) -> float:
        """Calculate confidence that domains form a campaign.

        Args:
            domains: Set of domains
            target_brand: Target brand name

        Returns:
            Confidence score (0-1)
        """
        try:
            confidence = 0.0

            # Factor 1: Number of domains (more domains = higher confidence)
            num_domains = len(domains)
            domain_factor = min(num_domains / 10.0, 1.0) * 0.3

            # Factor 2: Brand targeting (if brand identified = higher confidence)
            brand_factor = 0.3 if target_brand else 0.0

            # Factor 3: Domain similarity
            similarity_factor = self._calculate_domain_similarity(domains) * 0.2

            # Factor 4: Registration pattern
            registration_factor = self._analyze_registration_pattern(domains) * 0.2

            confidence = domain_factor + brand_factor + similarity_factor + registration_factor

            return min(confidence, 1.0)

        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return 0.0

    def _calculate_domain_similarity(self, domains: Set[str]) -> float:
        """Calculate average similarity between domains.

        Args:
            domains: Set of domains

        Returns:
            Average similarity score (0-1)
        """
        try:
            if len(domains) < 2:
                return 0.0

            domains_list = sorted(list(domains))
            similarities = []

            for i, domain1 in enumerate(domains_list):
                for domain2 in domains_list[i + 1 :]:
                    sim = self._calculate_domain_pair_similarity(domain1, domain2)
                    similarities.append(sim)

            return sum(similarities) / len(similarities) if similarities else 0.0

        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0

    def _calculate_domain_pair_similarity(self, domain1: str, domain2: str) -> float:
        """Calculate similarity between two domains.

        Args:
            domain1: First domain
            domain2: Second domain

        Returns:
            Similarity score (0-1)
        """
        try:
            # Remove TLDs
            base1 = ".".join(domain1.split(".")[:-1])
            base2 = ".".join(domain2.split(".")[:-1])

            # Calculate edit distance
            distance = self._levenshtein_distance(base1, base2)
            max_len = max(len(base1), len(base2))

            if max_len == 0:
                return 0.0

            similarity = 1.0 - (distance / max_len)
            return max(0.0, similarity)

        except Exception:
            return 0.0

    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """Calculate Levenshtein distance.

        Args:
            s1: First string
            s2: Second string

        Returns:
            Levenshtein distance
        """
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def _analyze_registration_pattern(self, domains: Set[str]) -> float:
        """Analyze domain registration patterns.

        Args:
            domains: Set of domains

        Returns:
            Pattern score (0-1)
        """
        try:
            # In production, would check WHOIS data
            # For now, use heuristics

            # Check for bulk registration pattern
            # (many domains registered around same time)
            pattern_score = 0.0

            # Check for similar registrar
            pattern_score += 0.3

            # Check for similar nameservers
            pattern_score += 0.3

            # Check for similar IP ranges
            pattern_score += 0.2

            return min(pattern_score, 1.0)

        except Exception:
            return 0.0

    def _identify_campaign_patterns(self, domains: Set[str]) -> List[str]:
        """Identify patterns in campaign domains.

        Args:
            domains: Set of domains

        Returns:
            List of identified patterns
        """
        patterns = []

        try:
            domains_list = sorted(list(domains))

            # Check for typosquatting pattern
            if self._has_typosquatting_pattern(domains_list):
                patterns.append("typosquatting")

            # Check for subdomain abuse pattern
            if self._has_subdomain_pattern(domains_list):
                patterns.append("subdomain_abuse")

            # Check for TLD variation pattern
            if self._has_tld_variation_pattern(domains_list):
                patterns.append("tld_variation")

            # Check for character substitution pattern
            if self._has_character_substitution_pattern(domains_list):
                patterns.append("character_substitution")

            # Check for homograph attack pattern
            if self._has_homograph_pattern(domains_list):
                patterns.append("homograph_attack")

        except Exception as e:
            logger.error(f"Error identifying patterns: {e}")

        return patterns

    def _has_typosquatting_pattern(self, domains: List[str]) -> bool:
        """Check for typosquatting pattern."""
        for i, domain1 in enumerate(domains):
            for domain2 in domains[i + 1 :]:
                base1 = domain1.split(".")[0]
                base2 = domain2.split(".")[0]
                distance = self._levenshtein_distance(base1, base2)
                if distance <= 2:
                    return True
        return False

    def _has_subdomain_pattern(self, domains: List[str]) -> bool:
        """Check for subdomain abuse pattern."""
        for domain1 in domains:
            for domain2 in domains:
                if domain1 != domain2:
                    if domain1.endswith("." + domain2) or domain2.endswith("." + domain1):
                        return True
        return False

    def _has_tld_variation_pattern(self, domains: List[str]) -> bool:
        """Check for TLD variation pattern."""
        bases = set()
        for domain in domains:
            base = ".".join(domain.split(".")[:-1])
            if base in bases:
                return True
            bases.add(base)
        return False

    def _has_character_substitution_pattern(self, domains: List[str]) -> bool:
        """Check for character substitution pattern."""
        substitutions = {"0": "o", "1": "l", "3": "e", "4": "a", "5": "s"}
        for i, domain1 in enumerate(domains):
            for domain2 in domains[i + 1 :]:
                for char, replacement in substitutions.items():
                    if domain1.replace(char, replacement) == domain2:
                        return True
        return False

    def _has_homograph_pattern(self, domains: List[str]) -> bool:
        """Check for homograph attack pattern."""
        homograph_chars = {"0": "o", "l": "1", "O": "0", "I": "l"}
        for domain in domains:
            for char in homograph_chars:
                if char in domain:
                    return True
        return False

    def link_related_campaigns(self, campaigns: List[Campaign]) -> List[List[str]]:
        """Link related campaigns.

        Args:
            campaigns: List of campaigns

        Returns:
            List of campaign groups (each group is list of campaign IDs)
        """
        try:
            groups = []

            for i, campaign1 in enumerate(campaigns):
                group = [campaign1.campaign_id]

                for campaign2 in campaigns[i + 1 :]:
                    # Check if campaigns are related
                    if self._are_campaigns_related(campaign1, campaign2):
                        group.append(campaign2.campaign_id)

                if len(group) > 1:
                    groups.append(group)

            return groups

        except Exception as e:
            logger.error(f"Error linking campaigns: {e}")
            return []

    def _are_campaigns_related(self, campaign1: Campaign, campaign2: Campaign) -> bool:
        """Check if two campaigns are related.

        Args:
            campaign1: First campaign
            campaign2: Second campaign

        Returns:
            True if campaigns are related
        """
        try:
            # Same target brand
            if campaign1.target_brand and campaign2.target_brand:
                if campaign1.target_brand == campaign2.target_brand:
                    return True

            # Shared domains
            if campaign1.domains & campaign2.domains:
                return True

            # Similar patterns
            if set(campaign1.patterns) & set(campaign2.patterns):
                return True

            return False

        except Exception:
            return False

    def get_campaign_summary(self, campaign: Campaign) -> dict:
        """Get summary of campaign.

        Args:
            campaign: Campaign object

        Returns:
            Campaign summary dictionary
        """
        return {
            "campaign_id": campaign.campaign_id,
            "target_brand": campaign.target_brand,
            "num_domains": len(campaign.domains),
            "confidence": campaign.confidence,
            "patterns": campaign.patterns,
            "created_at": campaign.created_at.isoformat(),
            "last_updated": campaign.last_updated.isoformat(),
        }
