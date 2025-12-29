#!/usr/bin/env python3
"""
Generate mock implementations from Swift protocols.

Usage:
    python generate_mock.py path/to/Protocol.swift

This script reads a Swift protocol definition and generates a mock implementation
following the standard naming convention.
"""

import sys
import re
from pathlib import Path


def parse_protocol(content: str) -> tuple[str, list[dict]]:
    """
    Parse protocol definition and extract protocol name and methods.

    Returns:
        Tuple of (protocol_name, list of method dictionaries)
    """
    # Extract protocol name
    protocol_match = re.search(r'protocol\s+(\w+)', content)
    if not protocol_match:
        raise ValueError("No protocol found in file")

    protocol_name = protocol_match.group(1)

    # Extract methods (simplified - handles basic cases)
    methods = []

    # Pattern to match function declarations
    func_pattern = r'func\s+(\w+)\s*\((.*?)\)\s*(?:async\s*)?(?:throws\s*)?(?:->\s*(.+?))?(?:\n|$)'

    for match in re.finditer(func_pattern, content, re.MULTILINE):
        method_name = match.group(1)
        params_str = match.group(2).strip()
        return_type = match.group(3).strip() if match.group(3) else None

        # Parse parameters
        params = []
        if params_str:
            # Simplified parameter parsing
            for param in params_str.split(','):
                param = param.strip()
                if param:
                    # Handle "label name: Type" or "name: Type"
                    param_match = re.match(r'(?:(\w+)\s+)?(\w+)\s*:\s*(.+)', param)
                    if param_match:
                        label = param_match.group(1) or param_match.group(2)
                        name = param_match.group(2)
                        param_type = param_match.group(3).strip()
                        params.append({
                            'label': label,
                            'name': name,
                            'type': param_type
                        })

        is_async = 'async' in match.group(0)
        is_throws = 'throws' in match.group(0)

        methods.append({
            'name': method_name,
            'params': params,
            'return_type': return_type,
            'is_async': is_async,
            'is_throws': is_throws
        })

    return protocol_name, methods


def capitalize_first(s: str) -> str:
    """Capitalize first letter of string."""
    return s[0].upper() + s[1:] if s else s


def generate_mock_properties(method: dict) -> str:
    """Generate mock properties for a method."""
    method_name = method['name']
    capitalized = capitalize_first(method_name)

    lines = [
        f"    // MARK: - {method_name}",
        "",
        f"    var invoked{capitalized} = false",
        f"    var invoked{capitalized}Count = 0"
    ]

    # Generate parameters tuple if there are parameters
    if method['params']:
        param_types = ', '.join([f"{p['name']}: {p['type']}" for p in method['params']])
        lines.append(f"    var invoked{capitalized}Parameters: ({param_types}, Void)?")
        lines.append(f"    var invoked{capitalized}ParametersList = [({param_types}, Void)]()")

    # Generate stubbed error for throwing methods
    if method['is_throws']:
        lines.append(f"    var stubbed{capitalized}Error: Error?")

    # Generate stubbed result for methods with return type
    if method['return_type']:
        lines.append(f"    var stubbed{capitalized}Result: {method['return_type']}!")

    return '\n'.join(lines)


def generate_mock_implementation(method: dict) -> str:
    """Generate mock method implementation."""
    method_name = method['name']
    capitalized = capitalize_first(method_name)

    # Build function signature
    params_str = ', '.join([
        f"{p['label']} {p['name']}: {p['type']}" if p['label'] != p['name']
        else f"{p['name']}: {p['type']}"
        for p in method['params']
    ])

    async_keyword = 'async ' if method['is_async'] else ''
    throws_keyword = 'throws ' if method['is_throws'] else ''
    return_clause = f" -> {method['return_type']}" if method['return_type'] else ''

    lines = [
        f"    func {method_name}({params_str}) {async_keyword}{throws_keyword}{return_clause} {{",
        f"        invoked{capitalized} = true",
        f"        invoked{capitalized}Count += 1"
    ]

    # Record parameters
    if method['params']:
        param_names = ', '.join([p['name'] for p in method['params']])
        lines.append(f"        invoked{capitalized}Parameters = ({param_names}, ())")
        lines.append(f"        invoked{capitalized}ParametersList.append(({param_names}, ()))")

    # Throw error if configured
    if method['is_throws']:
        lines.append(f"        if let error = stubbed{capitalized}Error {{")
        lines.append("            throw error")
        lines.append("        }")

    # Return stubbed result
    if method['return_type']:
        lines.append(f"        return stubbed{capitalized}Result")

    lines.append("    }")

    return '\n'.join(lines)


def generate_mock(protocol_name: str, methods: list[dict]) -> str:
    """Generate complete mock class."""
    mock_name = f"{protocol_name}Mock"

    lines = [
        f"class {mock_name}: {protocol_name} {{",
        ""
    ]

    # Generate properties for all methods
    for i, method in enumerate(methods):
        if i > 0:
            lines.append("")
        lines.append(generate_mock_properties(method))

    lines.append("")
    lines.append("    // MARK: - Protocol Implementation")
    lines.append("")

    # Generate implementations for all methods
    for i, method in enumerate(methods):
        if i > 0:
            lines.append("")
        lines.append(generate_mock_implementation(method))

    lines.append("}")

    return '\n'.join(lines)


def main():
    if len(sys.argv) != 2:
        print("Usage: python generate_mock.py path/to/Protocol.swift")
        sys.exit(1)

    file_path = Path(sys.argv[1])

    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    try:
        content = file_path.read_text()
        protocol_name, methods = parse_protocol(content)

        if not methods:
            print(f"Warning: No methods found in protocol {protocol_name}")

        mock_code = generate_mock(protocol_name, methods)

        # Output to stdout
        print(mock_code)

        # Optionally save to file
        output_file = file_path.parent / f"{protocol_name}Mock.swift"
        output_file.write_text(mock_code)
        print(f"\n✓ Mock saved to: {output_file}", file=sys.stderr)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
