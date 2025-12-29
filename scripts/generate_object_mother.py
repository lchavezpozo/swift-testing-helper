#!/usr/bin/env python3
"""
Generate Object Mother pattern builders from Swift structs/classes.

Usage:
    python generate_object_mother.py path/to/Model.swift

This script reads a Swift struct/class definition and generates an Object Mother
with a builder pattern for creating test instances.
"""

import sys
import re
from pathlib import Path


def parse_struct_or_class(content: str) -> tuple[str, list[dict]]:
    """
    Parse struct/class definition and extract type name and properties.

    Returns:
        Tuple of (type_name, list of property dictionaries)
    """
    # Extract struct or class name
    type_match = re.search(r'(?:struct|class)\s+(\w+)', content)
    if not type_match:
        raise ValueError("No struct or class found in file")

    type_name = type_match.group(1)

    # Extract properties (simplified - handles basic cases)
    properties = []

    # Pattern to match property declarations
    prop_pattern = r'(?:let|var)\s+(\w+)\s*:\s*([^=\n]+?)(?:\s*=\s*(.+?))?(?:\n|$)'

    for match in re.finditer(prop_pattern, content, re.MULTILINE):
        name = match.group(1).strip()
        prop_type = match.group(2).strip()
        default_value = match.group(3).strip() if match.group(3) else None

        # Infer default value based on type if not provided
        if not default_value:
            default_value = infer_default_value(prop_type)

        properties.append({
            'name': name,
            'type': prop_type,
            'default': default_value
        })

    return type_name, properties


def infer_default_value(type_str: str) -> str:
    """Infer a reasonable default value for a Swift type."""
    type_str = type_str.strip()

    # Handle optionals
    if type_str.endswith('?'):
        return 'nil'

    # Common types
    if type_str == 'String':
        return '"Test"'
    elif type_str == 'Int':
        return '1'
    elif type_str == 'Double' or type_str == 'Float':
        return '1.0'
    elif type_str == 'Bool':
        return 'true'
    elif type_str.startswith('[') and type_str.endswith(']'):
        return '[]'
    elif type_str == 'UUID':
        return 'UUID()'
    elif type_str == 'Date':
        return 'Date()'
    else:
        # For custom types, use a placeholder
        return f'{type_str}()'


def generate_object_mother(type_name: str, properties: list[dict]) -> str:
    """Generate Object Mother enum with make function."""
    lines = [
        f"enum {type_name}Mother {{",
        "    static func make("
    ]

    # Generate parameters for make function
    for i, prop in enumerate(properties):
        separator = ',' if i < len(properties) - 1 else ''
        lines.append(f"        {prop['name']}: {prop['type']} = {prop['default']}{separator}")

    lines.append(f"    ) -> {type_name} {{")
    lines.append(f"        {type_name}(")

    # Generate property assignments
    for i, prop in enumerate(properties):
        separator = ',' if i < len(properties) - 1 else ''
        lines.append(f"            {prop['name']}: {prop['name']}{separator}")

    lines.append("        )")
    lines.append("    }")
    lines.append("}")

    return '\n'.join(lines)


def generate_builder_object_mother(type_name: str, properties: list[dict]) -> str:
    """Generate Object Mother with Builder pattern for complex objects."""
    lines = [
        f"final class {type_name}Builder {{",
        ""
    ]

    # Generate private properties with defaults
    for prop in properties:
        lines.append(f"    private var {prop['name']} = {prop['default']}")

    lines.append("")

    # Generate with methods for each property
    for prop in properties:
        lines.append(f"    func with({prop['name']}: {prop['type']}) -> {type_name}Builder {{")
        lines.append(f"        self.{prop['name']} = {prop['name']}")
        lines.append("        return self")
        lines.append("    }")
        lines.append("")

    # Generate build method
    lines.append(f"    func build() -> {type_name} {{")
    lines.append(f"        {type_name}(")

    for i, prop in enumerate(properties):
        separator = ',' if i < len(properties) - 1 else ''
        lines.append(f"            {prop['name']}: {prop['name']}{separator}")

    lines.append("        )")
    lines.append("    }")
    lines.append("}")
    lines.append("")

    # Generate enum wrapper
    lines.append(f"enum {type_name}Mother {{")
    lines.append(f"    static func builder() -> {type_name}Builder {{")
    lines.append(f"        {type_name}Builder()")
    lines.append("    }")
    lines.append("")
    lines.append(f"    static func make() -> {type_name} {{")
    lines.append("        builder().build()")
    lines.append("    }")
    lines.append("}")

    return '\n'.join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: python generate_object_mother.py path/to/Model.swift [--builder]")
        sys.exit(1)

    file_path = Path(sys.argv[1])
    use_builder = '--builder' in sys.argv

    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    try:
        content = file_path.read_text()
        type_name, properties = parse_struct_or_class(content)

        if not properties:
            print(f"Warning: No properties found in {type_name}")

        # Generate Object Mother
        if use_builder or len(properties) > 5:
            mother_code = generate_builder_object_mother(type_name, properties)
            pattern = "Builder pattern"
        else:
            mother_code = generate_object_mother(type_name, properties)
            pattern = "Simple pattern"

        # Output to stdout
        print(mother_code)

        # Optionally save to file
        output_file = file_path.parent / f"{type_name}Mother.swift"
        output_file.write_text(mother_code)
        print(f"\n✓ Object Mother ({pattern}) saved to: {output_file}", file=sys.stderr)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
