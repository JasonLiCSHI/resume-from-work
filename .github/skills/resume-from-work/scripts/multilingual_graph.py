import importlib.metadata
from pathlib import PurePosixPath


LANGUAGES = {
    ".cs": "csharp", ".java": "java", ".js": "javascript", ".jsx": "javascript",
    ".mjs": "javascript", ".cjs": "javascript", ".ts": "typescript", ".tsx": "tsx",
    ".go": "go", ".rs": "rust", ".c": "c", ".h": "c", ".cc": "cpp",
    ".cpp": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".hh": "cpp",
    ".rb": "ruby", ".php": "php", ".kt": "kotlin", ".kts": "kotlin",
    ".swift": "swift",
}

DEFINITIONS = {
    "class_declaration": "class", "interface_declaration": "interface",
    "struct_declaration": "struct", "record_declaration": "class",
    "enum_declaration": "enum", "annotation_type_declaration": "interface",
    "function_declaration": "function", "method_declaration": "function",
    "constructor_declaration": "function", "method_definition": "function",
    "function_definition": "function", "type_spec": "type", "type_alias_declaration": "type",
    "struct_item": "struct", "enum_item": "enum", "trait_item": "interface",
    "type_item": "type", "function_item": "function", "class_specifier": "class",
    "struct_specifier": "struct", "enum_specifier": "enum",
    "class": "class", "module": "module", "method": "function",
    "singleton_method": "function", "function_definition_statement": "function",
    "interface_specifier": "interface",
}

IDENTIFIERS = {
    "identifier", "type_identifier", "field_identifier", "property_identifier",
    "simple_identifier", "constant", "name",
}


def load_parsers():
    try:
        pack = importlib.metadata.version("tree-sitter-language-pack")
        runtime = importlib.metadata.version("tree-sitter")
        csharp = importlib.metadata.version("tree-sitter-c-sharp")
        if pack != "0.13.0":
            raise RuntimeError(
                f"Multilingual graphs require tree-sitter-language-pack 0.13.0; found {pack}. "
                "Install scripts/requirements-graph.txt."
            )
        from tree_sitter_language_pack import get_parser
    except (ImportError, importlib.metadata.PackageNotFoundError) as error:
        raise RuntimeError(
            "Multilingual code graphs require the optional dependencies. "
            "Install them with: python -m pip install -r scripts/requirements-graph.txt"
        ) from error
    try:
        parsers = {language: get_parser(language) for language in sorted(set(LANGUAGES.values()))}
    except (LookupError, OSError, TypeError, ValueError) as error:
        raise RuntimeError(f"Cannot load a multilingual parser: {error}") from error
    return parsers, f"{pack}-{runtime}-{csharp}"


def language_for(path):
    return LANGUAGES.get(PurePosixPath(path).suffix.lower())


def declaration_name(node):
    name = node.child_by_field_name("name")
    if name:
        return name
    if node.type == "function_definition":
        name = node.child_by_field_name("declarator")
        while name and name.type not in IDENTIFIERS:
            name = name.child_by_field_name("declarator") or name.child_by_field_name("name")
        return name
    if node.type in {"class_declaration", "function_declaration"}:
        return next((child for child in node.named_children if child.type in IDENTIFIERS), None)
    return None


def parse_source(parser, contents):
    contents.decode("utf-8", errors="strict")
    root = parser.parse(contents).root_node
    definitions = []
    identifiers = []
    declaration_positions = set()
    nodes = [root]
    while nodes:
        node = nodes.pop()
        nodes.extend(reversed(node.named_children))
        kind = DEFINITIONS.get(node.type)
        if node.type == "variable_declarator":
            value = node.child_by_field_name("value")
            if value and value.type in {"arrow_function", "function_expression", "function"}:
                kind = "function"
        if kind:
            name = declaration_name(node)
            if name and name.type in IDENTIFIERS:
                declaration_positions.add((name.start_byte, name.end_byte))
                definitions.append((contents[name.start_byte:name.end_byte].decode("utf-8"), kind, name.start_point[0] + 1))
        if node.type in IDENTIFIERS:
            identifiers.append(node)
    references = [
        (contents[node.start_byte:node.end_byte].decode("utf-8"), node.start_point[0] + 1, node.start_point[1] + 1)
        for node in identifiers if (node.start_byte, node.end_byte) not in declaration_positions
    ]
    return definitions, references, root.has_error
