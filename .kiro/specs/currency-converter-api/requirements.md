# Requirements: Currency Converter API

## 1. Overview
A RESTful API service for converting currencies using real-time exchange rates. Users can authenticate, perform conversions, and maintain a history of their transactions.

## 2. Target Audience
- Developers learning Spring Boot and REST API development
- Students practicing external API integration
- Beginners exploring authentication and database operations

## 3. User Stories and Acceptance Criteria

### 3.1 User Authentication

**US-1: As a user, I want to authenticate using an API key**
- AC 1.1: WHEN a user registers, THEN the system SHALL generate a unique API key
- AC 1.2: WHEN a user makes a request with a valid API key, THEN the system SHALL authenticate the request
- AC 1.3: WHEN a user makes a request without an API key, THEN the system SHALL return 401 Unauthorized
- AC 1.4: WHEN a user makes a request with an invalid API key, THEN the system SHALL return 403 Forbidden

### 3.2 Currency Conversion

**US-2: As a user, I want to convert amounts between currencies**
- AC 2.1: WHEN a user requests conversion with valid parameters, THEN the system SHALL return the converted amount
- AC 2.2: WHEN converting, THEN the system SHALL use real-time exchange rates from ExchangeRate-API
- AC 2.3: WHEN conversion is successful, THEN the system SHALL save the transaction to history
- AC 2.4: WHEN invalid currency codes are provided, THEN the system SHALL return 400 Bad Request

**US-3: As a user, I want to see supported currencies**
- AC 3.1: WHEN a user requests supported currencies, THEN the system SHALL return a list of all available currency codes
- AC 3.2: WHEN a user requests exchange rates, THEN the system SHALL return current rates for a base currency
- AC 3.3: WHEN rates are fetched, THEN they SHALL be cached for performance

### 3.3 Conversion History

**US-4: As a user, I want to view my conversion history**
- AC 4.1: WHEN a user requests history, THEN the system SHALL return all their past conversions
- AC 4.2: WHEN viewing history, THEN each entry SHALL include: timestamp, from currency, to currency, amount, converted amount, and exchange rate
- AC 4.3: WHEN a user requests history, THEN results SHALL be sorted by timestamp (newest first)
- AC 4.4: WHEN a user requests history with pagination, THEN the system SHALL support page and size parameters

**US-5: As a user, I want to retrieve a specific conversion by ID**
- AC 5.1: WHEN a user requests a conversion by valid ID, THEN the system SHALL return the conversion details
- AC 5.2: WHEN a user requests a conversion by invalid ID, THEN the system SHALL return 404 Not Found
- AC 5.3: WHEN a user requests another user's conversion, THEN the system SHALL return 403 Forbidden

### 3.4 API Management

**US-6: As a developer, I want clear API documentation**
- AC 6.1: WHEN accessing the API, THEN Swagger/OpenAPI documentation SHALL be available
- AC 6.2: WHEN viewing documentation, THEN all endpoints SHALL be documented with examples
- AC 6.3: WHEN errors occur, THEN responses SHALL include clear error messages and codes

## 4. Non-Functional Requirements

### 4.1 Performance
- NFR 4.1: API responses should return within 2 seconds
- NFR 4.2: Exchange rates should be cached for 1 hour to reduce external API calls
- NFR 4.3: System should handle at least 100 concurrent requests

### 4.2 Security
- NFR 4.4: API keys must be stored securely (hashed)
- NFR 4.5: All endpoints except registration must require authentication
- NFR 4.6: Sensitive data should not be logged

### 4.3 Reliability
- NFR 4.7: System should handle external API failures gracefully
- NFR 4.8: Database transactions should be atomic
- NFR 4.9: System should provide meaningful error messages

### 4.4 Usability
- NFR 4.10: API responses should follow consistent JSON structure
- NFR 4.11: HTTP status codes should be used appropriately
- NFR 4.12: API documentation should be interactive and testable

## 5. Constraints
- Must use Spring Boot framework
- Must use H2 in-memory database for development
- Must integrate with ExchangeRate-API (or similar free API)
- Must use RestTemplate or WebClient for HTTP calls
- Must use Jackson for JSON parsing

## 6. API Endpoints

### Authentication
- POST /api/auth/register - Register new user and get API key
- GET /api/auth/validate - Validate API key

### Conversion
- POST /api/convert - Convert currency
- GET /api/currencies - List supported currencies
- GET /api/rates/{baseCurrency} - Get exchange rates for base currency

### History
- GET /api/history - Get user's conversion history
- GET /api/history/{id} - Get specific conversion by ID

## 7. External Dependencies
- ExchangeRate-API (https://www.exchangerate-api.com/) - Free tier available
- Alternative: Fixer.io, CurrencyLayer, or Open Exchange Rates

## 8. Future Enhancements (Out of Scope)
- User registration with email/password
- JWT token-based authentication
- Rate limiting per user
- Favorite currency pairs
- Conversion alerts and notifications
- Historical rate charts
- Multi-currency wallet
