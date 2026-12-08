# Bonus Homework 4: Question Answering over a Knowledge Graph with a SPARQL MCP Agent

Two question-answering agents that take natural-language questions:

1. **Part 1, Text-to-SQL.** A reproduction of the dev.to tutorial *"How to Build a Text-to-SQL Agent with Python in 10 Minutes"* (Pydantic AI + SQLite). It is ported to Pydantic AI v2, whose API differs from the tutorial's.
2. **Part 2, Text-to-SPARQL over MCP.** The same agent with SQL replaced by SPARQL and SQLite replaced by a SPARQL engine (**pyoxigraph** by default, **rdflib** as an alternative). The engine runs behind an **MCP server**, and the agent connects to it as an MCP client.

```
kgqa_hw4/
├── requirements.txt
├── part1_text2sql/
│   ├── sql_agent.py            # tutorial agent: employees table, run_query tool, ModelRetry on errors
│   └── offline_check.py        # runs the agent with a scripted model (no API key)
└── part2_text2sparql/
    ├── build_kg.py             # builds data/company_kg.ttl (461 triples)
    ├── data/company_kg.ttl     # the knowledge graph
    ├── data/company_kg.notes.md# naming conventions added to the vocabulary
    ├── kg_engine.py            # pyoxigraph/rdflib wrapper, vocabulary extraction, entity search
    ├── sparql_mcp_server.py    # MCP server: get_vocabulary, find_entities, run_sparql
    ├── sparql_agent.py         # the agent (MCP client)
    ├── evaluate.py             # 12 questions with gold SPARQL, automatic scoring
    └── offline_check.py        # end-to-end run with a scripted model (no API key)
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate      # Python 3.11+
pip install -r requirements.txt
```

An LLM API key is needed. Every model that Pydantic AI supports works; choose it with `--model` or the `KGQA_MODEL` environment variable:

| Provider | Environment variable | `--model` example |
|---|---|---|
| OpenAI | `OPENAI_API_KEY` | `openai:gpt-4o-mini` (default) |
| Groq (has a free tier) | `GROQ_API_KEY` | `groq:llama-3.3-70b-versatile` |
| Google Gemini (has a free tier) | `GOOGLE_API_KEY` | `google:gemini-2.5-flash` |
| OpenRouter | `OPENROUTER_API_KEY` | `openrouter:meta-llama/llama-3.3-70b-instruct` |
| Anthropic | `ANTHROPIC_API_KEY` | `anthropic:claude-haiku-4-5` |
| Ollama (local, no key) | `OLLAMA_BASE_URL=http://localhost:11434/v1` | `ollama:qwen2.5:14b` |

The model must support tool calling. Small local models often write weak SPARQL.

## Part 1: Text-to-SQL

```bash
cd part1_text2sql
python sql_agent.py                          # the three tutorial questions
python sql_agent.py "Who earns less than 100000?"
python sql_agent.py -i                       # interactive mode
python offline_check.py                      # without an API key
```

The structure follows the tutorial:

* an in-memory SQLite table `employees(id, name, department, salary, hire_date)` holding the tutorial's 5 rows;
* a `Deps` dataclass that carries the connection;
* a system prompt containing the schema;
* a single tool, `run_query`. It rejects anything other than SELECT and executes the query. It turns SQLite errors into `ModelRetry`, so the model reads the error and fixes its query.

Changes needed for Pydantic AI v2:

* `instructions=` replaces `system_prompt`;
* `result.output` replaces `result.data`;
* the SQLite connection is opened with `check_same_thread=False`, because v2 runs synchronous tools in a worker thread.

## Part 2: Text-to-SPARQL with an MCP server

```bash
cd part2_text2sparql
python sparql_agent.py --trace                         # demo questions, shows every tool call
python sparql_agent.py "Who is Eve's manager, and which projects does that manager lead?"
python sparql_agent.py -i --engine rdflib              # interactive, rdflib instead of pyoxigraph
python evaluate.py --model openai:gpt-4o-mini          # 12-question evaluation -> results/*.md
python offline_check.py                                # without an API key
```

### Architecture

```
 user question
      │
      ▼
┌───────────────────────────── sparql_agent.py (Pydantic AI) ─────────────────────────────┐
│ system prompt = rules + VOCABULARY (fetched from the server at start-up) + examples        │
│ output = KGAnswer(answer, sparql)   output validator: at least 1 successful run_sparql      │
└────────────────────────────────────────────┬────────────────────────────────────────────────┘
                                             │ MCP (stdio, started as a subprocess)
┌────────────────────────────── sparql_mcp_server.py (FastMCP) ───────────────────────────┐
│ get_vocabulary()   find_entities(text)   run_sparql(query)                                │
└────────────────────────────────────────────┬────────────────────────────────────────────────┘
                                             │
                        kg_engine.py: pyoxigraph Store  |  rdflib Graph
                                             │
                                  data/company_kg.ttl
```

### The knowledge graph

`build_kg.py` creates a graph about a fictional company, "Nordwind Analytics". It has 18 employees, 6 departments, 5 projects, 17 skills, 3 offices, 3 cities and 2 countries, plus a small OWL schema with domains, ranges and `rdfs:comment`s.

The tutorial's five employees are part of the graph and keep their departments, salaries and hire dates, so both systems can be asked the same questions. The graph also covers what one table does not model well:

* management hierarchy (`ex:reportsTo`);
* mentoring;
* project membership and leadership;
* skills that employees have and skills that projects require;
* office → city → country.

These make multi-hop questions possible.

### How the task's requirements are covered

**Vocabulary in the system prompt.** The server builds the vocabulary from the graph itself (`KnowledgeGraph.vocabulary()`), and the agent puts it into the system prompt at start-up. It contains:

