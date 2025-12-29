---
name: swift-testing-helper
description: Create comprehensive Swift unit tests using Swift Testing framework with consistent naming conventions, mocks, and Object Mother pattern. Use when writing tests for Swift code, creating mocks from protocols, generating Object Mothers, or when the user asks to write/create/add tests.
allowed-tools: Read, Glob, Grep, Bash(swift*), Bash(python*)
---

# Swift Testing Helper

Automatically create well-structured unit tests for Swift code using Swift Testing framework with standardized patterns for mocks, Object Mothers, and naming conventions.

## Quick Start

This skill helps you create tests following these principles:
- **Swift Testing framework** (Swift 5.9+)
- **Consistent naming conventions** for test suites and test methods
- **Auto-generated mocks** from protocols
- **Object Mother pattern** for test data creation
- **Comprehensive test coverage suggestions**

## Core Testing Workflow

When asked to create tests or when analyzing Swift code:

1. **Read and analyze** the source file to understand functionality
2. **Identify test scenarios**:
   - Happy path cases
   - Edge cases (empty inputs, boundary values)
   - Error cases (invalid inputs, failures)
   - Async operations if present
3. **Generate test file** with proper naming: `{SourceFileName}Tests.swift`
4. **Create test suite** using `@Suite` with descriptive name
5. **Generate mocks** for any protocol dependencies
6. **Create Object Mothers** for complex model objects
7. **Write test methods** using naming convention: `test_{methodName}_{scenario}_{expectedOutcome}`

## Naming Conventions

### Test File Naming
```
Source file: Calculator.swift
Test file:   CalculatorTests.swift
```

### Test Suite Naming
```swift
// Pattern: {ClassName}Tests
@Suite("Calculator Tests")
struct CalculatorTests {
    // tests here
}
```

### Test Method Naming

Use descriptive names starting with `should`:

```swift
@Test("Should return correct sum when adding positive numbers")
func shouldReturnCorrectSum_whenAddingPositiveNumbers() {
    // sut is already initialized via givenSUT() in init()
    let result = sut.add(2, 3)
    #expect(result == 5)
}

@Test("Should throw error when dividing by zero")
func shouldThrowError_whenDividingByZero() {
    // sut is already initialized via givenSUT() in init()
    #expect(throws: DivisionError.self) {
        try sut.divide(10, by: 0)
    }
}
```

## Mock Generation

When a class/struct depends on protocols, automatically generate mocks following this convention:

**Naming convention for each method:**
- `invoked{MethodName}` - Boolean indicating if called
- `invoked{MethodName}Count` - Number of invocations
- `invoked{MethodName}Parameters` - Last parameters received
- `invoked{MethodName}ParametersList` - All parameters from all calls
- `stubbed{MethodName}Result` - Return value
- `stubbed{MethodName}Error` - Error to throw (if applicable)
- For closures: `shouldInvoke{MethodName}{ClosureName}` - Control closure execution

```swift
// Given protocol:
protocol UserRepository {
    func fetchUser(id: Int) async throws -> User
    func saveUser(_ user: User) async throws
}

// Generate mock:
class UserRepositoryMock: UserRepository {

    // MARK: - fetchUser

    var invokedFetchUser = false
    var invokedFetchUserCount = 0
    var invokedFetchUserParameters: (id: Int, Void)?
    var invokedFetchUserParametersList = [(id: Int, Void)]()
    var stubbedFetchUserError: Error?
    var stubbedFetchUserResult: User!

    func fetchUser(id: Int) async throws -> User {
        invokedFetchUser = true
        invokedFetchUserCount += 1
        invokedFetchUserParameters = (id, ())
        invokedFetchUserParametersList.append((id, ()))
        if let error = stubbedFetchUserError {
            throw error
        }
        return stubbedFetchUserResult
    }

    // MARK: - saveUser

    var invokedSaveUser = false
    var invokedSaveUserCount = 0
    var invokedSaveUserParameters: (user: User, Void)?
    var invokedSaveUserParametersList = [(user: User, Void)]()
    var stubbedSaveUserError: Error?

    func saveUser(_ user: User) async throws {
        invokedSaveUser = true
        invokedSaveUserCount += 1
        invokedSaveUserParameters = (user, ())
        invokedSaveUserParametersList.append((user, ()))
        if let error = stubbedSaveUserError {
            throw error
        }
    }
}
```

