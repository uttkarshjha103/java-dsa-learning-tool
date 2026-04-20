"""Campaign expansion prediction."""

import logging
from typing import List, Dict, Optional, Set
from datetime import datetime, timedelta
import numpy as np

logger = logging.getLogger(__name__)


class ExpansionPrediction:
    """Campaign expansion prediction."""

    def __init__(
        self,
        campaign_id: str,
        predicted_domains: List[str],
        expansion_probability: float,
        target_patterns: List[str],
        confidence: float,
    ):
        self.campaign_id = campaign_id
        self.predicted_domains = predicted_domains
        self.expansion_probability = expansion_probability
        self.target_patterns = target_patterns
        self.confidence = confidence
        self.created_at = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "campaign_id": self.campaign_id,
            "predicted_domains": self.predicted_domains,
            "expansion_probability": float(self.expansion_probability),
            "target_patterns": self.target_patterns,
            "confidence": float(self.confidence),
            "created_at": self.created_at.isoformat(),
        }


class CampaignPredictor:
    """Predict campaign expansion and new domains."""

    def __init__(self):
        """Initialize campaign predictor."""
        self.predictions = {}

    def predict_expansion(self, campaign) -> ExpansionPrediction:
        """Predict campaign expansion.

        Args:
            campaign: Campaign object

        Returns:
            ExpansionPrediction with predictions
        """
        try:
            # Analyze current campaign
            target_patterns = self._analyze_target_patterns(campaign.domains)

            # Generate predicted domains
            predicted_domains = self._generate_predicted_domains(
                campaign.domains, target_patterns
            )

            # Calculate expansion probability
            expansion_prob = self._calculate_expansion_probability(
                campaign, predicted_domains
            )

            # Calculate confidence
            confidence = self._calculate_prediction_confidence(
                campaign, predicted_domains
            )

            prediction = ExpansionPrediction(
                campaign.campaign_id,
                predicted_domains,
                expansion_prob,
                target_patterns,
                confidence,
            )

            self.predictions[campaign.campaign_id] = prediction
            return prediction

        except Exception as e:
            logger.error(f"Error predicting expansion: {e}")
            return ExpansionPrediction(
                campaign.campaign_id, [], 0.0, [], 0.0
            )

    def _analyze_target_patterns(self, domains: Set[str]) -> List[str]:
        """Analyze target patterns in campaign domains.

        Args:
            domains: Set of campaign domains

        Returns:
            List of identified target patterns
        """
        patterns = []

        try:
            domains_list = sorted(list(domains))

            # Analyze domain structure patterns
            if self._has_numeric_pattern(domains_list):
                patterns.append("numeric_variation")

            if self._has_character_pattern(domains_list):
                patterns.append("character_variation")

            if self._has_tld_pattern(domains_list):
                patterns.append("tld_variation")

            if self._has_subdomain_pattern(domains_list):
                patterns.append("subdomain_variation")

            if self._has_prefix_pattern(domains_list):
                patterns.append("prefix_variation")

            if self._has_suffix_pattern(domains_list):
                patterns.append("suffix_variation")

        except Exception as e:
            logger.error(f"Error analyzing patterns: {e}")

        return patterns

    def _has_numeric_pattern(self, domains: List[str]) -> bool:
        """Check for numeric variation pattern."""
        numeric_count = sum(1 for d in domains if any(c.isdigit() for c in d))
        return numeric_count > len(domains) * 0.3

    def _has_character_pattern(self, domains: List[str]) -> bool:
        """Check for character variation pattern."""
        char_variations = set()
        for domain in domains:
            base = domain.split(".")[0]
            char_variations.add(base)
        return len(char_variations) > 1

    def _has_tld_pattern(self, domains: List[str]) -> bool:
        """Check for TLD variation pattern."""
        tlds = set(d.split(".")[-1] for d in domains)
        return len(tlds) > 1

    def _has_subdomain_pattern(self, domains: List[str]) -> bool:
        """Check for subdomain variation pattern."""
        subdomain_count = sum(1 for d in domains if d.count(".") > 1)
        return subdomain_count > 0

    def _has_prefix_pattern(self, domains: List[str]) -> bool:
        """Check for prefix variation pattern."""
        prefixes = set()
        for domain in domains:
            base = domain.split(".")[0]
            if len(base) > 3:
                prefixes.add(base[:3])
        return len(prefixes) > 1

    def _has_suffix_pattern(self, domains: List[str]) -> bool:
        """Check for suffix variation pattern."""
        suffixes = set()
        for domain in domains:
            base = domain.split(".")[0]
            if len(base) > 3:
                suffixes.add(base[-3:])
        return len(suffixes) > 1

    def _generate_predicted_domains(
        self, current_domains: Set[str], patterns: List[str]
    ) -> List[str]:
        """Generate predicted new domains.

        Args:
            current_domains: Current campaign domains
            patterns: Identified patterns

        Returns:
            List of predicted domains
        """
        predicted = []

        try:
            # Extract base domain
            base_domain = self._extract_base_domain(current_domains)

            if not base_domain:
                return predicted

            # Generate variations based on patterns
            if "numeric_variation" in patterns:
                predicted.extend(self._generate_numeric_variations(base_domain))

            if "character_variation" in patterns:
                predicted.extend(self._generate_character_variations(base_domain))

            if "tld_variation" in patterns:
                predicted.extend(self._generate_tld_variations(base_domain))

            if "subdomain_variation" in patterns:
                predicted.extend(self._generate_subdomain_variations(base_domain))

            # Remove duplicates and existing domains
            predicted = list(set(predicted) - current_domains)

            # Limit to top predictions
            return predicted[:10]

        except Exception as e:
            logger.error(f"Error generating predictions: {e}")
            return predicted

    def _extract_base_domain(self, domains: Set[str]) -> Optional[str]:
        """Extract base domain from set.

        Args:
            domains: Set of domains

        Returns:
            Base domain or None
        """
        try:
            # Find most common base
            bases = {}
            for domain in domains:
                base = ".".join(domain.split(".")[:-1])
                bases[base] = bases.get(base, 0) + 1

            if bases:
                return max(bases, key=bases.get)

            return None

        except Exception:
            return None

    def _generate_numeric_variations(self, base_domain: str) -> List[str]:
        """Generate numeric variations.

        Args:
            base_domain: Base domain

        Returns:
            List of numeric variations
        """
        variations = []

        try:
            tld = base_domain.split(".")[-1]
            base = ".".join(base_domain.split(".")[:-1])

            # Add numbers to base
            for i in range(1, 6):
                variations.append(f"{base}{i}.{tld}")
                variations.append(f"{i}{base}.{tld}")

        except Exception:
            pass

        return variations

    def _generate_character_variations(self, base_domain: str) -> List[str]:
        """Generate character variations.

        Args:
            base_domain: Base domain

        Returns:
            List of character variations
        """
        variations = []

        try:
            tld = base_domain.split(".")[-1]
            base = ".".join(base_domain.split(".")[:-1])

            # Common character substitutions
            substitutions = {
                "a": ["@", "4"],
                "e": ["3"],
                "i": ["1", "!"],
                "o": ["0"],
                "s": ["5", "$"],
                "t": ["7"],
            }

            for char, replacements in substitutions.items():
                for replacement in replacements:
                    if char in base:
                        new_base = base.replace(char, replacement)
                        variations.append(f"{new_base}.{tld}")

        except Exception:
            pass

        return variations

    def _generate_tld_variations(self, base_domain: str) -> List[str]:
        """Generate TLD variations.

        Args:
            base_domain: Base domain

        Returns:
            List of TLD variations
        """
        variations = []

        try:
            base = ".".join(base_domain.split(".")[:-1])

            # Common TLDs
            tlds = [
                "com",
                "net",
                "org",
                "co",
                "io",
                "us",
                "uk",
                "de",
                "fr",
                "ru",
                "cn",
                "in",
                "br",
                "au",
                "ca",
            ]

            for tld in tlds:
                variations.append(f"{base}.{tld}")

        except Exception:
            pass

        return variations

    def _generate_subdomain_variations(self, base_domain: str) -> List[str]:
        """Generate subdomain variations.

        Args:
            base_domain: Base domain

        Returns:
            List of subdomain variations
        """
        variations = []

        try:
            # Common subdomains
            subdomains = [
                "www",
                "mail",
                "admin",
                "login",
                "secure",
                "verify",
                "confirm",
                "account",
                "support",
                "help",
            ]

            for subdomain in subdomains:
                variations.append(f"{subdomain}.{base_domain}")

        except Exception:
            pass

        return variations

    def _calculate_expansion_probability(
        self, campaign, predicted_domains: List[str]
    ) -> float:
        """Calculate probability of campaign expansion.

        Args:
            campaign: Campaign object
            predicted_domains: List of predicted domains

        Returns:
            Expansion probability (0-1)
        """
        try:
            probability = 0.0

            # Factor 1: Campaign size (larger campaigns more likely to expand)
            size_factor = min(len(campaign.domains) / 20.0, 1.0) * 0.3

            # Factor 2: Number of patterns (more patterns = higher probability)
            pattern_factor = min(len(campaign.patterns) / 5.0, 1.0) * 0.3

            # Factor 3: Campaign age (older campaigns more likely to expand)
            age_days = (datetime.utcnow() - campaign.created_at).days
            age_factor = min(age_days / 30.0, 1.0) * 0.2

            # Factor 4: Predicted domains (more predictions = higher probability)
            prediction_factor = min(len(predicted_domains) / 10.0, 1.0) * 0.2

            probability = size_factor + pattern_factor + age_factor + prediction_factor

            return min(probability, 1.0)

        except Exception as e:
            logger.error(f"Error calculating expansion probability: {e}")
            return 0.0

    def _calculate_prediction_confidence(
        self, campaign, predicted_domains: List[str]
    ) -> float:
        """Calculate confidence in predictions.

        Args:
            campaign: Campaign object
            predicted_domains: List of predicted domains

        Returns:
            Confidence score (0-1)
        """
        try:
            confidence = 0.0

            # Factor 1: Campaign confidence
            confidence += campaign.confidence * 0.4

            # Factor 2: Pattern consistency
            pattern_consistency = len(campaign.patterns) / 6.0  # 6 possible patterns
            confidence += min(pattern_consistency, 1.0) * 0.3

            # Factor 3: Prediction count
            prediction_factor = min(len(predicted_domains) / 10.0, 1.0) * 0.3

            confidence += prediction_factor

            return min(confidence, 1.0)

        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return 0.0

    def identify_target_patterns(self, campaign) -> Dict[str, List[str]]:
        """Identify target patterns in campaign.

        Args:
            campaign: Campaign object

        Returns:
            Dictionary of target patterns
        """
        return {
            "brand_targets": [campaign.target_brand] if campaign.target_brand else [],
            "domain_patterns": campaign.patterns,
            "expansion_patterns": self._analyze_target_patterns(campaign.domains),
        }

    def get_prediction_summary(self, prediction: ExpansionPrediction) -> dict:
        """Get summary of prediction.

        Args:
            prediction: ExpansionPrediction object

        Returns:
            Prediction summary dictionary
        """
        return {
            "campaign_id": prediction.campaign_id,
            "num_predicted_domains": len(prediction.predicted_domains),
            "predicted_domains": prediction.predicted_domains,
            "expansion_probability": prediction.expansion_probability,
            "target_patterns": prediction.target_patterns,
            "confidence": prediction.confidence,
            "recommendation": (
                "High probability of expansion - monitor predicted domains"
                if prediction.expansion_probability > 0.7
                else "Moderate expansion risk"
            ),
        }
