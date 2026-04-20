# Design: Currency Converter API

## 1. Architecture Overview

### 1.1 Project Structure
```
currency-converter-api/
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/
│   │   │       └── currency/
│   │   │           └── converter/
│   │   │               ├── CurrencyConverterApplication.java
│   │   │               ├── config/
│   │   │               │   ├── SecurityConfig.java
│   │   │               │   └── RestTemplateConfig.java
│   │   │               ├── controller/
│   │   │               │   ├── AuthController.java
│   │   │               │   ├── ConversionController.java
│   │   │               │   └── CurrencyController.java
│   │   │               ├── service/
│   │   │               │   ├── AuthService.java
│   │   │               │   ├── ConversionService.java
│   │   │               │   └── ExchangeRateService.java
│   │   │               ├── repository/
│   │   │               │   ├── UserRepository.java
│   │   │               │   └── ConversionHistoryRepository.java
│   │   │               ├── model/
│   │   │               │   ├── User.java
│   │   │               │   ├── ConversionHistory.java
│   │   │               │   └── ExchangeRateResponse.java
│   │   │               ├── dto/
│   │   │               │   ├── ConversionRequest.java
│   │   │               │   ├── ConversionResponse.java
│   │   │               │   └── UserRegistrationRequest.java
│   │   │               ├── security/
│   │   │               │   └── ApiKeyAuthFilter.java
│   │   │               └── exception/
│   │   │                   ├── GlobalExceptionHandler.java
│   │   │                   └── InvalidCurrencyException.java
│   │   └── resources/
│   │       ├── application.properties
│   │       └── data.sql
│   └── test/
│       └── java/
│           └── com/
│               └── currency/
│                   └── converter/
│                       ├── service/
│                       └── controller/
├── pom.xml
└── README.md
```

### 1.2 Technology Stack
- **Framework**: Spring Boot 3.x
- **Database**: H2 (in-memory)
- **HTTP Client**: RestTemplate
- **JSON**: Jackson
- **Security**: Spring Security (API Key)
- **Build Tool**: Maven
- **Java Version**: 17+

## 2. Component Design

### 2.1 Domain Models

#### User Entity
```java
@Entity
public class User {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    private String username;
    
    @Column(unique = true)
    private String apiKey;
    
    private LocalDateTime createdAt;
}
```

#### ConversionHistory Entity
```java
@Entity
public class ConversionHistory {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    @ManyToOne
    private User user;
    
    private String fromCurrency;
    private String toCurrency;
    private Double amount;
    private Double convertedAmount;
    private Double exchangeRate;
    private LocalDateTime timestamp;
}
```

### 2.2 DTOs

#### ConversionRequest
```java
public class ConversionRequest {
    private String from;
    private String to;
    private Double amount;
}
```

#### ConversionResponse
```java
public class ConversionResponse {
    private String from;
    private String to;
    private Double amount;
    private Double convertedAmount;
    private Double exchangeRate;
    private LocalDateTime timestamp;
}
```

### 2.3 Service Layer

#### ExchangeRateService
```java
@Service
public class ExchangeRateService {
    private final RestTemplate restTemplate;
    private final String API_URL = "https://api.exchangerate-api.com/v4/latest/";
    
    @Cacheable(value = "exchangeRates", key = "#baseCurrency")
    public ExchangeRateResponse getRates(String baseCurrency);
    
    public Double getConversionRate(String from, String to);
    
    public List<String> getSupportedCurrencies();
}
```

#### ConversionService
```java
@Service
public class ConversionService {
    public ConversionResponse convertCurrency(ConversionRequest request, User user);
    
    public List<ConversionHistory> getUserHistory(User user, Pageable pageable);
    
    public ConversionHistory getConversionById(Long id, User user);
}
```

#### AuthService
```java
@Service
public class AuthService {
    public User registerUser(String username);
    
    public User validateApiKey(String apiKey);
    
    private String generateApiKey();
}
```

### 2.4 Controller Layer

#### ConversionController
```java
@RestController
@RequestMapping("/api")
public class ConversionController {
    @PostMapping("/convert")
    public ResponseEntity<ConversionResponse> convert(
        @RequestBody ConversionRequest request,
        @RequestHeader("X-API-Key") String apiKey
    );
    
    @GetMapping("/history")
    public ResponseEntity<Page<ConversionHistory>> getHistory(
        @RequestHeader("X-API-Key") String apiKey,
        Pageable pageable
    );
    
    @GetMapping("/history/{id}")
    public ResponseEntity<ConversionHistory> getConversionById(
        @PathVariable Long id,
        @RequestHeader("X-API-Key") String apiKey
    );
}
```

