# Design Document

## Overview

The AI-based Sentiment Analysis and Summarization System for MCA21 consultation comments is a modern web application that leverages state-of-the-art transformer models to provide automated analysis of public consultation feedback. The system follows a microservices architecture with clear separation between the frontend dashboard, backend API, AI processing layer, and data storage.

Based on recent research, the system will use RoBERTa for sentiment analysis (achieving 95-96% accuracy), T5 for text summarization (consistently outperforming BART in comparative studies), and TF-IDF with RAKE for keyword extraction. The architecture prioritizes scalability, real-time processing, and user experience for policy analysts and administrators.

## Architecture

The system follows a layered architecture pattern with the following components:

```mermaid
graph TB
    subgraph "Frontend Layer"
        A[React Dashboard]
        B[Chart.js Visualizations]
        C[Authentication UI]
    end
    
    subgraph "API Gateway Layer"
        D[FastAPI Backend]
        E[JWT Authentication]
        F[Rate Limiting]
    end
    
    subgraph "AI Processing Layer"
        G[RoBERTa Sentiment Analyzer]
        H[T5 Summarizer]
        I[TF-IDF Keyword Extractor]
        J[Preprocessing Pipeline]
    end
    
    subgraph "Data Layer"
        K[MongoDB Database]
        L[File Storage]
        M[Cache Layer]
    end
    
    A --> D
    B --> D
    C --> E
    D --> G
    D --> H
    D --> I
    D --> J
    D --> K
    D --> L
    G --> M
    H --> M
    I --> M
```

### Technology Stack

**Frontend:**
- React.js 18+ with TypeScript for type safety
- Tailwind CSS for responsive design
- Chart.js for interactive visualizations
- WordCloud.js for keyword visualization
- Axios for API communication

**Backend:**
- FastAPI with Python 3.9+ for high-performance async API
- Pydantic for data validation and serialization
- JWT for stateless authentication
- Motor for async MongoDB operations
- Celery for background task processing

**AI/ML:**
- Hugging Face Transformers library
- RoBERTa-base model for sentiment analysis
- T5-base model for text summarization
- scikit-learn for TF-IDF and preprocessing
- NLTK/spaCy for text preprocessing

**Database:**
- MongoDB for document storage and flexibility
- Redis for caching and session management
- GridFS for file storage

## Components and Interfaces

### Authentication Service

The Authentication Service manages user access and role-based permissions using JWT tokens.

```python
class AuthenticationService:
    def authenticate_user(self, credentials: UserCredentials) -> AuthToken
    def register_user(self, user_data: UserRegistration) -> User
    def validate_token(self, token: str) -> TokenValidation
    def refresh_token(self, refresh_token: str) -> AuthToken
    def get_user_permissions(self, user_id: str) -> List[Permission]
```

**Interfaces:**
- `POST /auth/login` - User authentication
- `POST /auth/register` - User registration
- `POST /auth/refresh` - Token refresh
- `GET /auth/me` - Current user info

### Upload Handler

The Upload Handler processes various file formats and manages comment ingestion.

```python
class UploadHandler:
    def process_csv_upload(self, file: UploadFile) -> UploadResult
    def process_excel_upload(self, file: UploadFile) -> UploadResult
    def validate_comment_data(self, comments: List[CommentData]) -> ValidationResult
    def store_comments(self, comments: List[CommentData]) -> StorageResult
    def get_upload_progress(self, upload_id: str) -> ProgressStatus
```

**Interfaces:**
- `POST /upload/csv` - CSV file upload
- `POST /upload/excel` - Excel file upload
- `POST /upload/manual` - Manual comment entry
- `GET /upload/progress/{upload_id}` - Upload progress

### AI Processing Pipeline

The AI Processing Pipeline orchestrates the analysis workflow using transformer models.

```python
class SentimentAnalyzer:
    def __init__(self, model_name: str = "roberta-base")
    def analyze_sentiment(self, text: str) -> SentimentResult
    def batch_analyze(self, texts: List[str]) -> List[SentimentResult]
    def get_confidence_score(self, result: SentimentResult) -> float

class TextSummarizer:
    def __init__(self, model_name: str = "t5-base")
    def generate_summary(self, texts: List[str], max_length: int = 150) -> str
    def generate_custom_summary(self, texts: List[str], params: SummaryParams) -> str

class KeywordExtractor:
    def extract_keywords(self, texts: List[str]) -> List[Keyword]
    def calculate_tfidf_scores(self, texts: List[str]) -> TFIDFResult
    def cluster_topics(self, keywords: List[Keyword]) -> List[TopicCluster]
```

