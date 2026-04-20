"""Tests for Phase 10 Security Hardening features."""

import pytest
from datetime import datetime

from app.core.request_validator import InputSanitizer
from app.core.query_sanitizer import QuerySanitizer, ParameterizedQuery
from app.core.csrf_protection import CSRFProtection
from app.core.ddos_protection import WAFRules
from app.core.credential_manager import CredentialManager, SecretRotation
from app.core.audit_logger import AuditLogger, AuditEventType, AuditSeverity


class TestInputValidation:
    """Test input validation and sanitization."""
    
    def test_sanitize_string_removes_xss(self):
        """Test that XSS patterns are removed."""
        malicious = "<script>alert('XSS')</script>Hello"
        sanitized = InputSanitizer.sanitize_string(malicious)
        assert "<script>" not in sanitized
        assert "alert" not in sanitized
    
    def test_sanitize_string_removes_nosql_injection(self):
        """Test that NoSQL injection patterns are removed."""
        malicious = "test$where"
        sanitized = InputSanitizer.sanitize_string(malicious)
        assert "$where" not in sanitized
    
    def test_sanitize_string_removes_path_traversal(self):
        """Test that path traversal patterns are removed."""
        malicious = "../../etc/passwd"
        sanitized = InputSanitizer.sanitize_string(malicious)
        assert "../" not in sanitized
    
    def test_validate_no_injection_detects_sql(self):
        """Test SQL injection detection."""
        malicious = "' OR '1'='1"
        assert not InputSanitizer.validate_no_injection(malicious)
    
    def test_validate_no_injection_detects_nosql(self):
        """Test NoSQL injection detection."""
        malicious = '{"$ne": null}'
        assert not InputSanitizer.validate_no_injection(malicious)
    
    def test_validate_no_injection_allows_safe_input(self):
        """Test that safe input passes validation."""
        safe = "normal text without injection"
        assert InputSanitizer.validate_no_injection(safe)


class TestQuerySanitization:
    """Test MongoDB query sanitization."""
    
    def test_sanitize_query_blocks_dangerous_operators(self):
        """Test that dangerous operators are blocked."""
        dangerous_query = {"$where": "this.password == 'test'"}
        
        with pytest.raises(ValueError, match="not allowed"):
            QuerySanitizer.sanitize_query(dangerous_query)
    
    def test_sanitize_query_allows_safe_operators(self):
        """Test that safe operators are allowed."""
        safe_query = {"email": {"$eq": "test@example.com"}}
        sanitized = QuerySanitizer.sanitize_query(safe_query)
        assert sanitized == safe_query
    
    def test_sanitize_query_removes_javascript(self):
        """Test that JavaScript code is detected."""
        malicious_query = {"name": "function() { return true; }"}
        
        with pytest.raises(ValueError, match="JavaScript"):
            QuerySanitizer.sanitize_query(malicious_query)
    
    def test_validate_field_name_rejects_operators(self):
        """Test that field names starting with $ are rejected."""
        assert not QuerySanitizer.validate_field_name("$where")
        assert not QuerySanitizer.validate_field_name("$ne")
    
    def test_validate_field_name_rejects_dots(self):
        """Test that field names with dots are rejected."""
        assert not QuerySanitizer.validate_field_name("user.password")
    
    def test_validate_field_name_accepts_safe_names(self):
        """Test that safe field names are accepted."""
        assert QuerySanitizer.validate_field_name("email")
        assert QuerySanitizer.validate_field_name("user_id")
    
    def test_parameterized_query_build_find(self):
        """Test building parameterized find queries."""
        filters = {"email": "test@example.com", "active": True}
        query = ParameterizedQuery.build_find_query(filters)
        
        assert query["email"] == {"$eq": "test@example.com"}
        assert query["active"] == {"$eq": True}
    
    def test_parameterized_query_build_update(self):
        """Test building parameterized update queries."""
        updates = {"name": "New Name", "updated_at": datetime.utcnow()}
        update_doc = ParameterizedQuery.build_update_query(updates)
        
        assert "$set" in update_doc
        assert update_doc["$set"]["name"] == "New Name"


