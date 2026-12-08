"""
SPARQL MCP server - exposes an RDF knowledge graph to any MCP client (our agent,
Claude Desktop, Cursor, the MCP Inspector ...).

Tools
    get_vocabulary()        classes, properties, sample IRIs, value lists, naming notes
    find_entities(text)     map a name from the question to IRIs via labels
    run_sparql(query)       execute a read-only SPARQL query (SELECT / ASK / CONSTRUCT / DESCRIBE)

Run (stdio transport, which is how the agent starts it):
    python sparql_mcp_server.py --kg data/company_kg.ttl --engine oxigraph
    python sparql_mcp_server.py --kg data/company_kg.ttl --engine rdflib
Or over HTTP, to inspect it with `npx @modelcontextprotocol/inspector`:
    python sparql_mcp_server.py --kg data/company_kg.ttl --http 8000

Naming notes are read from <kg file stem>.notes.md next to the graph, or from --notes.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from kg_engine import KnowledgeGraph, QueryError

parser = argparse.ArgumentParser(description="SPARQL MCP server")
parser.add_argument("--kg", default=str(Path(__file__).parent / "data" / "company_kg.ttl"))
parser.add_argument("--engine", choices=["oxigraph", "rdflib"], default="oxigraph")
parser.add_argument("--notes", default=None, help="markdown file with naming conventions")
parser.add_argument("--max-rows", type=int, default=100)
parser.add_argument("--http", type=int, default=None, help="serve streamable HTTP on this port instead of stdio")
args = parser.parse_args()

kg = KnowledgeGraph(args.kg, engine=args.engine, max_rows=args.max_rows)
notes_path = Path(args.notes) if args.notes else Path(args.kg).with_suffix(".notes.md")
NOTES = notes_path.read_text(encoding="utf-8") if notes_path.exists() else ""
VOCABULARY = kg.vocabulary(notes=NOTES)  # computed once at start-up
print(f"[sparql-mcp] loaded {args.kg} with {args.engine}", file=sys.stderr)

mcp = FastMCP(
    name="sparql-kg",
    instructions="Question answering over an RDF knowledge graph. Read the vocabulary, "
                 "resolve names with find_entities, then answer only from run_sparql results.",
)


@mcp.tool
def get_vocabulary() -> str:
    """Describe the knowledge graph: prefixes, classes with sample instance IRIs, properties
    with their observed domains/ranges, enumerated literal values and naming conventions."""
    return VOCABULARY


@mcp.tool
def find_entities(text: str, limit: int = 10) -> str:
    """Find IRIs of entities whose label (or IRI) contains all words of `text`,
    case-insensitively. Use it to turn names from the question into IRIs.

    Args:
        text: a name or part of a name, e.g. "alice" or "data science".
        limit: maximum number of matches.
    """
    hits = kg.find_entities(text, limit=limit)
    if not hits:
        return f'No entity label contains "{text}". Try a shorter or different spelling.'
    return json.dumps(hits, ensure_ascii=False)


@mcp.tool
def run_sparql(query: str) -> str:
    """Execute a read-only SPARQL 1.1 query (SELECT, ASK, CONSTRUCT or DESCRIBE) on the
    knowledge graph and return the result as JSON. Common prefixes and all prefixes listed
    in the vocabulary are pre-declared. IRIs in results are shown in prefixed form.

    Args:
        query: the SPARQL query text.
    """
    try:
        result = kg.query(query)
    except QueryError as exc:
        # ToolError is sent back to the model as an error, so it can fix the query and retry
        raise ToolError(f"Query failed - {exc}. Fix the query and call run_sparql again.") from exc
    if result.get("type") == "select" and result["row_count"] == 0:
        result["hint"] = ("The query returned no rows. If you expected results, check the IRIs "
                          "(find_entities), property directions, datatypes and literal spelling, "
                          "then try again. If the answer really is 'none', say so.")
    return json.dumps(result, ensure_ascii=False, default=str)


if __name__ == "__main__":
    if args.http:
        mcp.run(transport="http", port=args.http)
    else:
        mcp.run(show_banner=False)