**Interfaces:**
- `POST /analyze/sentiment` - Sentiment analysis
- `POST /analyze/summarize` - Text summarization
- `POST /analyze/keywords` - Keyword extraction
- `POST /analyze/batch` - Batch processing

### Visualization Engine

The Visualization Engine generates charts and visual representations of analysis results.

```python
class VisualizationEngine:
    def generate_sentiment_distribution(self, data: List[SentimentResult]) -> ChartData
    def create_word_cloud_data(self, keywords: List[Keyword]) -> WordCloudData
    def generate_trend_analysis(self, data: List[CommentAnalysis]) -> TrendData
    def create_topic_clusters_viz(self, clusters: List[TopicCluster]) -> ClusterViz
```

**Interfaces:**
- `GET /visualizations/sentiment-distribution` - Sentiment charts
- `GET /visualizations/word-cloud` - Word cloud data
- `GET /visualizations/trends` - Trend analysis
- `GET /visualizations/topics` - Topic clustering

### Report Generator

The Report Generator creates exportable reports in various formats.

```python
class ReportGenerator:
    def generate_excel_report(self, analysis_data: AnalysisData) -> ExcelReport
    def generate_pdf_report(self, analysis_data: AnalysisData) -> PDFReport
    def export_raw_data(self, filters: DataFilters) -> CSVExport
    def schedule_report(self, report_config: ReportConfig) -> ScheduledReport
```

**Interfaces:**
- `POST /reports/excel` - Excel report generation
- `POST /reports/pdf` - PDF report generation
- `GET /reports/export` - Raw data export
- `POST /reports/schedule` - Schedule reports

## Data Models

### User Model
```python
class User:
    id: ObjectId
    name: str
    email: str
    password_hash: str
    role: UserRole  # ADMIN, ANALYST
    created_at: datetime
    last_login: datetime
    is_active: bool
```

### Comment Model
```python
class Comment:
    comment_id: ObjectId
    comment_text: str
    original_language: str
    date_submitted: datetime
    source: str
    user_id: ObjectId
    metadata: Dict[str, Any]
    
    # Analysis Results
    sentiment: SentimentResult
    keywords: List[Keyword]
    processed_at: datetime
```

### Analysis Result Models
```python
class SentimentResult:
    label: str  # positive, negative, neutral
    confidence_score: float
    model_version: str
    processed_at: datetime

class Keyword:
    text: str
    frequency: int
    tfidf_score: float
    topic_cluster: Optional[str]

class Summary:
    summary_id: ObjectId
    original_comment_ids: List[ObjectId]
    summary_text: str
    summary_length: int
    model_version: str
    generated_at: datetime
```

