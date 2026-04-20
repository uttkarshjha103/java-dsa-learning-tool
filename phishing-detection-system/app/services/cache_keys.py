"""Cache key generation utilities."""

import hashlib
from typing import Optional


class CacheKeyGenerator:
    """Utility class for generating cache keys."""

    # Cache key prefixes
    DOMAIN_REPUTATION = "domain_reputation"
    URL_ANALYSIS = "analysis:url"
    EMAIL_ANALYSIS = "analysis:email"
    SMS_ANALYSIS = "analysis:sms"
    THREAT_INDICATOR = "threat_indicator"
    CAMPAIGN = "campaign"
    DOMAIN_CLUSTER = "domain_cluster"

    @staticmethod
    def domain_reputation(domain: str) -> str:
        """Generate cache key for domain reputation.

        Args:
            domain: Domain name

        Returns:
            Cache key string
        """
        return f"{CacheKeyGenerator.DOMAIN_REPUTATION}:{domain.lower()}"

    @staticmethod
    def url_analysis(url: str) -> str:
        """Generate cache key for URL analysis.

        Args:
            url: URL to analyze

        Returns:
            Cache key string
        """
        # Use hash to handle long URLs
        url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
        return f"{CacheKeyGenerator.URL_ANALYSIS}:{url_hash}"

    @staticmethod
    def email_analysis(message_id: str) -> str:
        """Generate cache key for email analysis.

        Args:
            message_id: Email message ID

        Returns:
            Cache key string
        """
        return f"{CacheKeyGenerator.EMAIL_ANALYSIS}:{message_id}"

    @staticmethod
    def sms_analysis(sms_content: str) -> str:
        """Generate cache key for SMS analysis.

        Args:
            sms_content: SMS message content

        Returns:
            Cache key string
        """
        sms_hash = hashlib.sha256(sms_content.encode()).hexdigest()[:16]
        return f"{CacheKeyGenerator.SMS_ANALYSIS}:{sms_hash}"

    @staticmethod
    def threat_indicator(indicator: str, indicator_type: str) -> str:
        """Generate cache key for threat indicator.

        Args:
            indicator: Indicator value (domain, URL, IP, hash, etc.)
            indicator_type: Type of indicator (domain, url, ip, hash, email)

        Returns:
            Cache key string
        """
        indicator_hash = hashlib.sha256(indicator.encode()).hexdigest()[:16]
        return f"{CacheKeyGenerator.THREAT_INDICATOR}:{indicator_type}:{indicator_hash}"

    @staticmethod
    def campaign(campaign_id: str) -> str:
        """Generate cache key for phishing campaign.

        Args:
            campaign_id: Campaign ID

        Returns:
            Cache key string
        """
        return f"{CacheKeyGenerator.CAMPAIGN}:{campaign_id}"

    @staticmethod
    def domain_cluster(cluster_id: str) -> str:
        """Generate cache key for domain cluster.

        Args:
            cluster_id: Cluster ID

        Returns:
            Cache key string
        """
        return f"{CacheKeyGenerator.DOMAIN_CLUSTER}:{cluster_id}"

    @staticmethod
    def custom(prefix: str, identifier: str) -> str:
        """Generate custom cache key.

        Args:
            prefix: Cache key prefix
            identifier: Identifier value

        Returns:
            Cache key string
        """
        return f"{prefix}:{identifier}"

    @staticmethod
    def hash_value(value: str, length: int = 16) -> str:
        """Generate hash of a value for use in cache keys.

        Args:
            value: Value to hash
            length: Length of hash to return

        Returns:
            Hash string
        """
        return hashlib.sha256(value.encode()).hexdigest()[:length]

    @staticmethod
    def pattern_for_prefix(prefix: str) -> str:
        """Generate pattern for matching cache keys by prefix.

        Args:
            prefix: Cache key prefix

        Returns:
            Pattern string for Redis KEYS command
        """
        return f"{prefix}:*"

    @staticmethod
    def pattern_for_domain(domain: str) -> str:
        """Generate pattern for matching cache keys for a domain.

        Args:
            domain: Domain name

        Returns:
            Pattern string for Redis KEYS command
        """
        return f"*:{domain.lower()}*"
