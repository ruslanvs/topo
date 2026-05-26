#!/usr/bin/env python3
"""Convert a Grafo JSON document to Mermaid flowchart syntax."""

import json
import sys

SHAPE_MAP = {
    "database": "[({})]",
    "cache": "[({})]",
    "storage": "[({})]",
    "queue": "{{{{{}}}}}",
    "gateway": "{{{{{}}}}}",
    "decision": "{{{}}}",
    "person": "([{}])",
    "event": "([{}])",
    "worker": "({})",
    "function": "({})",
}

EDGE_STYLES = {
    "request": "-->",
    "query": "-->",
    "flow": "-->",
    "sync": "-->",
    "response": "-.->",
    "data_flow": "-.->",
    "async": "-..->",
    "publish": "-..->",
    "event": "-..->",
    "subscribe": "-.->",
    "dependency": "-..->",
}


def mermaid_id(path: str) -> str:
    return path.replace("-", "_").replace(".", "_")


def shape_wrap(title: str, node_type: str | None) -> str:
    pattern = SHAPE_MAP.get(node_type or "", "[{}]")
    return pattern.format(title)


def render_node(key: str, node: dict, prefix: str, lines: list[str], indent: int):
    full_path = f"{prefix}.{key}" if prefix else key
    mid = mermaid_id(full_path)
    pad = "    " * indent
    children = node.get("nodes")

    if children:
        title = node.get("title", key)
        lines.append(f"{pad}subgraph {mid}[{title}]")
        for child_key, child_node in children.items():
            render_node(child_key, child_node, full_path, lines, indent + 1)
        render_edges(node.get("edges", {}), full_path, lines, indent + 1)
        lines.append(f"{pad}end")
    else:
        title = node.get("title", key)
        node_type = node.get("type")
        shape = shape_wrap(title, node_type)
        lines.append(f"{pad}{mid}{shape}")


def resolve_ref(ref: str, scope: str) -> str:
    if scope:
        return f"{scope}.{ref}"
    return ref


def render_edges(edges: dict, scope: str, lines: list[str], indent: int):
    pad = "    " * indent
    for _key, edge in edges.items():
        from_path = resolve_ref(edge["from"], scope)
        to_path = resolve_ref(edge["to"], scope)
        from_id = mermaid_id(from_path)
        to_id = mermaid_id(to_path)
        arrow = EDGE_STYLES.get(edge.get("type", ""), "-->")
        label = edge.get("label")
        if label:
            lines.append(f"{pad}{from_id} {arrow}|{label}| {to_id}")
        else:
            lines.append(f"{pad}{from_id} {arrow} {to_id}")


def convert(doc: dict) -> str:
    direction = doc.get("direction", "TD")
    lines = [f"flowchart {direction}"]

    for key, node in doc.get("nodes", {}).items():
        render_node(key, node, "", lines, 1)

    render_edges(doc.get("edges", {}), "", lines, 1)

    return "\n".join(lines)


def main():
    if len(sys.argv) < 2:
        print("Usage: grafo2mermaid.py <file.grafo.json>", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1]) as f:
        doc = json.load(f)

    print(convert(doc))


if __name__ == "__main__":
    main()
