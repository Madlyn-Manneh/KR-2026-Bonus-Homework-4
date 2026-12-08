"""
Part 2 - Text-to-SPARQL agent over a knowledge graph, using MCP.

Same idea as the Text-to-SQL agent of part 1, with SQL replaced by SPARQL and SQLite
replaced by a SPARQL engine (pyoxigraph or rdflib).  The engine sits behind an MCP
server (sparql_mcp_server.py), which the agent starts as a subprocess and talks to
over stdio.

How the agent works
  1. At start-up it calls the server's `get_vocabulary` tool and puts the vocabulary
     (classes, properties, sample IRIs, value lists, naming conventions) in the system prompt.
  2. The system prompt also has a few Text-to-SPARQL examples.  They show query *shapes*
     only and have no results, so they never let the model answer without querying.
  3. The model resolves names with `find_entities`, writes SPARQL and runs it with
     `run_sparql`.  Syntax errors come back as tool errors and empty results come back
     with a hint, so the model revises and tries again (up to --max-attempts).
  4. An output validator rejects any final answer given before at least one successful
     `run_sparql` call, so the agent cannot answer from memory.

Usage
    export OPENAI_API_KEY=...                       # or GROQ_API_KEY / GOOGLE_API_KEY / ...
    python sparql_agent.py "Who is Eve's manager?"
    python sparql_agent.py -i --trace               # interactive, prints every tool call
    python sparql_agent.py --model groq:llama-3.3-70b-versatile --engine rdflib "..."
    python sparql_agent.py --kg path/to/other_kg.ttl --notes path/to/notes.md -i
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from fastmcp import Client  # noqa: E402
from fastmcp.client.transports import PythonStdioTransport  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402
from pydantic_ai import (Agent, ModelRetry, RunContext, ToolCallPart, ToolReturnPart,  # noqa: E402
                         UnexpectedModelBehavior, UsageLimitExceeded, UsageLimits)
from pydantic_ai.mcp import MCPToolset  # noqa: E402

HERE = Path(__file__).parent
DEFAULT_MODEL = os.getenv("KGQA_MODEL", "openai:gpt-4o-mini")
DEFAULT_KG = HERE / "data" / "company_kg.ttl"

# ----------------------------------------------------------------------------- prompt

SYSTEM_PROMPT = """\
You are a question-answering agent over an RDF knowledge graph. You answer questions in
natural language by writing SPARQL 1.1 queries and executing them with the tools.

TOOLS
- find_entities(text): find the IRI of an entity mentioned in the question (search by label).
- run_sparql(query): execute a read-only SPARQL query and get the result rows as JSON.
- get_vocabulary(): the vocabulary below, if you need to see it again.

VOCABULARY OF THE GRAPH
{vocabulary}

METHOD
1. Map every named entity in the question to an IRI. Use the naming conventions above; if
   you are not sure of an IRI, call find_entities first. Never invent properties or classes
   that are not in the vocabulary.
2. Write ONE SPARQL query that answers the whole question. Prefer returning rdfs:label
   values instead of bare IRIs. Use aggregates (COUNT, SUM, AVG, MAX), ORDER BY, FILTER,
   OPTIONAL, FILTER NOT EXISTS and property paths (p+, p/q, ^p) where needed.
3. Execute it with run_sparql. Then judge the result:
   - error -> read the message, fix the query, run it again;
   - zero rows or an implausible result -> check IRIs, property directions, datatypes and
     literal values, and try a revised query;
   You may make up to {max_attempts} attempts. If the result really is empty after
   checking, the answer is "none"/"no".
4. Answer ONLY from the rows returned by run_sparql. Do not use outside knowledge and do
   not guess. Do not copy facts from the examples below - they contain no data.
5. Give a short, direct answer in natural language (names, numbers, units), and report
   the final SPARQL query that the answer is based on.

EXAMPLES (they show query patterns only; their results are NOT given, so you must always
run your own query to learn anything about the data)
{examples}
"""

EXAMPLES = """\
Q: Which skills does Quinn Taylor have?
SPARQL: SELECT ?skill WHERE { ex:Quinn_Taylor ex:hasSkill ?s . ?s rdfs:label ?skill }

Q: How many projects does the Data Science department own?
SPARQL: SELECT (COUNT(?p) AS ?n) WHERE { ?p a ex:Project ; ex:ownedBy ex:dept_DataScience }

Q: Who reports to Grace, directly or indirectly?
(first: find_entities("Grace") -> ex:Grace_Lee)
SPARQL: SELECT ?name WHERE { ?e ex:reportsTo+ ex:Grace_Lee ; rdfs:label ?name }

Q: Which completed project has the largest budget?
SPARQL: SELECT ?name ?budget WHERE { ?p a ex:Project ; ex:status "completed" ; ex:budget ?budget ;
        rdfs:label ?name } ORDER BY DESC(?budget) LIMIT 1

Q: Does anybody in a Munich office know Python?
SPARQL: ASK { ?e ex:basedIn/ex:locatedIn ex:Munich ; ex:hasSkill ex:skill_Python }

Q: Which employees are not working on any project?
SPARQL: SELECT ?name WHERE { ?e a ex:Employee ; rdfs:label ?name
        FILTER NOT EXISTS { ?e ex:worksOn ?p } }
