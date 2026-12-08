"""
Evaluation set for the SPARQL agent: 12 questions with gold SPARQL queries.

Gold answers are computed by running the gold queries on the graph (no hand-written
answers).  With a model, the agent answers every question and its answer is checked
heuristically: every gold value (label or number) must appear in the agent's answer, and
for empty gold results the answer must say "no"/"none"/"nobody".  Review the printed
table by hand as well - the heuristic is strict about formatting.

    python evaluate.py --gold-only                      # just print gold answers
    python evaluate.py --model openai:gpt-4o-mini       # run the agent, write results/*.md
    python evaluate.py --model ... --no-examples        # ablations
"""
from __future__ import annotations

import argparse
import asyncio
import re
import time
from pathlib import Path

from kg_engine import KnowledgeGraph
from sparql_agent import DEFAULT_KG, DEFAULT_MODEL, build_agent

QUESTIONS = [
    ("Who earns the most?",
     "SELECT ?name ?salary WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:salary ?salary } "
     "ORDER BY DESC(?salary) LIMIT 1"),
    ("How many engineers are there?",
     "SELECT (COUNT(?e) AS ?n) WHERE { ?e ex:worksIn ex:dept_Engineering }"),
    ("Who was hired in 2024?",
     "SELECT ?name WHERE { ?e ex:hireDate ?d ; rdfs:label ?name FILTER(YEAR(?d) = 2024) }"),
    ("Who is Eve's manager?",
     "SELECT ?name WHERE { ex:Eve_Davis ex:reportsTo/rdfs:label ?name }"),
    ("Which employees based in Germany know Python?",
     "SELECT ?name WHERE { ?e ex:basedIn/ex:locatedIn/ex:inCountry ex:Germany ; "
     "ex:hasSkill ex:skill_Python ; rdfs:label ?name }"),
    ("How many people are in Henry Clark's reporting chain, directly or indirectly?",
     "SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e ex:reportsTo+ ex:Henry_Clark }"),
    ("What is the total budget of all active projects?",
     'SELECT (SUM(?b) AS ?total) WHERE { ?p ex:status "active" ; ex:budget ?b }'),
    ("Which project members work on a project that requires PyTorch but do not have the PyTorch skill?",
     "SELECT ?name WHERE { ?e ex:worksOn ?p ; rdfs:label ?name . ?p ex:requiresSkill ex:skill_PyTorch "
     "FILTER NOT EXISTS { ?e ex:hasSkill ex:skill_PyTorch } }"),
    ("Who mentors somebody from a different department?",
     "SELECT DISTINCT ?name WHERE { ?m ex:mentors ?x ; ex:worksIn ?d1 ; rdfs:label ?name . "
     "?x ex:worksIn ?d2 FILTER(?d1 != ?d2) }"),
    ("Who leads a project that is owned by a department other than their own?",
     "SELECT ?name WHERE { ?e ex:leads ?p ; ex:worksIn ?d ; rdfs:label ?name . ?p ex:ownedBy ?o "
     "FILTER(?d != ?o) }"),
    ("Which active project has the highest combined salary of its team members?",
     'SELECT ?name (SUM(?s) AS ?total) WHERE { ?p ex:status "active" ; rdfs:label ?name . '
     "?e ex:worksOn ?p ; ex:salary ?s } GROUP BY ?name ORDER BY DESC(?total) LIMIT 1"),
    ("Which skills required by project Atlas does nobody on the Atlas team have?",
     "SELECT ?skill WHERE { ex:proj_Atlas ex:requiresSkill ?s . ?s rdfs:label ?skill "
     "FILTER NOT EXISTS { ?e ex:worksOn ex:proj_Atlas ; ex:hasSkill ?s } }"),
]

NEGATIVE = re.compile(r"\b(no|none|nobody|no one|not any|zero)\b", re.I)


def gold_values(kg: KnowledgeGraph, sparql: str) -> list:
    r = kg.query(sparql)
    return [row[0] for row in r["rows"]]  # first column holds the answer


def check(answer: str, gold: list) -> bool:
    if not gold:
        return bool(NEGATIVE.search(answer))
    flat = re.sub(r"(?<=\d)[,\s.](?=\d{3}\b)", "", answer)  # 1,100,000 -> 1100000
    return all(str(g).lower() in flat.lower() for g in gold)


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--kg", type=Path, default=DEFAULT_KG)
    ap.add_argument("--engine", choices=["oxigraph", "rdflib"], default="oxigraph")
    ap.add_argument("--gold-only", action="store_true")
    ap.add_argument("--max-attempts", type=int, default=4)
    ap.add_argument("--no-examples", action="store_true")
    ap.add_argument("--no-vocab-in-prompt", action="store_true")
    a = ap.parse_args()

    kg = KnowledgeGraph(a.kg, engine=a.engine)
    golds = [gold_values(kg, q) for _, q in QUESTIONS]
    if a.gold_only:
        for (question, _), g in zip(QUESTIONS, golds):
            print(f"- {question}\n    gold: {g if g else 'none'}")
        return

    agent = await build_agent(a.model, a.kg.resolve(), a.engine, None, a.max_attempts,
                              not a.no_vocab_in_prompt, not a.no_examples)
    rows, correct = [], 0
    async with agent:
        for i, ((question, _), gold) in enumerate(zip(QUESTIONS, golds), 1):
            t = time.time()
            try:
                res = await agent.run(question)
                out, n_req = res.output, res.usage().requests
                answer, sparql = out.answer, out.sparql
            except Exception as exc:  # usage limit, provider error ...
                answer, sparql, n_req = f"ERROR: {type(exc).__name__}: {exc}", "", 0
            ok = check(answer, gold)
            correct += ok
            print(f"[{i:2}] {'OK ' if ok else 'BAD'} {question}\n      gold: {gold or 'none'}\n      agent: {answer}")
            rows.append((i, question, gold, answer, sparql, ok, n_req, time.time() - t))

    tag = re.sub(r"\W+", "_", a.model) + ("_noex" if a.no_examples else "") + \
        ("_novocab" if a.no_vocab_in_prompt else "")
    out_path = Path(__file__).parent / "results" / f"eval_{tag}.md"
    out_path.parent.mkdir(exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        f.write(f"# Evaluation: {a.model} ({a.engine})\n\nAccuracy (heuristic): {correct}/{len(QUESTIONS)}\n\n")
        for i, q, gold, ans, sparql, ok, n_req, dt in rows:
            f.write(f"## {i}. {q}\n- gold: {gold or 'none'}\n- agent: {ans}\n- auto-check: "
                    f"{'correct' if ok else 'WRONG / check by hand'}; model requests: {n_req}; {dt:.1f}s\n\n"
                    f"```sparql\n{sparql}\n```\n\n")
    print(f"\nAccuracy (heuristic): {correct}/{len(QUESTIONS)} - details in {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
