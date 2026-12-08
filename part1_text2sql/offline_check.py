"""
Offline check of the Text-to-SQL agent without an LLM API key: a scripted model first
sends a broken query (the error comes back via ModelRetry), then a correct one.

    python offline_check.py
"""
import asyncio

from pydantic_ai import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from sql_agent import Deps, agent, create_database

SCRIPT = ["SELECT nme FROM employees",  # wrong column -> SQLite error -> retry
          "SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 1"]


def scripted_llm(messages, info: AgentInfo) -> ModelResponse:
    returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
    ok = [r for r in returns if r.outcome == "success"]
    if ok:
        row = ok[-1].content["rows"][0]
        return ModelResponse(parts=[TextPart(f"{row['name']} earns the most ({row['salary']}).")])
    return ModelResponse(parts=[ToolCallPart("run_query", {"sql": SCRIPT[len(returns)]})])


async def main() -> None:
    result = await agent.run("Who earns the most?", deps=Deps(create_database()), model=FunctionModel(scripted_llm))
    for m in result.all_messages():
        for p in m.parts:
            if isinstance(p, ToolCallPart):
                print("  ->", p.args_as_dict()["sql"])
            elif isinstance(p, ToolReturnPart):
                print(f"  <- [{p.outcome}]", p.content)
    print("FINAL:", result.output)
    assert "Carol" in result.output


if __name__ == "__main__":
    asyncio.run(main())
