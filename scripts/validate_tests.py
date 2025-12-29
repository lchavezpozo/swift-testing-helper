#!/usr/bin/env python3
"""
Validate Swift test files follow the standard conventions.

Usage:
    python validate_tests.py path/to/Tests.swift

This script checks that test files follow the conventions:
- Uses Swift Testing framework (@Suite, @Test)
- Has sut property with forced unwrapping
- Has givenSUT() method
- Test methods follow should...when... naming
- Proper MARK comments organization
"""

import sys
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List


@dataclass
class ValidationResult:
    check_name: str
    passed: bool
    message: str = ""


def check_imports(content: str) -> ValidationResult:
    """Check if file imports Testing framework."""
    has_import = re.search(r'^import\s+Testing', content, re.MULTILINE)
    return ValidationResult(
        "Imports Testing framework",
        bool(has_import),
        "Missing 'import Testing'" if not has_import else ""
    )


def check_suite_attribute(content: str) -> ValidationResult:
    """Check if file has @Suite attribute."""
    has_suite = re.search(r'@Suite', content)
    return ValidationResult(
        "Has @Suite attribute",
        bool(has_suite),
        "Missing @Suite declaration" if not has_suite else ""
    )


def check_sut_property(content: str) -> ValidationResult:
    """Check if file has sut property with forced unwrapping."""
    sut_pattern = re.search(r'var\s+sut:\s*\w+!', content)
    return ValidationResult(
        "Has 'sut' property with forced unwrapping",
        bool(sut_pattern),
        "Missing 'var sut: Type!' property" if not sut_pattern else ""
    )


def check_given_sut_method(content: str) -> ValidationResult:
    """Check if file has givenSUT() method."""
    given_sut = re.search(r'func\s+givenSUT\(\)\s*\{', content)
    return ValidationResult(
        "Has givenSUT() method",
        bool(given_sut),
        "Missing 'func givenSUT() { }' method" if not given_sut else ""
    )


def check_test_methods_naming(content: str) -> ValidationResult:
    """Check if test methods follow should...when... naming convention."""
    # Find all @Test methods
    test_methods = re.findall(r'@Test[^\n]*\n\s*func\s+(\w+)', content)

    if not test_methods:
        return ValidationResult(
            "Test methods follow naming convention",
            False,
            "No test methods found"
        )

    invalid_names = []
    for method_name in test_methods:
        if not method_name.startswith('should'):
            invalid_names.append(method_name)

    if invalid_names:
        return ValidationResult(
            "Test methods follow 'should...when...' naming",
            False,
            f"Test methods don't follow convention: {', '.join(invalid_names[:3])}"
        )

    return ValidationResult(
        "Test methods follow 'should...when...' naming",
        True,
        f"All {len(test_methods)} test methods follow convention"
    )


def check_mark_comments(content: str) -> ValidationResult:
    """Check for MARK comments organization."""
    expected_marks = [
        r'//\s*MARK:\s*-\s*Properties',
        r'//\s*MARK:\s*-\s*Setup'
    ]

    missing_marks = []
    for mark_pattern in expected_marks:
        if not re.search(mark_pattern, content, re.IGNORECASE):
            mark_name = mark_pattern.split('\\s*')[-1].strip()
            missing_marks.append(mark_name)

    if missing_marks:
        return ValidationResult(
            "Has proper MARK comments",
            False,
            f"Missing MARK comments: {', '.join(missing_marks)}"
        )

    return ValidationResult(
        "Has proper MARK comments",
        True,
        "Has Properties and Setup MARK sections"
    )


def check_init_calls_given_sut(content: str) -> ValidationResult:
    """Check if init() calls givenSUT()."""
    init_pattern = r'init\(\)\s*\{[^}]*givenSUT\(\)'
    has_pattern = re.search(init_pattern, content, re.DOTALL)

    return ValidationResult(
        "init() calls givenSUT()",
        bool(has_pattern),
        "init() should call givenSUT()" if not has_pattern else ""
    )


def check_test_structure(content: str) -> ValidationResult:
    """Check if tests use Given/When/Then comments."""
    test_functions = re.findall(
        r'@Test[^\n]*\n\s*func\s+\w+[^{]*\{(.*?)(?=\n\s*(?:@Test|func\s+given|//\s*MARK|\}))',
        content,
        re.DOTALL
    )

    if not test_functions:
        return ValidationResult(
            "Tests use Given/When/Then structure",
            False,
            "No test functions found to validate"
        )

    structured_tests = 0
    for test_body in test_functions:
        if re.search(r'//\s*Given', test_body) or re.search(r'//\s*When', test_body):
            structured_tests += 1

    ratio = structured_tests / len(test_functions)

    return ValidationResult(
        "Tests use Given/When/Then structure",
        ratio >= 0.5,
        f"{structured_tests}/{len(test_functions)} tests use AAA pattern"
    )


def validate_test_file(file_path: Path) -> List[ValidationResult]:
    """Run all validation checks on a test file."""
    content = file_path.read_text()

    checks = [
        check_imports(content),
        check_suite_attribute(content),
        check_sut_property(content),
        check_given_sut_method(content),
        check_init_calls_given_sut(content),
        check_test_methods_naming(content),
        check_mark_comments(content),
        check_test_structure(content)
    ]

    return checks


def print_results(results: List[ValidationResult]) -> bool:
    """Print validation results and return whether all passed."""
    print("\n" + "="*60)
    print("Swift Test File Validation Results")
    print("="*60 + "\n")

    all_passed = True

    for result in results:
        status = "✓" if result.passed else "✗"
        color = "\033[92m" if result.passed else "\033[91m"
        reset = "\033[0m"

        print(f"{color}{status}{reset} {result.check_name}")

        if result.message:
            indent = "  "
            if result.passed:
                print(f"{indent}\033[90m{result.message}\033[0m")
            else:
                print(f"{indent}\033[91m{result.message}\033[0m")
                all_passed = False

    print("\n" + "="*60)

    if all_passed:
        print("\033[92m✓ All checks passed!\033[0m")
    else:
        failed_count = sum(1 for r in results if not r.passed)
        print(f"\033[91m✗ {failed_count} check(s) failed\033[0m")

    print("="*60 + "\n")

    return all_passed


def main():
    if len(sys.argv) != 2:
        print("Usage: python validate_tests.py path/to/Tests.swift")
        sys.exit(1)

    file_path = Path(sys.argv[1])

    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    if not file_path.name.endswith('.swift'):
        print(f"Error: File must be a Swift file (.swift)")
        sys.exit(1)

    try:
        results = validate_test_file(file_path)
        all_passed = print_results(results)

        sys.exit(0 if all_passed else 1)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