"""


class KGAnswer(BaseModel):
    """Final answer of the agent."""

    answer: str = Field(description="short natural-language answer, based only on query results")
    sparql: str = Field(description="the final SPARQL query whose results support the answer")


# ----------------------------------------------------------------------------- agent

def make_client(kg: Path, engine: str, notes: Path | None) -> Client:
    server_args = ["--kg", str(kg), "--engine", engine]
    if notes:
        server_args += ["--notes", str(notes)]
    env = {**os.environ, "FASTMCP_LOG_LEVEL": os.getenv("FASTMCP_LOG_LEVEL", "CRITICAL")}
    transport = PythonStdioTransport(HERE / "sparql_mcp_server.py", args=server_args, env=env,
                                     python_cmd=sys.executable, cwd=str(HERE))
    return Client(transport)


async def fetch_vocabulary(client: Client) -> str:
    async with client:
        result = await client.call_tool("get_vocabulary")
    return result.content[0].text


def successful_sparql_calls(messages) -> list[str]:
    """SPARQL queries in this run whose run_sparql call succeeded."""
    calls = {p.tool_call_id: p for m in messages for p in m.parts
             if isinstance(p, ToolCallPart) and p.tool_name == "run_sparql"}
    ok = [p.tool_call_id for m in messages for p in m.parts
          if isinstance(p, ToolReturnPart) and p.tool_name == "run_sparql" and p.outcome == "success"]
    return [calls[i].args_as_dict().get("query", "") for i in ok if i in calls]


async def build_agent(model: str, kg: Path = DEFAULT_KG, engine: str = "oxigraph",
                      notes: Path | None = None, max_attempts: int = 4,
                      vocab_in_prompt: bool = True, examples: bool = True) -> Agent:
    client = make_client(kg, engine, notes)
    vocabulary = await fetch_vocabulary(client) if vocab_in_prompt else \
        "(not included - call get_vocabulary before writing any query)"
    instructions = SYSTEM_PROMPT.format(vocabulary=vocabulary, max_attempts=max_attempts,
                                        examples=EXAMPLES if examples else "(none)")

    toolset = MCPToolset(client, max_retries=max_attempts, tool_error_behavior="retry")
    agent = Agent(model, output_type=KGAnswer, instructions=instructions, toolsets=[toolset],
                  retries=max_attempts, defer_model_check=True)

    @agent.output_validator
    def must_query_graph(ctx: RunContext, output: KGAnswer) -> KGAnswer:
        if not successful_sparql_calls(ctx.messages):
            raise ModelRetry("You have not executed any SPARQL query successfully yet. "
                             "Answer only from run_sparql results: write a query and run it first.")
        return output

    return agent


async def ask(agent: Agent, question: str, model=None, trace: bool = False) -> KGAnswer:
    result = await agent.run(question, model=model, usage_limits=UsageLimits(request_limit=20))
    if trace:
        print_trace(result.all_messages())
    return result.output


def print_trace(messages) -> None:
    for m in messages:
        for p in m.parts:
            if isinstance(p, ToolCallPart) and p.tool_name != "final_result":
                arg = p.args_as_dict()
                print(f"  -> {p.tool_name}: " + (arg.get("query") or arg.get("text") or str(arg)).strip())
            elif isinstance(p, ToolReturnPart) and p.tool_name == "final_result" and p.outcome != "success":
                print(f"  !! final answer rejected: {str(p.content)[:300]}")
            elif isinstance(p, ToolReturnPart) and p.tool_name != "final_result":
                text = str(p.content)
                print(f"  <- [{p.outcome}] {text[:300]}{' ...' if len(text) > 300 else ''}")
            elif type(p).__name__ == "RetryPromptPart":
                print(f"  !! retry: {str(p.content)[:300]}")


# ----------------------------------------------------------------------------- CLI

DEMO_QUESTIONS = [
    "Who earns the most?",
    "How many engineers are there?",
    "Who was hired in 2024?",
    "Who is Eve's manager, and which projects does that manager lead?",
]


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="*")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="Pydantic AI model string, e.g. openai:gpt-4o-mini")
    ap.add_argument("--kg", type=Path, default=DEFAULT_KG, help="RDF file (.ttl, .nt, .rdf, .owl, .jsonld ...)")
    ap.add_argument("--engine", choices=["oxigraph", "rdflib"], default="oxigraph")
    ap.add_argument("--notes", type=Path, default=None, help="naming conventions (default: <kg>.notes.md)")
    ap.add_argument("--max-attempts", type=int, default=4)
    ap.add_argument("--no-vocab-in-prompt", action="store_true", help="ablation: the agent must call get_vocabulary")
    ap.add_argument("--no-examples", action="store_true", help="ablation: no few-shot examples")
    ap.add_argument("--trace", action="store_true", help="print tool calls and results")
    ap.add_argument("-i", "--interactive", action="store_true")
    a = ap.parse_args()

    agent = await build_agent(a.model, a.kg.resolve(), a.engine, a.notes, a.max_attempts,
                              not a.no_vocab_in_prompt, not a.no_examples)
    questions = [" ".join(a.question)] if a.question else ([] if a.interactive else DEMO_QUESTIONS)

    async def answer(q: str) -> None:
        try:
            out = await ask(agent, q, trace=a.trace)
            print(f"A: {out.answer}\nSPARQL:\n{out.sparql}")
        except (UnexpectedModelBehavior, UsageLimitExceeded) as exc:
            print(f"A: could not answer within the attempt limit ({exc.message.split('.')[0]}).")

    async with agent:  # keeps one MCP server process alive for all questions
        for q in questions:
            print(f"\nQ: {q}")
            await answer(q)
        if a.interactive:
            while (q := input("\nQuestion (empty to quit): ").strip()):
                await answer(q)


if __name__ == "__main__":
    asyncio.run(main())