class TestCSRFProtection:
    """Test CSRF protection."""
    
    def test_generate_token(self):
        """Test CSRF token generation."""
        csrf = CSRFProtection("test-secret-key")
        token = csrf.generate_token("session123")
        
        assert token is not None
        assert len(token) > 0
        assert "." in token  # Token should have parts
    
    def test_validate_token_success(self):
        """Test successful token validation."""
        csrf = CSRFProtection("test-secret-key")
        session_id = "session123"
        token = csrf.generate_token(session_id)
        
        assert csrf.validate_token(token, session_id)
    
    def test_validate_token_wrong_session(self):
        """Test token validation with wrong session."""
        csrf = CSRFProtection("test-secret-key")
        token = csrf.generate_token("session123")
        
        assert not csrf.validate_token(token, "session456")
    
    def test_validate_token_invalid_format(self):
        """Test token validation with invalid format."""
        csrf = CSRFProtection("test-secret-key")
        
        assert not csrf.validate_token("invalid-token", "session123")
    
    def test_validate_token_tampered(self):
        """Test token validation with tampered token."""
        csrf = CSRFProtection("test-secret-key")
        token = csrf.generate_token("session123")
        
        # Tamper with token
        parts = token.split('.')
        tampered = f"{parts[0]}.{parts[1]}.tampered"
        
        assert not csrf.validate_token(tampered, "session123")


class TestWAFRules:
    """Test WAF (Web Application Firewall) rules."""
    
    def test_check_user_agent_suspicious(self):
        """Test detection of suspicious user agents."""
        suspicious_agents = [
            "sqlmap/1.0",
            "nikto/2.1.6",
            "Nmap Scripting Engine",
        ]
        
        for agent in suspicious_agents:
            is_suspicious, reason = WAFRules.check_user_agent(agent)
            assert is_suspicious
            assert reason is not None
    
    def test_check_user_agent_normal(self):
        """Test normal user agents pass."""
        normal_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/91.0"
        is_suspicious, reason = WAFRules.check_user_agent(normal_agent)
        assert not is_suspicious
    
    def test_check_request_path_suspicious(self):
        """Test detection of suspicious request paths."""
        suspicious_paths = [
            "/api/../../../etc/passwd",
            "/api/<script>alert('xss')</script>",
            "/api/users?id=1' OR '1'='1",
        ]
        
        for path in suspicious_paths:
            is_suspicious, reason = WAFRules.check_request_path(path)
            assert is_suspicious
            assert reason is not None
    
    def test_check_request_path_normal(self):
        """Test normal request paths pass."""
        normal_path = "/api/v1/analyze/url"
        is_suspicious, reason = WAFRules.check_request_path(normal_path)
        assert not is_suspicious
    
    def test_check_request_size_exceeds_limit(self):
        """Test detection of oversized requests."""
        large_size = 20 * 1024 * 1024  # 20MB
        is_suspicious, reason = WAFRules.check_request_size(large_size)
        assert is_suspicious
        assert "exceeds limit" in reason
    
    def test_check_request_size_within_limit(self):
        """Test normal request sizes pass."""
        normal_size = 1024  # 1KB
        is_suspicious, reason = WAFRules.check_request_size(normal_size)
        assert not is_suspicious