* the prefixes;
* each class with its instance count and sample instance IRIs with their labels, so the IRI naming convention is visible;
* each property with its observed domain and range (datatype or class), plus the schema comment when one exists;
* value lists for string properties with only a few distinct values (for example `ex:status` takes `"active"` or `"completed"`);
* hand-written notes on constant names and conventions from `<kg>.notes.md`.

Because almost all of this is computed from the graph, another RDF file works without code changes.

**Text-to-SPARQL examples that cannot answer the questions.** The six examples show query patterns: a 1-hop lookup, COUNT, a `reportsTo+` property path, ORDER BY/LIMIT, ASK with a path, and FILTER NOT EXISTS.

* They contain queries only, never results. The prompt says so, and forbids copying facts from them.
* Their entities and questions do not appear in the evaluation set.
* An output validator (below) makes any answer without a successful query impossible.

**Several attempts before the final answer.** Three mechanisms are involved; `--max-attempts` sets the limit (default 4).

* *Errors.* A failing query raises `ToolError` in the server. `MCPToolset(tool_error_behavior="retry")` passes the message back to the model, which fixes the query and calls the tool again. Undeclared prefixes get a clear message ("Unknown prefix exx:. Known prefixes: …") instead of the engine's long parser error.
* *Empty results.* A query with 0 rows succeeds but returns a hint: check IRIs, property direction, datatypes and spelling, then try again, or answer "none" if the result really is empty.
* *Answering without querying.* The `must_query_graph` output validator checks the run's messages for a successful `run_sparql` call. If there is none, the final answer is rejected with `ModelRetry`, so the agent cannot answer from its own knowledge or from the examples.

**Engines.** Both engines run behind the same interface (`--engine oxigraph|rdflib`).

* pyoxigraph is the default: it builds the vocabulary in about 0.01 s versus 0.7 s for rdflib.
* The read-only rule is enforced (UPDATE keywords are rejected).
* Results are returned as JSON with IRIs in prefixed form and numbers converted to numbers. Output is capped at 100 rows, with a `truncated` flag.

**MCP.** The server is a normal MCP server, so other clients can use it too. To try it in the MCP Inspector:

```bash
python sparql_mcp_server.py --http 8000      # then: npx @modelcontextprotocol/inspector  -> http://localhost:8000/mcp
```

To add it to Claude Desktop (`claude_desktop_config.json`):

```json
{ "mcpServers": { "company-kg": {
    "command": "/abs/path/.venv/bin/python",
    "args": ["/abs/path/part2_text2sparql/sparql_mcp_server.py", "--kg", "/abs/path/part2_text2sparql/data/company_kg.ttl"] } } }
```

### Using another knowledge graph (for example the course's HSE staff or German highways graph)

```bash
python sparql_agent.py --kg /path/to/hse_staff.ttl --notes /path/to/hse_notes.md -i --trace
```

* Supported formats: `.ttl`, `.nt`, `.n3`, `.rdf`, `.owl`/`.xml` (RDF/XML), `.trig`, `.nq` and `.jsonld`. A Protégé ontology saved in OWL Functional Syntax must first be saved again as Turtle or RDF/XML (*File → Save as*).
* The notes file is optional. Write a few lines about IRI conventions and the meaning of key properties; this is the part that cannot be extracted automatically.
* The few-shot examples in `sparql_agent.py` (`EXAMPLES`) are specific to the company graph. Rewrite them for the new vocabulary, or disable them with `--no-examples`.

### Evaluation

`evaluate.py` has 12 questions in increasing order of difficulty:

* the three tutorial questions;
* 1-hop lookups and property paths (office → city → country);
* `reportsTo+` with COUNT and SUM;
* FILTER NOT EXISTS;
* comparisons across departments;
* GROUP BY with SUM and ORDER BY;
* one question whose correct answer is empty ("none").

Gold answers come from running the gold SPARQL on the graph (`python evaluate.py --gold-only`). The automatic check needs every gold value to appear in the agent's answer, so check the generated `results/eval_<model>.md` by hand as well. The ablation flags `--no-examples` and `--no-vocab-in-prompt` show how much the examples and the vocabulary in the prompt contribute.

| Model | Full setup | `--no-examples` | `--no-vocab-in-prompt` |
|---|---|---|---|
| *(fill in after running)* | | | |

### SQL agent compared with SPARQL agent

| | Text-to-SQL | Text-to-SPARQL |
|---|---|---|
| Schema given to the LLM | `CREATE TABLE` line written by hand | vocabulary extracted from the graph, plus notes |
| Constants | string values in columns (`'Engineering'`) | IRIs with naming conventions (`ex:dept_Engineering`), resolved through labels and `find_entities` |
| Multi-hop questions | joins, or a recursive CTE for hierarchies | triple patterns and property paths (`ex:reportsTo+`, `ex:basedIn/ex:locatedIn/ex:inCountry`) |
| Typical LLM mistakes | wrong column names | wrong IRIs, missing prefixes, reversed property direction, datatype mismatches (`xsd:date`) |
| Tool access | Python function in the same process | MCP server that any MCP client can use |

The tutorial's three questions get different answers from the two systems because the graph has more people. Carol is the top earner in the 5-row table; in the full company the top earner is Henry Clark, the CEO.

## Testing note

The offline checks use Pydantic AI's `FunctionModel`, a scripted model that stands in for the LLM. They run the real MCP server and both SPARQL engines and exercise every recovery path:

1. an answer given without a query is rejected by the validator;
2. an unknown prefix produces an error, and the model retries;
3. a reversed property returns 0 rows with a hint, and the model retries;
4. the correct query returns Carol White.

They were run in a clean virtual environment built from `requirements.txt`. The evaluation table above still has to be filled in with runs that use a real model and API key.