## Object Mother Pattern

For complex models, generate Object Mother builders:

```swift
enum UserMother {
    static func make(
        id: Int = 1,
        name: String = "John Doe",
        email: String = "john@example.com",
        age: Int = 30
    ) -> User {
        User(
            id: id,
            name: name,
            email: email,
            age: age
        )
    }

    static func makeWithInvalidEmail() -> User {
        make(email: "invalid-email")
    }

    static func makeUnderage() -> User {
        make(age: 15)
    }
}
```

## Test Structure Template

```swift
import Testing
@testable import YourModule

@Suite("ClassName Tests")
struct ClassNameTests {

    // MARK: - Properties

    var sut: UserService!
    var mockRepository: UserRepositoryMock!

    // MARK: - Setup

    init() {
        givenSUT()
    }

    func givenSUT() {
        mockRepository = UserRepositoryMock()
        sut = UserService(repository: mockRepository)
    }

    // MARK: - Tests: Happy Path

    @Test("Should return user when fetching with valid ID")
    func shouldReturnUser_whenFetchingWithValidId() async throws {
        // Given
        let expectedUser = UserMother.make(id: 1)
        mockRepository.stubbedFetchUserResult = expectedUser

        // When
        let user = try await sut.fetchUser(id: 1)

        // Then
        #expect(user.id == expectedUser.id)
        #expect(user.name == expectedUser.name)
        #expect(mockRepository.invokedFetchUserCount == 1)
    }

    // MARK: - Tests: Edge Cases

    @Test("Should throw error when fetching with negative ID")
    func shouldThrowError_whenFetchingWithNegativeId() async {
        // When/Then
        #expect(throws: ValidationError.self) {
            try await sut.fetchUser(id: -1)
        }
    }

    // MARK: - Tests: Error Cases

    @Test("Should throw error when repository fails")
    func shouldThrowError_whenRepositoryFails() async {
        // Given
        mockRepository.stubbedFetchUserError = NetworkError.serverError

        // When/Then
        #expect(throws: NetworkError.self) {
            try await sut.fetchUser(id: 1)
        }
    }
}
```

## Automatic Test Suggestions

When analyzing code, suggest tests for:
- **Each public method/function**
- **Each error path** (throws, returns nil, etc.)
- **Boundary conditions** (empty arrays, zero values, limits)
- **State changes** (mutations, property updates)
- **Async operations** (success, cancellation, timeout)
- **Protocol conformances** (all required methods)

## Swift Testing Essentials

### Assertions
```swift
#expect(value == expected)              // Equality
#expect(value != unexpected)            // Inequality
#expect(value > 0)                      // Comparison
#expect(throws: ErrorType.self) { }     // Error throwing
#expect(array.isEmpty)                  // Boolean condition
```

### Parameterized Tests
```swift
@Test(arguments: [0, 1, 5, 10, 100])
func test_isPositive_withVariousNumbers_returnsCorrectResult(number: Int) {
    let result = calculator.isPositive(number)
    #expect(result == (number > 0))
}
```

### Async Tests
```swift
@Test
func test_fetchData_withValidUrl_returnsData() async throws {
    let data = try await service.fetchData()
    #expect(data.isEmpty == false)
}
```

## Helper Scripts

### Generate Mocks from Protocol
```bash
python scripts/generate_mock.py path/to/Protocol.swift
```

### Generate Object Mother from Struct
```bash
python scripts/generate_object_mother.py path/to/Model.swift
```

### Validate Test File Structure
```bash
python scripts/validate_tests.py path/to/Tests.swift
```

## Detailed Reference

For complete patterns and advanced usage:
- **[REFERENCE.md](REFERENCE.md)**: Complete Swift Testing API reference
- **[EXAMPLES.md](EXAMPLES.md)**: Real-world examples of mocks, Object Mothers, and test patterns

## Execution

After generating tests:
```bash
swift test                           # Run all tests
swift test --filter ClassNameTests  # Run specific suite
```

## Best Practices Applied

1. **AAA Pattern**: Arrange, Act, Assert sections in each test
2. **One assertion per test**: Focus on testing one behavior
3. **Descriptive names**: Test names explain what is being tested
4. **Test independence**: Each test can run in isolation
5. **Mock verification**: Check that dependencies were called correctly
6. **Object Mothers**: Reusable test data builders
7. **MARK comments**: Organize tests by category