class TestCredentialManager:
    """Test credential management."""
    
    def test_encrypt_decrypt_credential(self):
        """Test credential encryption and decryption."""
        manager = CredentialManager("test-master-key")
        
        original = "my-secret-api-key-12345"
        encrypted = manager.encrypt_credential(original)
        decrypted = manager.decrypt_credential(encrypted)
        
        assert encrypted != original
        assert decrypted == original
    
    def test_validate_api_key_format_valid(self):
        """Test API key format validation with valid key."""
        valid_key = "sk-1234567890abcdefghij"
        assert CredentialManager.validate_api_key_format(valid_key)
    
    def test_validate_api_key_format_too_short(self):
        """Test API key format validation with short key."""
        short_key = "short"
        assert not CredentialManager.validate_api_key_format(short_key)
    
    def test_validate_api_key_format_with_spaces(self):
        """Test API key format validation with spaces."""
        key_with_spaces = "key with spaces in it"
        assert not CredentialManager.validate_api_key_format(key_with_spaces)
    
    def test_mask_credential(self):
        """Test credential masking for logging."""
        credential = "my-secret-api-key-12345"
        masked = CredentialManager.mask_credential(credential)
        
        assert masked.startswith("*")
        assert masked.endswith("2345")
        assert "secret" not in masked
    
    def test_store_encrypted_credential(self):
        """Test storing encrypted credential."""
        manager = CredentialManager("test-master-key")
        
        credential = "my-secret-key"
        stored = manager.store_encrypted_credential("API_KEY", credential)
        
        assert stored.startswith("enc:")
        assert len(stored) > len(credential)


class TestSecretRotation:
    """Test secret rotation."""
    
    def test_rotate_api_key_success(self):
        """Test successful API key rotation."""
        manager = CredentialManager("test-master-key")
        rotation = SecretRotation(manager)
        
        old_key = "old-api-key-1234567890"
        new_key = "new-api-key-0987654321"
        
        result = rotation.rotate_api_key(old_key, new_key)
        assert result is True
    
    def test_rotate_api_key_invalid_format(self):
        """Test API key rotation with invalid new key."""
        manager = CredentialManager("test-master-key")
        rotation = SecretRotation(manager)
        
        old_key = "old-api-key-1234567890"
        new_key = "short"
        
        result = rotation.rotate_api_key(old_key, new_key)
        assert result is False


class TestAuditLogger:
    """Test audit logging."""
    
    @pytest.mark.asyncio
    async def test_log_event(self):
        """Test logging an audit event."""
        logger = AuditLogger()
        
        log_id = await logger.log_event(
            event_type=AuditEventType.LOGIN_SUCCESS,
            severity=AuditSeverity.INFO,
            user_id="user123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            resource="authentication",
            action="login",
            success=True,
        )
        
        assert log_id is not None
    
    @pytest.mark.asyncio
    async def test_log_authentication(self):
        """Test logging authentication event."""
        logger = AuditLogger()
        
        log_id = await logger.log_authentication(
            event_type=AuditEventType.LOGIN_SUCCESS,
            user_id="user123",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            success=True,
        )
        
        assert log_id is not None
    
    @pytest.mark.asyncio
    async def test_log_security_event(self):
        """Test logging security event."""
        logger = AuditLogger()
        
        log_id = await logger.log_security_event(
            event_type=AuditEventType.WAF_BLOCK,
            ip_address="192.168.1.1",
            user_agent="sqlmap/1.0",
            details={"reason": "Suspicious user agent"},
            severity=AuditSeverity.WARNING,
        )
        
        assert log_id is not None
    
    @pytest.mark.asyncio
    async def test_log_data_access(self):
        """Test logging data access event."""
        logger = AuditLogger()
        
        log_id = await logger.log_data_access(
            action="read",
            resource="user_data",
            user_id="user123",
            ip_address="192.168.1.1",
            details={"record_id": "rec123"},
            success=True,
        )
        
        assert log_id is not None
    
    @pytest.mark.asyncio
    async def test_log_analysis(self):
        """Test logging analysis event."""
        logger = AuditLogger()
        
        log_id = await logger.log_analysis(
            analysis_type="url",
            user_id="user123",
            ip_address="192.168.1.1",
            target="https://example.com",
            result={"verdict": "safe", "confidence": 0.95},
            phishing_detected=False,
        )
        
        assert log_id is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