### Report Model
```python
class Report:
    report_id: ObjectId
    title: str
    report_type: str  # excel, pdf, csv
    filters_applied: Dict[str, Any]
    generated_by: ObjectId
    generated_at: datetime
    file_path: str
    status: str  # pending, completed, failed
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Before defining the correctness properties, I need to analyze the acceptance criteria from the requirements document to determine which ones are testable as properties.

### Property 1: Authentication and Authorization Integrity
*For any* valid user credentials and role assignment, the authentication system should successfully authenticate users, create accounts with correct roles, and reject invalid credentials while maintaining proper access controls.
**Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5**

### Property 2: File Upload Processing Completeness
*For any* valid file upload (CSV, Excel, or manual entry), the upload handler should successfully parse all valid comments, store them with complete metadata, and provide appropriate error handling for invalid data.
**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6**

### Property 3: Sentiment Analysis Consistency
*For any* comment text, the sentiment analyzer should classify it with a valid sentiment label (positive, negative, neutral), provide confidence scores, and store results linked to the original comment.
**Validates: Requirements 3.1, 3.2, 3.4, 3.5**

### Property 4: Summarization Functionality
*For any* collection of comments, the summarizer should generate summaries with configurable length parameters and support regeneration with different settings.
**Validates: Requirements 4.1, 4.4, 4.5**

### Property 5: Keyword Extraction and Analysis
*For any* set of comments, the keyword extractor should identify keywords with frequency and relevance scores, support topic clustering, and update analysis in real-time as new comments are added.
**Validates: Requirements 5.1, 5.3, 5.4, 5.5**

### Property 6: Dashboard Visualization Accuracy
*For any* dataset, the visualization engine should display accurate comment counts, sentiment distributions, word clouds, and recent comments with proper filtering capabilities and real-time updates.
**Validates: Requirements 6.1, 6.2, 6.3, 6.4, 6.5, 6.6**

### Property 7: Report Generation Completeness
*For any* analysis dataset, the report generator should create complete reports in multiple formats (Excel, PDF, CSV) with all metadata and support scheduled generation.
**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5**

### Property 8: Multilingual Processing Consistency
*For any* comment in supported languages, the system should detect language automatically, perform accurate analysis in the original language, and maintain language metadata throughout processing.
**Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5**

### Property 9: Performance and Scalability Requirements
*For any* bulk upload operation, the system should process at least 1000 comments per minute, support concurrent processing, and provide progress indicators for long-running operations.
**Validates: Requirements 9.1, 9.3, 9.5**

### Property 10: Security and Privacy Protection
*For any* user action and data operation, the system should encrypt stored data, enforce password policies, maintain audit logs, provide anonymization options, and implement role-based access controls.
**Validates: Requirements 10.1, 10.2, 10.3, 10.4, 10.5**

## Error Handling

The system implements comprehensive error handling across all layers:

### API Layer Error Handling
- **Authentication Errors**: Invalid credentials, expired tokens, insufficient permissions
- **Validation Errors**: Invalid file formats, malformed data, missing required fields
- **Rate Limiting**: Request throttling for API protection
- **Server Errors**: Internal processing failures with appropriate error codes

### AI Processing Error Handling
- **Model Loading Errors**: Fallback mechanisms for model initialization failures
- **Processing Timeouts**: Graceful handling of long-running AI operations
- **Memory Management**: Batch processing limits to prevent memory overflow
- **Language Detection Failures**: Default language assignment for undetected languages

### Data Layer Error Handling
- **Database Connection Errors**: Connection pooling and retry mechanisms
- **Data Integrity Errors**: Validation before storage and rollback capabilities
- **Storage Capacity**: Monitoring and alerts for storage limits
- **Backup and Recovery**: Automated backup procedures and data recovery protocols

### User Experience Error Handling
- **Progressive Error Messages**: User-friendly error descriptions with actionable guidance
- **Graceful Degradation**: Partial functionality when some services are unavailable
- **Retry Mechanisms**: Automatic retry for transient failures
- **Error Logging**: Comprehensive logging for debugging and monitoring

## Testing Strategy

The testing strategy employs a dual approach combining unit testing and property-based testing to ensure comprehensive coverage and correctness validation.

### Property-Based Testing Configuration

The system uses **Hypothesis** for Python property-based testing with the following configuration:
- **Minimum 100 iterations** per property test to ensure statistical significance
- **Custom generators** for domain-specific data (comments, user credentials, file formats)
- **Shrinking strategies** to find minimal failing examples
- **Timeout configuration** for long-running AI model tests

Each property test references its corresponding design document property using the tag format:
**Feature: mca21-sentiment-analysis, Property {number}: {property_text}**

### Unit Testing Strategy

Unit tests complement property tests by focusing on:
- **Specific examples** that demonstrate correct behavior for known inputs
- **Edge cases** such as empty files, malformed data, boundary conditions
- **Integration points** between components (API endpoints, database operations)
- **Error conditions** and exception handling scenarios
- **Mock testing** for external dependencies (AI models, file systems)

### Testing Framework Selection
- **pytest** for unit testing with fixtures and parametrization
- **Hypothesis** for property-based testing with custom strategies
- **pytest-asyncio** for testing async FastAPI endpoints
- **mongomock** for database testing without external dependencies
- **httpx** for API client testing

### AI Model Testing Approach
- **Model validation** using known test datasets with expected outputs
- **Performance benchmarking** to ensure processing speed requirements
- **Accuracy testing** with labeled datasets for sentiment analysis
- **Regression testing** to prevent model performance degradation
- **A/B testing** framework for comparing different model versions

### Test Data Management
- **Synthetic data generation** for privacy-compliant testing
- **Multilingual test datasets** for language processing validation
- **Large-scale test data** for performance and scalability testing
- **Anonymized real data** samples for realistic testing scenarios

The comprehensive testing approach ensures that both individual components work correctly (unit tests) and that universal properties hold across all possible inputs (property tests), providing confidence in system reliability and correctness.