"""
Offline check of the whole pipeline without an LLM API key.

A scripted `FunctionModel` plays the LLM and makes typical mistakes in order, to show
that every recovery path works with the real MCP server and SPARQL engine:
  1. answers without querying           -> rejected by the output validator
  2. resolves "Eve" with find_entities
  3. query with an unknown prefix       -> engine error returned, model retries
  4. query with the property reversed   -> 0 rows + hint, model retries
  5. correct query                      -> rows
  6. final answer built from those rows

    python offline_check.py [--engine rdflib]
"""
import argparse
import asyncio
import json

from pydantic_ai import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sparql_agent import build_agent, print_trace

SCRIPT = [
    ("final", {"answer": "Eve's manager is probably Carol.", "sparql": ""}),
    ("find_entities", {"text": "Eve"}),
    ("run_sparql", {"query": "SELECT ?m WHERE { exx:Eve_Davis ex:reportsTo ?m }"}),
    ("run_sparql", {"query": "SELECT ?name WHERE { ?m ex:reportsTo ex:Eve_Davis ; rdfs:label ?name }"}),
    ("run_sparql", {"query": "SELECT ?name WHERE { ex:Eve_Davis ex:reportsTo ?m . ?m rdfs:label ?name }"}),
    ("final", None),
]


def scripted_llm(messages, info: AgentInfo) -> ModelResponse:
    step = sum(1 for m in messages if isinstance(m, ModelResponse))
    kind, args = SCRIPT[min(step, len(SCRIPT) - 1)]
    if kind == "final":
        if args is None:  # build the answer from the last successful run_sparql result
            last = [p for m in messages for p in m.parts
                    if isinstance(p, ToolReturnPart) and p.tool_name == "run_sparql" and p.outcome == "success"][-1]
            rows = json.loads(last.content)["rows"]
            args = {"answer": f"Eve's manager is {rows[0][0]}.", "sparql": SCRIPT[4][1]["query"]}
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, args)])
    return ModelResponse(parts=[ToolCallPart(kind, args)])


async def main(engine: str) -> None:
    agent = await build_agent("test", engine=engine)
    async with agent:
        result = await agent.run("Who is Eve's manager?", model=FunctionModel(scripted_llm))
    print_trace(result.all_messages())
    print("\nFINAL:", result.output)
    assert "Carol White" in result.output.answer


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["oxigraph", "rdflib"], default="oxigraph")
    asyncio.run(main(ap.parse_args().engine))
