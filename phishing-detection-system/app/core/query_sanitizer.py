"""Query sanitization for MongoDB to prevent NoSQL injection."""

import logging
import re
from typing import Any, Dict, List, Union

logger = logging.getLogger(__name__)


class QuerySanitizer:
    """Sanitize MongoDB queries to prevent NoSQL injection attacks."""
    
    # Dangerous MongoDB operators
    DANGEROUS_OPERATORS = [
        "$where",  # JavaScript execution
        "$function",  # JavaScript execution
        "$accumulator",  # JavaScript execution
        "$regex",  # Can be used for DoS
    ]
    
    # Allowed MongoDB operators for queries
    ALLOWED_OPERATORS = [
        "$eq", "$ne", "$gt", "$gte", "$lt", "$lte",
        "$in", "$nin", "$exists", "$type",
        "$and", "$or", "$not", "$nor",
        "$all", "$elemMatch", "$size",
        "$text", "$search",
    ]
    
    @staticmethod
    def sanitize_query(query: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize MongoDB query to prevent injection.
        
        Args:
            query: MongoDB query dictionary
            
        Returns:
            Sanitized query dictionary
            
        Raises:
            ValueError: If dangerous operators detected
        """
        if not isinstance(query, dict):
            raise ValueError("Query must be a dictionary")
        
        sanitized = {}
        
        for key, value in query.items():
            # Check for dangerous operators
            if key in QuerySanitizer.DANGEROUS_OPERATORS:
                logger.error(f"Dangerous MongoDB operator detected: {key}")
                raise ValueError(f"Operator {key} is not allowed")
            
            # Validate operator if it starts with $
            if key.startswith("$") and key not in QuerySanitizer.ALLOWED_OPERATORS:
                logger.warning(f"Unknown MongoDB operator: {key}")
                raise ValueError(f"Operator {key} is not allowed")
            
            # Recursively sanitize nested dictionaries
            if isinstance(value, dict):
                sanitized[key] = QuerySanitizer.sanitize_query(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    QuerySanitizer.sanitize_query(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                # Sanitize string values
                if isinstance(value, str):
                    sanitized[key] = QuerySanitizer._sanitize_string_value(value)
                else:
                    sanitized[key] = value
        
        return sanitized
    
    @staticmethod
    def _sanitize_string_value(value: str) -> str:
        """Sanitize string value in query.
        
        Args:
            value: String value to sanitize
            
        Returns:
            Sanitized string
        """
        # Remove null bytes
        value = value.replace('\x00', '')
        
        # Check for JavaScript code patterns
        js_patterns = [
            r'function\s*\(',
            r'=>',
            r'eval\s*\(',
            r'setTimeout\s*\(',
            r'setInterval\s*\(',
        ]
        
        for pattern in js_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                logger.warning(f"JavaScript pattern detected in query value")
                raise ValueError("JavaScript code not allowed in query values")
        
        return value
    
    @staticmethod
    def sanitize_projection(projection: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize MongoDB projection to prevent injection.
        
        Args:
            projection: MongoDB projection dictionary
            
        Returns:
            Sanitized projection dictionary
        """
        if not isinstance(projection, dict):
            raise ValueError("Projection must be a dictionary")
        
        sanitized = {}
        
        for key, value in projection.items():
            # Projection values should be 0, 1, or nested objects
            if isinstance(value, dict):
                sanitized[key] = QuerySanitizer.sanitize_projection(value)
            elif value in [0, 1, True, False]:
                sanitized[key] = value
            else:
                logger.warning(f"Invalid projection value for {key}: {value}")
                raise ValueError(f"Invalid projection value: {value}")
        
        return sanitized
    
    @staticmethod
    def sanitize_update(update: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize MongoDB update document to prevent injection.
        
        Args:
            update: MongoDB update dictionary
            
        Returns:
            Sanitized update dictionary
        """
        if not isinstance(update, dict):
            raise ValueError("Update must be a dictionary")
        
        # Allowed update operators
        allowed_update_ops = [
            "$set", "$unset", "$inc", "$mul",
            "$rename", "$setOnInsert", "$min", "$max",
            "$currentDate", "$addToSet", "$pop",
            "$pull", "$push", "$pullAll",
        ]
        
        sanitized = {}
        
        for key, value in update.items():
            # Check for dangerous operators
            if key in QuerySanitizer.DANGEROUS_OPERATORS:
                logger.error(f"Dangerous MongoDB operator in update: {key}")
                raise ValueError(f"Operator {key} is not allowed in updates")
            
            # Validate update operator
            if key.startswith("$") and key not in allowed_update_ops:
                logger.warning(f"Unknown update operator: {key}")
                raise ValueError(f"Update operator {key} is not allowed")
            
            # Recursively sanitize nested dictionaries
            if isinstance(value, dict):
                sanitized[key] = QuerySanitizer.sanitize_update(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    QuerySanitizer.sanitize_update(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                # Sanitize string values
                if isinstance(value, str):
                    sanitized[key] = QuerySanitizer._sanitize_string_value(value)
                else:
                    sanitized[key] = value
        
        return sanitized
    
    @staticmethod
    def validate_field_name(field_name: str) -> bool:
        """Validate MongoDB field name.
        
        Args:
            field_name: Field name to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Field names should not start with $ (except operators)
        if field_name.startswith("$"):
            return False
        
        # Field names should not contain null bytes
        if '\x00' in field_name:
            return False
        
        # Field names should not contain dots in user input (nested fields)
        # This prevents field injection
        if '.' in field_name:
            logger.warning(f"Dot notation in field name: {field_name}")
            return False
        
        return True


class ParameterizedQuery:
    """Helper class for building parameterized MongoDB queries."""
    
    @staticmethod
    def build_find_query(filters: Dict[str, Any]) -> Dict[str, Any]:
        """Build safe find query with parameterized values.
        
        Args:
            filters: Filter parameters
            
        Returns:
            Sanitized MongoDB query
        """
        query = {}
        
        for field, value in filters.items():
            # Validate field name
            if not QuerySanitizer.validate_field_name(field):
                raise ValueError(f"Invalid field name: {field}")
            
            # Build query with explicit operators
            if isinstance(value, dict):
                query[field] = QuerySanitizer.sanitize_query(value)
            elif isinstance(value, list):
                # Use $in operator for lists
                query[field] = {"$in": value}
            else:
                # Use $eq operator explicitly
                query[field] = {"$eq": value}
        
        return query
    
    @staticmethod
    def build_update_query(updates: Dict[str, Any]) -> Dict[str, Any]:
        """Build safe update query with parameterized values.
        
        Args:
            updates: Update parameters
            
        Returns:
            Sanitized MongoDB update document
        """
        update_doc = {"$set": {}}
        
        for field, value in updates.items():
            # Validate field name
            if not QuerySanitizer.validate_field_name(field):
                raise ValueError(f"Invalid field name: {field}")
            
            # Add to $set operator
            update_doc["$set"][field] = value
        
        return QuerySanitizer.sanitize_update(update_doc)
