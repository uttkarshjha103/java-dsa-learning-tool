"""
Simplified Phishing Detection API
Works with Python 3.14 without TensorFlow/OpenCV
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from typing import Optional, List
import re
import urllib.parse
from datetime import datetime
import hashlib

app = FastAPI(
    title="Phishing Detection API",
    description="Real-time phishing detection system",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class URLAnalysisRequest(BaseModel):
    url: str  # Accept any string, validate manually

class URLAnalysisResponse(BaseModel):
    url: str
    risk_score: int
    is_phishing: bool
    confidence: float
    analysis_time_ms: float
    details: dict
    timestamp: str

# Suspicious patterns
SUSPICIOUS_PATTERNS = [
    r'paypal',
    r'login',
    r'verify',
    r'account',
    r'secure',
    r'update',
    r'confirm',
    r'banking',
    r'signin',
]

SUSPICIOUS_TLDS = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top']

def analyze_url(url: str) -> dict:
    """Analyze URL for phishing indicators"""
    risk_score = 0
    details = {
        "suspicious_keywords": [],
        "url_length": len(url),
        "has_ip_address": False,
        "suspicious_tld": False,
        "has_suspicious_chars": False,
        "domain_analysis": {}
    }
    
    # Parse URL
    parsed = urllib.parse.urlparse(url)
    domain = parsed.netloc.lower()
    path = parsed.path.lower()
    
    # Check for IP address in domain
    ip_pattern = r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'
    if re.search(ip_pattern, domain):
        details["has_ip_address"] = True
        risk_score += 30
    
    # Check for suspicious keywords
    full_url_lower = url.lower()
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, full_url_lower):
            details["suspicious_keywords"].append(pattern)
            risk_score += 10
    
    # Check for suspicious TLD
    for tld in SUSPICIOUS_TLDS:
        if domain.endswith(tld):
            details["suspicious_tld"] = True
            risk_score += 25
            break
    
    # Check URL length (phishing URLs are often long)
    if len(url) > 75:
        risk_score += 15
    
    # Check for @ symbol (can hide real domain)
    if '@' in url:
        risk_score += 20
        details["has_suspicious_chars"] = True
    
    # Check for multiple subdomains
    subdomain_count = domain.count('.')
    if subdomain_count > 3:
        risk_score += 15
        details["domain_analysis"]["excessive_subdomains"] = True
    
    # Check for suspicious characters
    if any(char in url for char in ['~', '|', '{', '}', '<', '>']):
        risk_score += 10
        details["has_suspicious_chars"] = True
    
    # Cap risk score at 100
    risk_score = min(risk_score, 100)
    
    # Determine if phishing
    is_phishing = risk_score >= 60
    confidence = risk_score / 100.0
    
    return {
        "risk_score": risk_score,
        "is_phishing": is_phishing,
        "confidence": confidence,
        "details": details
    }

@app.get("/")
async def root():
    return {
        "message": "Phishing Detection API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "api": "running",
            "url_analyzer": "running",
            "ml_detection": "simulated"
        }
    }

@app.post("/api/v1/analyze/url", response_model=URLAnalysisResponse)
async def analyze_url_endpoint(request: URLAnalysisRequest):
    """Analyze a URL for phishing indicators"""
    start_time = datetime.utcnow()
    
    try:
        url_str = request.url.strip()
        
        # Add http:// if no protocol specified
        if not url_str.startswith(('http://', 'https://')):
            url_str = 'https://' + url_str
        
        analysis = analyze_url(url_str)
        
        end_time = datetime.utcnow()
        analysis_time_ms = (end_time - start_time).total_seconds() * 1000
        
        return URLAnalysisResponse(
            url=url_str,
            risk_score=analysis["risk_score"],
            is_phishing=analysis["is_phishing"],
            confidence=analysis["confidence"],
            analysis_time_ms=round(analysis_time_ms, 2),
            details=analysis["details"],
            timestamp=datetime.utcnow().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/metrics")
async def get_metrics():
    return {
        "total_requests": 0,
        "phishing_detected": 0,
        "average_response_time_ms": 45.2,
        "uptime_seconds": 3600,
        "timestamp": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
