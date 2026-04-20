# Implementation Tasks: Currency Converter API

## Phase 1: Project Setup

- [ ] 1. Initialize Spring Boot Project
  - [ ] 1.1 Create Spring Boot project with Maven
  - [ ] 1.2 Add dependencies (Spring Web, Spring Data JPA, H2, Spring Security, Spring Cache)
  - [ ] 1.3 Configure application.properties
  - [ ] 1.4 Create main application class
  - [ ] 1.5 Verify project builds successfully

## Phase 2: Domain Models and Database

- [ ] 2. Create Domain Models
  - [ ] 2.1 Create User entity with JPA annotations
  - [ ] 2.2 Create ConversionHistory entity with relationships
  - [ ] 2.3 Create ExchangeRateResponse model for external API
  - [ ] 2.4 Add validation annotations

- [ ] 3. Create Repositories
  - [ ] 3.1 Create UserRepository interface
  - [ ] 3.2 Create ConversionHistoryRepository interface
  - [ ] 3.3 Add custom query methods
  - [ ] 3.4 Test repositories with H2 database

## Phase 3: DTOs and Request/Response Models

- [ ] 4. Create DTOs
  - [ ] 4.1 Create ConversionRequest DTO
  - [ ] 4.2 Create ConversionResponse DTO
  - [ ] 4.3 Create UserRegistrationRequest DTO
  - [ ] 4.4 Create ApiKeyResponse DTO
  - [ ] 4.5 Add validation annotations to DTOs

## Phase 4: External API Integration

- [ ] 5. Implement Exchange Rate Service
  - [ ] 5.1 Configure RestTemplate bean
  - [ ] 5.2 Create ExchangeRateService class
  - [ ] 5.3 Implement getRates method to fetch from external API
  - [ ] 5.4 Implement getConversionRate method
  - [ ] 5.5 Implement getSupportedCurrencies method
  - [ ] 5.6 Add caching with @Cacheable
  - [ ] 5.7 Add error handling for API failures
  - [ ] 5.8 Test with real API calls

## Phase 5: Business Logic Services

- [ ] 6. Implement Auth Service
  - [ ] 6.1 Create AuthService class
  - [ ] 6.2 Implement registerUser method
  - [ ] 6.3 Implement generateApiKey method (UUID-based)
  - [ ] 6.4 Implement validateApiKey method
  - [ ] 6.5 Add unit tests for AuthService

- [ ] 7. Implement Conversion Service
  - [ ] 7.1 Create ConversionService class
  - [ ] 7.2 Implement convertCurrency method
  - [ ] 7.3 Implement saveConversionHistory method
  - [ ] 7.4 Implement getUserHistory method with pagination
  - [ ] 7.5 Implement getConversionById method
  - [ ] 7.6 Add business logic validation
  - [ ] 7.7 Add unit tests for ConversionService

## Phase 6: Security Implementation

- [ ] 8. Implement API Key Authentication
  - [ ] 8.1 Create ApiKeyAuthFilter class
  - [ ] 8.2 Implement doFilterInternal method
  - [ ] 8.3 Extract and validate API key from header
  - [ ] 8.4 Set authentication in SecurityContext
  - [ ] 8.5 Create SecurityConfig class
  - [ ] 8.6 Configure security filter chain
  - [ ] 8.7 Define public and protected endpoints
  - [ ] 8.8 Test authentication flow

## Phase 7: REST Controllers

- [ ] 9. Implement Auth Controller
  - [ ] 9.1 Create AuthController class
  - [ ] 9.2 Implement POST /api/auth/register endpoint
  - [ ] 9.3 Add request validation
  - [ ] 9.4 Return API key in response
  - [ ] 9.5 Add error handling
  - [ ] 9.6 Test with Postman/curl

- [ ] 10. Implement Conversion Controller
  - [ ] 10.1 Create ConversionController class
  - [ ] 10.2 Implement POST /api/convert endpoint
  - [ ] 10.3 Implement GET /api/history endpoint with pagination
  - [ ] 10.4 Implement GET /api/history/{id} endpoint
  - [ ] 10.5 Add request validation
  - [ ] 10.6 Add authorization checks
  - [ ] 10.7 Test all endpoints

- [ ] 11. Implement Currency Controller
  - [ ] 11.1 Create CurrencyController class
  - [ ] 11.2 Implement GET /api/currencies endpoint
  - [ ] 11.3 Implement GET /api/rates/{baseCurrency} endpoint
  - [ ] 11.4 Add caching headers
  - [ ] 11.5 Test endpoints

## Phase 8: Exception Handling

- [ ] 12. Implement Global Exception Handler
  - [ ] 12.1 Create GlobalExceptionHandler class
  - [ ] 12.2 Create custom exception classes
  - [ ] 12.3 Handle InvalidCurrencyException
  - [ ] 12.4 Handle UnauthorizedException
  - [ ] 12.5 Handle ExternalApiException
  - [ ] 12.6 Handle validation errors
  - [ ] 12.7 Create standardized error response format
  - [ ] 12.8 Test error scenarios

## Phase 9: Testing

- [ ] 13. Write Unit Tests
  - [ ] 13.1 Test AuthService methods
  - [ ] 13.2 Test ConversionService methods
  - [ ] 13.3 Test ExchangeRateService methods
  - [ ] 13.4 Mock external API calls
  - [ ] 13.5 Achieve 80%+ code coverage

- [ ] 14. Write Integration Tests
  - [ ] 14.1 Test auth endpoints
  - [ ] 14.2 Test conversion endpoints
  - [ ] 14.3 Test currency endpoints
  - [ ] 14.4 Test authentication flow
  - [ ] 14.5 Test error scenarios
  - [ ] 14.6 Use TestRestTemplate or MockMvc

## Phase 10: Documentation and Polish

- [ ] 15. Add API Documentation
  - [ ] 15.1 Add Springdoc OpenAPI dependency
  - [ ] 15.2 Configure Swagger UI
  - [ ] 15.3 Add @Operation annotations to controllers
  - [ ] 15.4 Add example requests/responses
  - [ ] 15.5 Document authentication requirements
  - [ ] 15.6 Test Swagger UI at /swagger-ui.html

- [ ] 16. Create README and Documentation
  - [ ] 16.1 Write comprehensive README
  - [ ] 16.2 Add API endpoint documentation
  - [ ] 16.3 Add setup instructions
  - [ ] 16.4 Add example curl commands
  - [ ] 16.5 Document external API setup
  - [ ] 16.6 Add troubleshooting section

- [ ] 17. Final Testing and Cleanup
  - [ ] 17.1 Run all tests and ensure they pass
  - [ ] 17.2 Test all endpoints manually
  - [ ] 17.3 Review and clean up code
  - [ ] 17.4 Add logging where appropriate
  - [ ] 17.5 Verify H2 console works
  - [ ] 17.6 Create sample data script

## Notes
- Use ExchangeRate-API free tier (no API key required for basic usage)
- H2 console available at: http://localhost:8080/h2-console
- Swagger UI available at: http://localhost:8080/swagger-ui.html
- Focus on clean code and proper error handling
- Test with multiple currency pairs
- Ensure proper validation of currency codes
