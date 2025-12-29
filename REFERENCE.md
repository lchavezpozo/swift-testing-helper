# Swift Testing Framework - Complete Reference

This document provides comprehensive reference material for the Swift Testing framework and testing patterns.

## Table of Contents
- [Swift Testing API](#swift-testing-api)
- [Mock Patterns](#mock-patterns)
- [Object Mother Patterns](#object-mother-patterns)
- [Advanced Testing Techniques](#advanced-testing-techniques)
- [Naming Conventions Reference](#naming-conventions-reference)

---

## Swift Testing API

### @Suite Attribute

Groups related tests into a logical test suite.

```swift
// Basic suite
@Suite struct CalculatorTests {
    // tests here
}

// Suite with display name
@Suite("Calculator Functionality Tests")
struct CalculatorTests {
    // tests here
}

// Nested suites for organization
@Suite struct UserServiceTests {
    @Suite("Authentication Tests")
    struct AuthenticationTests {
        // auth-related tests
    }

    @Suite("Profile Management Tests")
    struct ProfileTests {
        // profile-related tests
    }
}
```

**Suite Lifecycle:**
```swift
@Suite struct DatabaseTests {
    let database: Database

    // Setup - runs before each test
    init() {
        database = Database.inMemory()
    }

    // Teardown - runs after each test
    deinit {
        database.close()
    }
}
```

### @Test Attribute

Marks individual test functions.

```swift
// Basic test
@Test func addition() {
    #expect(2 + 2 == 4)
}

// Test with display name
@Test("Addition returns correct sum")
func addition() {
    #expect(2 + 2 == 4)
}

// Async test
@Test func fetchUser() async throws {
    let user = try await service.fetchUser(id: 1)
    #expect(user != nil)
}

// Throwing test
@Test func divisionByZero() throws {
    #expect(throws: DivisionError.self) {
        try calculator.divide(10, by: 0)
    }
}
```

### @Test with Arguments (Parameterized Tests)

Run the same test with multiple inputs.

```swift
// Single parameter
@Test(arguments: [0, 1, -1, 100, -100])
func testAbsoluteValue(number: Int) {
    let result = abs(number)
    #expect(result >= 0)
}

// Multiple parameters
@Test(arguments: [
    (2, 3, 5),
    (0, 0, 0),
    (-1, 1, 0),
    (10, -5, 5)
])
func testAddition(a: Int, b: Int, expected: Int) {
    let result = calculator.add(a, b)
    #expect(result == expected)
}

// Using arrays for complex data
@Test(arguments: UserMother.testCases())
func testUserValidation(user: User) {
    let isValid = validator.validate(user)
    #expect(isValid == user.meetsRequirements())
}
```

### #expect() Macro

Primary assertion mechanism in Swift Testing.

```swift
// Basic equality
#expect(value == expected)

// With custom message
#expect(value == expected, "Expected \(expected) but got \(value)")

// Inequality
#expect(value != unexpected)

// Boolean conditions
#expect(array.isEmpty)
#expect(!string.isEmpty)
#expect(count > 0)

// Comparisons
#expect(result >= minimum)
#expect(temperature < boilingPoint)

// Optional unwrapping
#expect(optionalValue != nil)

// Collection membership
#expect(array.contains(element))

// Type checking
#expect(value is ExpectedType)
```

### #expect(throws:)

Test error throwing behavior.

```swift
// Expect any error
#expect(throws: Error.self) {
    try riskyOperation()
}

// Expect specific error type
#expect(throws: NetworkError.self) {
    try await fetchData()
}

// Expect specific error case
#expect(throws: ValidationError.invalidEmail) {
    try validator.validate(email: "invalid")
}

// Async throwing
@Test func networkFailure() async {
    #expect(throws: NetworkError.timeout) {
        try await service.fetchWithTimeout()
    }
}
```

### Test Traits

Modify test behavior with traits.

```swift
// Disable test
@Test(.disabled("Temporarily disabled due to flakiness"))
func flaky() {
    // test code
}

// Time limit
@Test(.timeLimit(.seconds(5)))
func slowOperation() async {
    await performSlowTask()
}

// Multiple traits
@Test(
    "User registration with timeout",
    .timeLimit(.seconds(10))
)
func testRegistration() async throws {
    try await registerUser()
}
```

---

## Mock Patterns

### Standard Mock Convention

All mocks follow this naming convention:

**For each method:**
- `invoked{MethodName}` - Boolean flag indicating if method was called
- `invoked{MethodName}Count` - Number of times method was called
- `invoked{MethodName}Parameters` - Last set of parameters received (as tuple)
- `invoked{MethodName}ParametersList` - Array of all parameters from all calls
- `stubbed{MethodName}Result` - Return value to stub
- For closures: `shouldInvoke{MethodName}{ClosureName}` - Flag to control closure execution
- For completion handlers: `stubbed{MethodName}CompletionResult` - Value to pass to completion

**Example:**

```swift
protocol UserRepository {
    func fetchUser(id: Int) async throws -> User
    func saveUser(_ user: User, completion: (Bool) -> Void) throws
}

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
    var shouldInvokeSaveUserCompletion = false
    var stubbedSaveUserCompletionResult: (Bool, Void)?
    var stubbedSaveUserError: Error?

    func saveUser(_ user: User, completion: (Bool) -> Void) throws {
        invokedSaveUser = true
        invokedSaveUserCount += 1
        invokedSaveUserParameters = (user, ())
        invokedSaveUserParametersList.append((user, ()))
        if shouldInvokeSaveUserCompletion {
            if let result = stubbedSaveUserCompletionResult {
                completion(result.0)
            }
        }
        if let error = stubbedSaveUserError {
            throw error
        }
    }
}
```

### Mock with Closures (Animation Example)

When protocols have closure parameters, use flags to control their execution:

```swift
protocol Animator {
    func animate(
        duration: TimeInterval,
        animations: () -> Void,
        completion: (Bool) -> Void
    ) -> Bool
}

class AnimatorMock: Animator {

    var invokedAnimate = false
    var invokedAnimateCount = 0
    var invokedAnimateParameters: (duration: TimeInterval, Void)?
    var invokedAnimateParametersList = [(duration: TimeInterval, Void)]()
    var shouldInvokeAnimateAnimations = false
    var stubbedAnimateCompletionResult: (Bool, Void)?
    var stubbedAnimateResult: Bool! = false

    func animate(
        duration: TimeInterval,
        animations: () -> Void,
        completion: (Bool) -> Void
    ) -> Bool {
        invokedAnimate = true
        invokedAnimateCount += 1
        invokedAnimateParameters = (duration, ())
        invokedAnimateParametersList.append((duration, ()))
        if shouldInvokeAnimateAnimations {
            animations()
        }
        if let result = stubbedAnimateCompletionResult {
            completion(result.0)
        }
        return stubbedAnimateResult
    }
}
```

### Mock Usage in Tests

```swift
@Test func userService_fetchesUser_andCachesIt() async throws {
    // Given
    let mockRepository = UserRepositoryMock()
    let expectedUser = UserMother.make(id: 1, name: "John")
    mockRepository.stubbedFetchUserResult = expectedUser

    let service = UserService(repository: mockRepository)

    // When
    let user = try await service.getUser(id: 1)

    // Then
    #expect(mockRepository.invokedFetchUser)
    #expect(mockRepository.invokedFetchUserCount == 1)
    #expect(mockRepository.invokedFetchUserParameters?.id == 1)
    #expect(user.id == expectedUser.id)
    #expect(user.name == expectedUser.name)
}

@Test func userService_whenFetchFails_throwsError() async {
    // Given
    let mockRepository = UserRepositoryMock()
    mockRepository.stubbedFetchUserError = NetworkError.timeout

    let service = UserService(repository: mockRepository)

    // When/Then
    #expect(throws: NetworkError.timeout) {
        try await service.getUser(id: 1)
    }
    #expect(mockRepository.invokedFetchUserCount == 1)
}

@Test func userService_savesUser_andCallsCompletion() throws {
    // Given
    let mockRepository = UserRepositoryMock()
    mockRepository.shouldInvokeSaveUserCompletion = true
    mockRepository.stubbedSaveUserCompletionResult = (true, ())

    let service = UserService(repository: mockRepository)
    let user = UserMother.make()

    var completionCalled = false
    var completionResult = false

    // When
    try service.saveUser(user) { success in
        completionCalled = true
        completionResult = success
    }

    // Then
    #expect(mockRepository.invokedSaveUser)
    #expect(mockRepository.invokedSaveUserCount == 1)
    #expect(completionCalled)
    #expect(completionResult == true)
}
```

### Mock with Closures (Spy Pattern)

For complex verification needs:

```swift
final class MockUserRepository: UserRepository {
    var fetchUserStub: ((Int) async throws -> User)?
    var saveUserStub: ((User) async throws -> Void)?

    var fetchUserCallCount = 0
    var saveUserCallCount = 0

    func fetchUser(id: Int) async throws -> User {
        fetchUserCallCount += 1
        if let stub = fetchUserStub {
            return try await stub(id)
        }
        fatalError("fetchUserStub not configured")
    }

    func saveUser(_ user: User) async throws {
        saveUserCallCount += 1
        if let stub = saveUserStub {
            try await stub(user)
        }
    }
}

// Usage in tests:
@Test func userService_fetchesAndCachesUser() async throws {
    // Given
    let repository = MockUserRepository()
    repository.fetchUserStub = { id in
        UserMother.make(id: id)
    }

    let service = UserService(repository: repository)

    // When
    let user = try await service.getUser(id: 1)

    // Then
    #expect(repository.fetchUserCallCount == 1)
    #expect(user.id == 1)
}
```

### Mock with Sequence (Multiple Calls)

```swift
final class MockNetworkService: NetworkService {
    var fetchResults: [Result<Data, Error>] = []
    private var fetchCallIndex = 0

    func fetch() async throws -> Data {
        defer { fetchCallIndex += 1 }

        guard fetchCallIndex < fetchResults.count else {
            fatalError("Not enough fetch results configured")
        }

        switch fetchResults[fetchCallIndex] {
        case .success(let data):
            return data
        case .failure(let error):
            throw error
        }
    }
}

// Usage:
@Test func retryMechanism_retriesOnFailure() async throws {
    // Given
    let network = MockNetworkService()
    network.fetchResults = [
        .failure(NetworkError.timeout),
        .failure(NetworkError.timeout),
        .success(Data([1, 2, 3]))
    ]

    // When
    let result = try await RetryService(network: network).fetchWithRetry(maxAttempts: 3)

    // Then
    #expect(result == Data([1, 2, 3]))
}
```

---

## Object Mother Patterns

### Basic Object Mother

```swift
enum UserMother {
    static func make(
        id: Int = 1,
        name: String = "John Doe",
        email: String = "john@example.com",
        age: Int = 30,
        isActive: Bool = true
    ) -> User {
        User(
            id: id,
            name: name,
            email: email,
            age: age,
            isActive: isActive
        )
    }

    // Named variants for common scenarios
    static func makeAdmin() -> User {
        make(id: 1, name: "Admin User", email: "admin@example.com")
    }

    static func makeInactive() -> User {
        make(isActive: false)
    }

    static func makeUnderage() -> User {
        make(age: 15)
    }

    static func makeWithInvalidEmail() -> User {
        make(email: "invalid-email")
    }
}
```

### Builder Pattern Object Mother

For complex objects with many optional parameters:

```swift
final class UserBuilder {
    private var id = 1
    private var name = "John Doe"
    private var email = "john@example.com"
    private var age = 30
    private var isActive = true
    private var roles: [Role] = []
    private var preferences: UserPreferences?

    func with(id: Int) -> UserBuilder {
        self.id = id
        return self
    }

    func with(name: String) -> UserBuilder {
        self.name = name
        return self
    }

    func with(email: String) -> UserBuilder {
        self.email = email
        return self
    }

    func with(age: Int) -> UserBuilder {
        self.age = age
        return self
    }

    func withRoles(_ roles: [Role]) -> UserBuilder {
        self.roles = roles
        return self
    }

    func build() -> User {
        User(
            id: id,
            name: name,
            email: email,
            age: age,
            isActive: isActive,
            roles: roles,
            preferences: preferences
        )
    }
}

enum UserMother {
    static func builder() -> UserBuilder {
        UserBuilder()
    }

    static func make() -> User {
        builder().build()
    }

    static func makeAdmin() -> User {
        builder()
            .with(name: "Admin")
            .withRoles([.admin, .user])
            .build()
    }
}

// Usage:
let user = UserMother.builder()
    .with(id: 42)
    .with(email: "test@example.com")
    .with(age: 25)
    .build()
```

### Object Mother with Test Data Sets

```swift
enum UserMother {
    // Individual makers
    static func make(
        id: Int = 1,
        name: String = "John Doe"
    ) -> User {
        User(id: id, name: name)
    }

    // Collections for parameterized tests
    static func validUsers() -> [User] {
        [
            make(id: 1, name: "Alice"),
            make(id: 2, name: "Bob"),
            make(id: 3, name: "Charlie")
        ]
    }

    static func invalidUsers() -> [User] {
        [
            make(id: -1, name: "Invalid ID"),
            make(id: 1, name: ""),  // Empty name
            make(id: 0, name: "Zero ID")
        ]
    }

    // Test case tuples
    static func validationTestCases() -> [(user: User, isValid: Bool)] {
        [
            (make(id: 1, name: "Valid"), true),
            (make(id: -1, name: "Invalid"), false),
            (make(id: 1, name: ""), false)
        ]
    }
}

// Usage in parameterized tests:
@Test(arguments: UserMother.validUsers())
func allValidUsers_passValidation(user: User) {
    #expect(validator.isValid(user))
}
```

---

## Advanced Testing Techniques

### Testing Async/Await Code

```swift
@Suite struct AsyncServiceTests {
    var service: AsyncService!

    init() {
        service = AsyncService()
    }

    @Test func fetchData_returnsExpectedData() async throws {
        // When
        let data = try await service.fetchData()

        // Then
        #expect(data.isEmpty == false)
    }

    @Test func concurrentFetches_handleCorrectly() async throws {
        // When
        async let fetch1 = service.fetchData()
        async let fetch2 = service.fetchData()

        let results = try await [fetch1, fetch2]

        // Then
        #expect(results.count == 2)
    }
}
```

### Testing Actor Isolation

```swift
actor UserCache {
    private var cache: [Int: User] = [:]

    func store(_ user: User) {
        cache[user.id] = user
    }

    func get(id: Int) -> User? {
        cache[id]
    }
}

@Suite struct UserCacheTests {
    @Test func store_makesUserRetrievable() async {
        // Given
        let cache = UserCache()
        let user = UserMother.make(id: 1)

        // When
        await cache.store(user)
        let retrieved = await cache.get(id: 1)

        // Then
        #expect(retrieved?.id == user.id)
    }
}
```

### Testing Combine Publishers

```swift
import Combine

@Suite struct PublisherTests {
    @Test func publisher_emitsExpectedValues() async throws {
        // Given
        let publisher = [1, 2, 3, 4, 5].publisher

        // When
        var values: [Int] = []
        for await value in publisher.values {
            values.append(value)
        }

        // Then
        #expect(values == [1, 2, 3, 4, 5])
    }
}
```

### Testing Protocol Extensions

```swift
protocol Validatable {
    func validate() -> Bool
}

extension Validatable where Self: User {
    func validate() -> Bool {
        !name.isEmpty && age >= 18
    }
}

@Suite struct ValidatableTests {
    @Test func user_withValidData_passesValidation() {
        let user = UserMother.make(name: "John", age: 25)
        #expect(user.validate())
    }

    @Test func user_underage_failsValidation() {
        let user = UserMother.make(age: 15)
        #expect(user.validate() == false)
    }
}
```

---

## Naming Conventions Reference

### Test Suite Names

Pattern: `{ClassName}Tests`

```swift
Calculator.swift         → @Suite struct CalculatorTests
UserService.swift        → @Suite struct UserServiceTests
NetworkManager.swift     → @Suite struct NetworkManagerTests
```

### Test Method Names

Pattern: `should{ExpectedOutcome}_when{Scenario}`

Use BDD-style naming that reads like a sentence:

Examples:
```swift
// Method: add(_:_:)
func shouldReturnSum_whenAddingPositiveNumbers()
func shouldReturnSum_whenAddingNegativeNumbers()
func shouldReturnOtherNumber_whenAddingZero()

// Method: divide(_:by:)
func shouldReturnQuotient_whenDividingWithValidDivisor()
func shouldThrowError_whenDividingByZero()
func shouldReturnNegativeQuotient_whenDividingWithNegativeDivisor()

// Method: fetchUser(id:)
func shouldReturnUser_whenFetchingWithValidId()
func shouldThrowError_whenFetchingWithInvalidId()
func shouldThrowNetworkError_whenNetworkFails()
```

### Mock Class Names

Pattern: `Mock{ProtocolName}` or `Mock{ClassName}`

```swift
protocol UserRepository    → class MockUserRepository
protocol NetworkService   → class MockNetworkService
protocol DataStore        → class MockDataStore
```

### Object Mother Names

Pattern: `{ModelName}Mother`

```swift
struct User               → enum UserMother
struct Product           → enum ProductMother
struct Order             → enum OrderMother
```

---

## Test Organization with MARK

```swift
@Suite struct UserServiceTests {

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

    // MARK: - Tests: Initialization

    @Test func shouldSetRepository_whenInitialized() {
        #expect(sut.repository != nil)
    }

    // MARK: - Tests: Fetching Users

    @Test func shouldReturnUser_whenFetchingWithValidId() async throws {
        // test implementation
    }

    @Test func shouldThrowError_whenFetchingWithInvalidId() async throws {
        // test implementation
    }

    // MARK: - Tests: Saving Users

    @Test func shouldSucceed_whenSavingValidUser() async throws {
        // test implementation
    }

    // MARK: - Tests: Edge Cases

    @Test func shouldThrowError_whenFetchingWithNegativeId() async {
        // test implementation
    }

    // MARK: - Tests: Error Handling

    @Test func shouldPropagateError_whenRepositoryFails() async {
        // test implementation
    }
}
```

---

## Quick Reference Checklist

When creating tests, ensure:

- [ ] Test file named `{SourceFile}Tests.swift`
- [ ] `@Suite` with descriptive name
- [ ] Mocks for all protocol dependencies
- [ ] Object Mothers for complex models
- [ ] Test methods follow naming convention
- [ ] Tests organized with MARK comments
- [ ] AAA pattern (Arrange, Act, Assert) in each test
- [ ] One behavior tested per test method
- [ ] Happy path, edge cases, and error cases covered
- [ ] Async functions tested with `async` keyword
- [ ] Throwing functions tested with `#expect(throws:)`
- [ ] Mock call counts verified where relevant
