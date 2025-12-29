# Swift Testing Examples

Real-world examples demonstrating mocks, Object Mothers, and comprehensive test patterns.

## Table of Contents
- [Complete Test File Example](#complete-test-file-example)
- [Mock Examples](#mock-examples)
- [Object Mother Examples](#object-mother-examples)
- [Advanced Test Scenarios](#advanced-test-scenarios)

---

## Complete Test File Example

### Source Code

**UserService.swift**
```swift
import Foundation

enum UserServiceError: Error {
    case invalidUserId
    case networkError
    case userNotFound
}

protocol UserRepository {
    func fetchUser(id: Int) async throws -> User
    func saveUser(_ user: User) async throws
    func deleteUser(id: Int) async throws
}

class UserService {
    private let repository: UserRepository
    private var cache: [Int: User] = [:]

    init(repository: UserRepository) {
        self.repository = repository
    }

    func getUser(id: Int) async throws -> User {
        guard id > 0 else {
            throw UserServiceError.invalidUserId
        }

        if let cached = cache[id] {
            return cached
        }

        let user = try await repository.fetchUser(id: id)
        cache[id] = user
        return user
    }

    func updateUser(_ user: User) async throws {
        guard user.id > 0 else {
            throw UserServiceError.invalidUserId
        }

        try await repository.saveUser(user)
        cache[user.id] = user
    }

    func clearCache() {
        cache.removeAll()
    }
}
```

### Complete Test File

**UserServiceTests.swift**
```swift
import Testing
@testable import YourModule

@Suite("UserService Tests")
struct UserServiceTests {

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

    // MARK: - Tests: getUser - Happy Path

    @Test("Should return user and cache it when getting with valid ID")
    func shouldReturnUserAndCacheIt_whenGettingWithValidId() async throws {
        // Given
        let expectedUser = UserMother.make(id: 1, name: "John Doe")
        mockRepository.stubbedFetchUserResult = expectedUser

        // When
        let user = try await sut.getUser(id: 1)

        // Then
        #expect(mockRepository.invokedFetchUser)
        #expect(mockRepository.invokedFetchUserCount == 1)
        #expect(mockRepository.invokedFetchUserParameters?.id == 1)
        #expect(user.id == expectedUser.id)
        #expect(user.name == expectedUser.name)
    }

    @Test("Should use cache on second call when getting user twice")
    func shouldUseCacheOnSecondCall_whenGettingUserTwice() async throws {
        // Given
        let expectedUser = UserMother.make(id: 1)
        mockRepository.stubbedFetchUserResult = expectedUser

        // When
        let user1 = try await sut.getUser(id: 1)
        let user2 = try await sut.getUser(id: 1)

        // Then
        #expect(mockRepository.invokedFetchUserCount == 1) // Only called once
        #expect(user1.id == user2.id)
    }

    // MARK: - Tests: getUser - Edge Cases

    @Test("Should throw invalid user ID error when getting with zero ID")
    func shouldThrowInvalidUserIdError_whenGettingWithZeroId() async {
        // When/Then
        #expect(throws: UserServiceError.invalidUserId) {
            try await sut.getUser(id: 0)
        }
        #expect(mockRepository.invokedFetchUser == false)
    }

    @Test("Should throw invalid user ID error when getting with negative ID")
    func shouldThrowInvalidUserIdError_whenGettingWithNegativeId() async {
        // When/Then
        #expect(throws: UserServiceError.invalidUserId) {
            try await sut.getUser(id: -1)
        }
        #expect(mockRepository.invokedFetchUser == false)
    }

    // MARK: - Tests: getUser - Error Handling

    @Test("Should propagate error when repository fails")
    func shouldPropagateError_whenRepositoryFails() async {
        // Given
        mockRepository.stubbedFetchUserError = UserServiceError.networkError

        // When/Then
        #expect(throws: UserServiceError.networkError) {
            try await sut.getUser(id: 1)
        }
        #expect(mockRepository.invokedFetchUserCount == 1)
    }

    // MARK: - Tests: updateUser - Happy Path

    @Test("Should save to repository and update cache when updating user")
    func shouldSaveToRepositoryAndUpdateCache_whenUpdatingUser() async throws {
        // Given
        let user = UserMother.make(id: 1, name: "Updated Name")

        // When
        try await sut.updateUser(user)

        // Then
        #expect(mockRepository.invokedSaveUser)
        #expect(mockRepository.invokedSaveUserCount == 1)
        #expect(mockRepository.invokedSaveUserParameters?.user.id == user.id)
    }

    // MARK: - Tests: updateUser - Edge Cases

    @Test("Should throw error when updating with invalid ID")
    func shouldThrowError_whenUpdatingWithInvalidId() async {
        // Given
        let user = UserMother.make(id: -1)

        // When/Then
        #expect(throws: UserServiceError.invalidUserId) {
            try await sut.updateUser(user)
        }
        #expect(mockRepository.invokedSaveUser == false)
    }

    // MARK: - Tests: clearCache

    @Test("Should remove all cached users when clearing cache")
    func shouldRemoveAllCachedUsers_whenClearingCache() async throws {
        // Given
        let user = UserMother.make(id: 1)
        mockRepository.stubbedFetchUserResult = user
        _ = try await sut.getUser(id: 1) // Cache the user
        #expect(mockRepository.invokedFetchUserCount == 1)

        // When
        sut.clearCache()
        mockRepository.stubbedFetchUserResult = user // Reset for second call
        _ = try await sut.getUser(id: 1)

        // Then
        #expect(mockRepository.invokedFetchUserCount == 2) // Called twice, cache was cleared
    }
}
```

### Mock Implementation

**UserRepositoryMock.swift**
```swift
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
        invokedSaveUserParametersList.append((user, ()))}
        if let error = stubbedSaveUserError {
            throw error
        }
    }

    // MARK: - deleteUser

    var invokedDeleteUser = false
    var invokedDeleteUserCount = 0
    var invokedDeleteUserParameters: (id: Int, Void)?
    var invokedDeleteUserParametersList = [(id: Int, Void)]()
    var stubbedDeleteUserError: Error?

    func deleteUser(id: Int) async throws {
        invokedDeleteUser = true
        invokedDeleteUserCount += 1
        invokedDeleteUserParameters = (id, ())
        invokedDeleteUserParametersList.append((id, ()))
        if let error = stubbedDeleteUserError {
            throw error
        }
    }
}
```

### Object Mother Implementation

**UserMother.swift**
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

    // Collections for parameterized tests
    static func validUsers() -> [User] {
        [
            make(id: 1, name: "Alice", age: 25),
            make(id: 2, name: "Bob", age: 35),
            make(id: 3, name: "Charlie", age: 40)
        ]
    }
}
```

---

## Mock Examples

### Mock with Closures and Completion Handlers

**Source Protocol:**
```swift
protocol Animator {
    func animate(
        duration: TimeInterval,
        animations: () -> Void,
        completion: (Bool) -> Void
    ) -> Bool
}
```

**Mock Implementation:**
```swift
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

**Usage in Tests:**
```swift
@Test("Animator calls animations and completion")
func test_animate_callsAnimationsAndCompletion() {
    // Given
    let mock = AnimatorMock()
    mock.shouldInvokeAnimateAnimations = true
    mock.stubbedAnimateCompletionResult = (true, ())
    mock.stubbedAnimateResult = true

    var animationsCalled = false
    var completionCalled = false
    var completionResult = false

    // When
    let result = mock.animate(duration: 0.3) {
        animationsCalled = true
    } completion: { success in
        completionCalled = true
        completionResult = success
    }

    // Then
    #expect(mock.invokedAnimate)
    #expect(mock.invokedAnimateCount == 1)
    #expect(mock.invokedAnimateParameters?.duration == 0.3)
    #expect(animationsCalled)
    #expect(completionCalled)
    #expect(completionResult == true)
    #expect(result == true)
}
```

### Mock with Multiple Parameters

**Source Protocol:**
```swift
protocol ProductService {
    func searchProducts(
        query: String,
        category: String?,
        minPrice: Double,
        maxPrice: Double
    ) async throws -> [Product]
}
```

**Mock Implementation:**
```swift
class ProductServiceMock: ProductService {

    var invokedSearchProducts = false
    var invokedSearchProductsCount = 0
    var invokedSearchProductsParameters: (query: String, category: String?, minPrice: Double, maxPrice: Double)?
    var invokedSearchProductsParametersList = [(query: String, category: String?, minPrice: Double, maxPrice: Double)]()
    var stubbedSearchProductsError: Error?
    var stubbedSearchProductsResult: [Product]!

    func searchProducts(
        query: String,
        category: String?,
        minPrice: Double,
        maxPrice: Double
    ) async throws -> [Product] {
        invokedSearchProducts = true
        invokedSearchProductsCount += 1
        invokedSearchProductsParameters = (query, category, minPrice, maxPrice)
        invokedSearchProductsParametersList.append((query, category, minPrice, maxPrice))
        if let error = stubbedSearchProductsError {
            throw error
        }
        return stubbedSearchProductsResult
    }
}
```

**Usage in Tests:**
```swift
@Test("Search products with all parameters passes them correctly")
func test_searchProducts_withAllParameters_passesThemCorrectly() async throws {
    // Given
    let mock = ProductServiceMock()
    let expectedProducts = [ProductMother.make()]
    mock.stubbedSearchProductsResult = expectedProducts

    // When
    let products = try await mock.searchProducts(
        query: "laptop",
        category: "electronics",
        minPrice: 500.0,
        maxPrice: 2000.0
    )

    // Then
    #expect(mock.invokedSearchProducts)
    #expect(mock.invokedSearchProductsParameters?.query == "laptop")
    #expect(mock.invokedSearchProductsParameters?.category == "electronics")
    #expect(mock.invokedSearchProductsParameters?.minPrice == 500.0)
    #expect(mock.invokedSearchProductsParameters?.maxPrice == 2000.0)
    #expect(products.count == 1)
}
```

---

## Object Mother Examples

### Simple Object Mother

```swift
struct User {
    let id: Int
    let name: String
    let email: String
}

enum UserMother {
    static func make(
        id: Int = 1,
        name: String = "John Doe",
        email: String = "john@example.com"
    ) -> User {
        User(id: id, name: name, email: email)
    }

    static func makeAdmin() -> User {
        make(id: 1, name: "Admin", email: "admin@example.com")
    }

    static func makeGuest() -> User {
        make(id: 0, name: "Guest", email: "guest@example.com")
    }
}
```

### Builder Pattern Object Mother

```swift
struct Product {
    let id: Int
    let name: String
    let price: Double
    let stock: Int
    let tags: [String]
    let isAvailable: Bool
}

final class ProductBuilder {
    private var id = 1
    private var name = "Test Product"
    private var price = 99.99
    private var stock = 10
    private var tags: [String] = []
    private var isAvailable = true

    func with(id: Int) -> ProductBuilder {
        self.id = id
        return self
    }

    func with(name: String) -> ProductBuilder {
        self.name = name
        return self
    }

    func with(price: Double) -> ProductBuilder {
        self.price = price
        return self
    }

    func with(stock: Int) -> ProductBuilder {
        self.stock = stock
        return self
    }

    func with(tags: [String]) -> ProductBuilder {
        self.tags = tags
        return self
    }

    func withAvailability(_ isAvailable: Bool) -> ProductBuilder {
        self.isAvailable = isAvailable
        return self
    }

    func build() -> Product {
        Product(
            id: id,
            name: name,
            price: price,
            stock: stock,
            tags: tags,
            isAvailable: isAvailable
        )
    }
}

enum ProductMother {
    static func builder() -> ProductBuilder {
        ProductBuilder()
    }

    static func make() -> Product {
        builder().build()
    }

    static func makeOutOfStock() -> Product {
        builder()
            .with(stock: 0)
            .withAvailability(false)
            .build()
    }

    static func makeExpensive() -> Product {
        builder()
            .with(price: 9999.99)
            .with(tags: ["premium", "luxury"])
            .build()
    }
}
```

**Usage:**
```swift
@Test("Product with zero stock is unavailable")
func test_product_withZeroStock_isUnavailable() {
    // Given
    let product = ProductMother.makeOutOfStock()

    // Then
    #expect(product.stock == 0)
    #expect(product.isAvailable == false)
}

@Test("Custom product using builder")
func test_customProduct_usingBuilder() {
    // Given
    let product = ProductMother.builder()
        .with(id: 42)
        .with(name: "Custom Widget")
        .with(price: 29.99)
        .with(tags: ["new", "featured"])
        .build()

    // Then
    #expect(product.id == 42)
    #expect(product.name == "Custom Widget")
    #expect(product.tags.contains("new"))
}
```

---

## Advanced Test Scenarios

### Parameterized Tests with Object Mothers

```swift
enum UserMother {
    static func validationTestCases() -> [(user: User, isValid: Bool, reason: String)] {
        [
            (make(id: 1, name: "Valid", email: "valid@example.com"), true, "all valid"),
            (make(id: -1, name: "Invalid", email: "valid@example.com"), false, "negative ID"),
            (make(id: 1, name: "", email: "valid@example.com"), false, "empty name"),
            (make(id: 1, name: "Valid", email: "invalid"), false, "invalid email"),
            (make(id: 0, name: "Zero", email: "zero@example.com"), false, "zero ID")
        ]
    }
}

@Test(arguments: UserMother.validationTestCases())
func test_userValidation_withVariousInputs_returnsExpectedResult(
    testCase: (user: User, isValid: Bool, reason: String)
) {
    // When
    let isValid = validator.validate(testCase.user)

    // Then
    #expect(isValid == testCase.isValid, "Failed: \(testCase.reason)")
}
```

### Testing Async Sequences

```swift
@Test("User repository emits all users")
func test_userRepository_emitsAllUsers() async throws {
    // Given
    let mock = UserRepositoryMock()
    let expectedUsers = UserMother.validUsers()
    mock.stubbedFetchAllUsersResult = expectedUsers

    // When
    var receivedUsers: [User] = []
    for await user in mock.fetchAllUsersStream() {
        receivedUsers.append(user)
    }

    // Then
    #expect(receivedUsers.count == expectedUsers.count)
    #expect(receivedUsers.first?.id == expectedUsers.first?.id)
}
```

### Testing with Multiple Mocks

```swift
@Test("Service coordinates between repository and cache")
func test_service_coordinatesBetweenRepositoryAndCache() async throws {
    // Given
    let mockRepository = UserRepositoryMock()
    let mockCache = CacheMock()
    let service = UserService(
        repository: mockRepository,
        cache: mockCache
    )

    let user = UserMother.make(id: 1)
    mockRepository.stubbedFetchUserResult = user

    // When
    _ = try await service.getUser(id: 1)

    // Then
    #expect(mockRepository.invokedFetchUserCount == 1)
    #expect(mockCache.invokedSetCount == 1)
    #expect(mockCache.invokedSetParameters?.key == "user_1")
}
```

### Testing Error Recovery

```swift
@Test("Service retries on network error and succeeds")
func test_service_retriesOnNetworkError_andSucceeds() async throws {
    // Given
    let mock = NetworkServiceMock()
    mock.fetchResults = [
        .failure(NetworkError.timeout),
        .failure(NetworkError.timeout),
        .success(Data([1, 2, 3]))
    ]

    let service = RetryService(network: mock, maxRetries: 3)

    // When
    let data = try await service.fetchWithRetry()

    // Then
    #expect(mock.invokedFetchCount == 3)
    #expect(data == Data([1, 2, 3]))
}
```