#### CurrencyController
```java
@RestController
@RequestMapping("/api")
public class CurrencyController {
    @GetMapping("/currencies")
    public ResponseEntity<List<String>> getSupportedCurrencies();
    
    @GetMapping("/rates/{baseCurrency}")
    public ResponseEntity<Map<String, Double>> getExchangeRates(
        @PathVariable String baseCurrency
    );
}
```

### 2.5 Security Configuration

#### API Key Authentication Filter
```java
@Component
public class ApiKeyAuthFilter extends OncePerRequestFilter {
    @Override
    protected void doFilterInternal(
        HttpServletRequest request,
        HttpServletResponse response,
        FilterChain filterChain
    ) throws ServletException, IOException {
        String apiKey = request.getHeader("X-API-Key");
        
        if (apiKey != null) {
            User user = authService.validateApiKey(apiKey);
            if (user != null) {
                // Set authentication
            }
        }
        
        filterChain.doFilter(request, response);
    }
}
```

## 3. API Endpoints

### 3.1 Authentication Endpoints
- **POST** `/api/auth/register`
  - Request: `{ "username": "john" }`
  - Response: `{ "username": "john", "apiKey": "abc123..." }`

### 3.2 Conversion Endpoints
- **POST** `/api/convert`
  - Headers: `X-API-Key: abc123...`
  - Request: `{ "from": "USD", "to": "INR", "amount": 100 }`
  - Response: `{ "from": "USD", "to": "INR", "amount": 100, "convertedAmount": 8300, "exchangeRate": 83.0, "timestamp": "..." }`

- **GET** `/api/history?page=0&size=10`
  - Headers: `X-API-Key: abc123...`
  - Response: Paginated list of conversion history

- **GET** `/api/history/{id}`
  - Headers: `X-API-Key: abc123...`
  - Response: Single conversion record

### 3.3 Currency Endpoints
- **GET** `/api/currencies`
  - Response: `["USD", "EUR", "INR", "GBP", ...]`

- **GET** `/api/rates/USD`
  - Response: `{ "EUR": 0.85, "INR": 83.0, "GBP": 0.73, ... }`

## 4. Database Schema

### Users Table
```sql
CREATE TABLE users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) NOT NULL,
    api_key VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Conversion History Table
```sql
CREATE TABLE conversion_history (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT NOT NULL,
    from_currency VARCHAR(3) NOT NULL,
    to_currency VARCHAR(3) NOT NULL,
    amount DOUBLE NOT NULL,
    converted_amount DOUBLE NOT NULL,
    exchange_rate DOUBLE NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

## 5. External API Integration

### ExchangeRate-API
- **Base URL**: `https://api.exchangerate-api.com/v4/latest/{currency}`
- **Response Format**:
```json
{
  "base": "USD",
  "date": "2024-01-01",
  "rates": {
    "EUR": 0.85,
    "INR": 83.0,
    "GBP": 0.73
  }
}
```

### Caching Strategy
- Cache exchange rates for 1 hour using Spring Cache
- Use `@Cacheable` annotation on rate fetching methods
- Configure cache in application.properties

## 6. Error Handling

### Exception Types
- `InvalidCurrencyException` - Invalid currency code
- `ApiKeyNotFoundException` - Missing API key
- `UnauthorizedException` - Invalid API key
- `ExternalApiException` - External API failure

### Error Response Format
```json
{
  "timestamp": "2024-01-01T10:00:00",
  "status": 400,
  "error": "Bad Request",
  "message": "Invalid currency code: XYZ",
  "path": "/api/convert"
}
```

## 7. Configuration

### application.properties
```properties
# H2 Database
spring.datasource.url=jdbc:h2:mem:currencydb
spring.h2.console.enabled=true

# JPA
spring.jpa.hibernate.ddl-auto=create-drop
spring.jpa.show-sql=true

# External API
exchange.api.url=https://api.exchangerate-api.com/v4/latest/

# Cache
spring.cache.type=simple
```

## 8. Testing Strategy

### Unit Tests
- Service layer tests with mocked dependencies
- Repository tests with H2 test database
- Controller tests with MockMvc

### Integration Tests
- End-to-end API tests
- External API integration tests (with WireMock)
- Security filter tests

## 9. Success Criteria
- All endpoints return correct responses
- Authentication works with API keys
- Conversions use real-time rates
- History is saved and retrievable
- Error handling is comprehensive
- API documentation is complete
