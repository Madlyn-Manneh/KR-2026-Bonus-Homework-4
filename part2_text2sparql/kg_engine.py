"""
Thin wrapper around two SPARQL engines (pyoxigraph and rdflib) plus the helpers the
MCP server needs:

* `KnowledgeGraph.query(sparql)`  - read-only SPARQL, results as JSON-friendly dicts
* `KnowledgeGraph.vocabulary()`   - a compact text description of the graph's vocabulary
                                    (classes, properties, domains/ranges, sample IRIs,
                                    enumerated literal values, naming notes) that is
                                    extracted automatically, so any RDF file works
* `KnowledgeGraph.find_entities()`- label search to map names in a question to IRIs
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

COMMON_PREFIXES = {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "foaf": "http://xmlns.com/foaf/0.1/",
    "schema": "http://schema.org/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "dcterms": "http://purl.org/dc/terms/",
}

LABEL_PROPERTIES = ["rdfs:label", "skos:prefLabel", "skos:altLabel", "foaf:name", "schema:name", "dc:title"]
META_CLASSES = ["owl:Class", "rdfs:Class", "owl:ObjectProperty", "owl:DatatypeProperty",
                "owl:AnnotationProperty", "rdf:Property", "owl:Ontology", "owl:Restriction"]
UPDATE_KEYWORDS = re.compile(r"\b(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|ADD|MOVE|COPY)\b\s*(DATA|WHERE|\{|GRAPH|SILENT|<|ALL|DEFAULT|NAMED)", re.I)

FORMATS = {  # extension -> (oxigraph format name, rdflib format name)
    ".ttl": ("TURTLE", "turtle"), ".nt": ("N_TRIPLES", "nt"), ".n3": ("N3", "n3"),
    ".rdf": ("RDF_XML", "xml"), ".owl": ("RDF_XML", "xml"), ".xml": ("RDF_XML", "xml"),
    ".trig": ("TRIG", "trig"), ".nq": ("N_QUADS", "nquads"), ".jsonld": ("JSON_LD", "json-ld"),
}

NUMERIC = ("integer", "int", "long", "short", "decimal", "double", "float",
           "nonNegativeInteger", "positiveInteger", "gYear")


class QueryError(Exception):
    pass


class KnowledgeGraph:
    def __init__(self, path: str | Path, engine: str = "oxigraph", max_rows: int = 100):
        self.path = Path(path)
        self.engine = engine
        self.max_rows = max_rows
        suffix = self.path.suffix.lower()
        if suffix not in FORMATS:
            raise ValueError(f"Unsupported RDF format '{suffix}'. Use one of {sorted(FORMATS)}.")
        ox_fmt, rdflib_fmt = FORMATS[suffix]
        self.prefixes = dict(COMMON_PREFIXES)
        self.prefixes.update(self._declared_prefixes())

        if engine == "oxigraph":
            import pyoxigraph as ox

            self._ox = ox
            self.store = ox.Store()
            self.store.bulk_load(path=str(self.path), format=getattr(ox.RdfFormat, ox_fmt))
        elif engine == "rdflib":
            from rdflib import Graph

            self.graph = Graph()
            self.graph.parse(str(self.path), format=rdflib_fmt)
        else:
            raise ValueError("engine must be 'oxigraph' or 'rdflib'")

    # ------------------------------------------------------------ prefixes
    def _declared_prefixes(self) -> dict[str, str]:
        """Read @prefix / PREFIX / xmlns declarations from the head of the file."""
        head = self.path.read_text(encoding="utf-8", errors="ignore")[:200_000]
        found = {}
        for m in re.finditer(r"(?:@prefix|PREFIX)\s+([\w\-]*):\s*<([^>]+)>", head, re.I):
            found[m.group(1)] = m.group(2)
        for m in re.finditer(r'xmlns:([\w\-]+)="([^"]+)"', head):
            found.setdefault(m.group(1), m.group(2))
        found.pop("", None)  # the empty prefix would make compact IRIs ambiguous
        return found

    def compact(self, iri: str) -> str:
        best = None
        for p, ns in self.prefixes.items():
            if iri.startswith(ns) and (best is None or len(ns) > len(self.prefixes[best])):
                rest = iri[len(ns):]
                if re.fullmatch(r"[\w\-.]*", rest) and not rest.endswith("."):
                    best = p
        return f"{best}:{iri[len(self.prefixes[best]):]}" if best else f"<{iri}>"

    def prefix_block(self) -> str:
        return "\n".join(f"PREFIX {p}: <{ns}>" for p, ns in sorted(self.prefixes.items()))

    # ------------------------------------------------------------ querying
    def _term(self, t: Any) -> Any:
        """Convert an engine-specific RDF term into a compact JSON-friendly value."""
        if t is None:
            return None
        if self.engine == "oxigraph":
            ox = self._ox
            if isinstance(t, ox.NamedNode):
                return self.compact(t.value)
            if isinstance(t, ox.BlankNode):
                return f"_:{t.value}"
            value, dtype = t.value, t.datatype.value if t.datatype else ""
        else:
            from rdflib import BNode, Literal, URIRef

            if isinstance(t, URIRef):
                return self.compact(str(t))
            if isinstance(t, BNode):
                return f"_:{t}"
            assert isinstance(t, Literal)
            value, dtype = str(t), str(t.datatype or "")
        local = dtype.rsplit("#", 1)[-1]
        if local in NUMERIC:
            try:
                return int(value) if local not in ("decimal", "double", "float") else float(value)
            except ValueError:
                return value
        return value

    def _raw_query(self, sparql: str):
        if self.engine == "oxigraph":
            return self.store.query(sparql, prefixes=self.prefixes)
        return self.graph.query(sparql, initNs=self.prefixes)

    def query(self, sparql: str, max_rows: int | None = None) -> dict:
        """Run a read-only SPARQL query. Raises QueryError with the engine's message on failure."""
        max_rows = max_rows or self.max_rows
        if UPDATE_KEYWORDS.search(re.sub(r'"[^"]*"', '""', sparql)):
            raise QueryError("SPARQL UPDATE is not allowed: the graph is read-only. Use SELECT or ASK.")
        self._check_prefixes(sparql)
        try:
            res = self._raw_query(sparql)
            if self.engine == "oxigraph":
                ox = self._ox
                if isinstance(res, ox.QueryBoolean):
                    return {"type": "ask", "result": bool(res)}
                if isinstance(res, ox.QueryTriples):
                    triples = [[self._term(t.subject), self._term(t.predicate), self._term(t.object)] for t in res]
                    return self._pack_graph(triples, max_rows)
                cols = [v.value for v in res.variables]
                rows = [[self._term(sol[c]) for c in cols] for sol in res]
            else:
                if res.type == "ASK":
                    return {"type": "ask", "result": bool(res.askAnswer)}
                if res.type in ("CONSTRUCT", "DESCRIBE"):
                    triples = [[self._term(s), self._term(p), self._term(o)] for s, p, o in res.graph]
                    return self._pack_graph(triples, max_rows)
                cols = [str(v) for v in res.vars]
                rows = [[self._term(r[i]) for i in range(len(cols))] for r in res]
        except QueryError:
            raise
        except Exception as exc:  # syntax errors, unknown prefixes, type errors ...
            msg = f"{type(exc).__name__}: {exc}"
            raise QueryError(msg if len(msg) < 400 else msg[:400] + " ...") from exc
        return {"type": "select", "columns": cols, "row_count": len(rows),
                "truncated": len(rows) > max_rows, "rows": rows[:max_rows]}

    def _check_prefixes(self, sparql: str) -> None:
        """Friendly error for undeclared prefixes (engines give cryptic messages for these)."""
        code = re.sub(r'"[^"]*"|<[^>\s]*>|#[^\n]*', " ", sparql)  # ignore strings, IRIs, comments
        declared = set(re.findall(r"PREFIX\s+([\w\-]*):", code, re.I))
        used = set(re.findall(r"(?<![\w?$:])([A-Za-z][\w\-]*):(?=[\w])", code))
        unknown = sorted(used - declared - set(self.prefixes))
        if unknown:
            raise QueryError(f"Unknown prefix(es): {', '.join(u + ':' for u in unknown)}. "
                             f"Known prefixes: {', '.join(p + ':' for p in sorted(self.prefixes))}")

    @staticmethod
    def _pack_graph(triples, max_rows):
        return {"type": "graph", "triple_count": len(triples), "truncated": len(triples) > max_rows,
                "triples": triples[:max_rows]}

    def select(self, sparql: str) -> list[dict]:
        r = self.query(sparql, max_rows=10**9)
        return [dict(zip(r["columns"], row)) for row in r["rows"]]

    # ------------------------------------------------------------ entity lookup
    def find_entities(self, text: str, limit: int = 10) -> list[dict]:
        """Case-insensitive search of labels (and IRI local names) containing all words of `text`."""
        words = [w for w in re.findall(r"\w+", text.lower()) if w]
        if not words:
            return []
        esc = [w.replace("\\", "\\\\").replace('"', '\\"') for w in words]
        label_cond = " && ".join(f'CONTAINS(LCASE(STR(?label)), "{w}")' for w in esc)
        iri_cond = " && ".join(f'CONTAINS(LCASE(STR(?s)), "{w}")' for w in esc)
        q = f"""
        SELECT ?s (SAMPLE(?label) AS ?name) (GROUP_CONCAT(DISTINCT STR(?type); separator=" ") AS ?types) WHERE {{
          {{ VALUES ?lp {{ {' '.join(LABEL_PROPERTIES)} }} ?s ?lp ?label . FILTER({label_cond}) }}
          UNION
          {{ ?s ?anyp ?anyo . FILTER(isIRI(?s) && {iri_cond}) OPTIONAL {{ ?s rdfs:label ?label }} }}
          OPTIONAL {{ ?s a ?type }}
        }} GROUP BY ?s LIMIT {int(limit)}"""
        out = []
        for row in self.select(q):
            types = [self.compact(t) for t in (row.get("types") or "").split()]
            out.append({"iri": row["s"], "label": row.get("name"), "types": types})
        return out

    # ------------------------------------------------------------ vocabulary
    def vocabulary(self, notes: str = "", samples_per_class: int = 4, enum_limit: int = 12,
                   max_classes: int = 40, max_properties: int = 80) -> str:
        meta = " ".join(META_CLASSES)
        not_schema = f"FILTER NOT EXISTS {{ ?s a ?meta . VALUES ?meta {{ {meta} }} }}"

        comments = {}
        for r in self.select("SELECT ?x ?c WHERE { ?x rdfs:comment ?c } "):
            comments.setdefault(r["x"], r["c"])

        classes = self.select(f"""
            SELECT ?c (COUNT(DISTINCT ?s) AS ?n) WHERE {{
              ?s a ?c . FILTER(?c NOT IN ({', '.join(META_CLASSES)}, owl:NamedIndividual))
            }} GROUP BY ?c ORDER BY DESC(?n) LIMIT {max_classes}""")

        props = self.select(f"""
            SELECT ?p (COUNT(*) AS ?n) WHERE {{ ?s ?p ?o . {not_schema} }}
            GROUP BY ?p ORDER BY DESC(?n) LIMIT {max_properties}""")

        domains: dict[str, list[str]] = {}
        for r in self.select(f"""
            SELECT ?p ?c WHERE {{ ?s ?p ?o . ?s a ?c . {not_schema}
              FILTER(?c != owl:NamedIndividual) }} GROUP BY ?p ?c"""):
            domains.setdefault(r["p"], []).append(r["c"])

        ranges: dict[str, list[str]] = {}
        for r in self.select(f"""
            SELECT ?p ?rt WHERE {{ ?s ?p ?o . {not_schema}
              OPTIONAL {{ ?o a ?oc . FILTER(?oc != owl:NamedIndividual) }}
              BIND(IF(isLiteral(?o), DATATYPE(?o), COALESCE(?oc, "IRI")) AS ?rt)
            }} GROUP BY ?p ?rt"""):
            ranges.setdefault(r["p"], []).append(str(r["rt"]))

        enums: dict[str, list[str]] = {}
        for r in self.select(f"""
            SELECT ?p (COUNT(DISTINCT ?o) AS ?n) (COUNT(*) AS ?total) WHERE {{ ?s ?p ?o .
              FILTER(isLiteral(?o) && (DATATYPE(?o) = xsd:string || LANG(?o) != "")) {not_schema} }}
            GROUP BY ?p"""):
            # only string properties whose values repeat look like enumerations / code lists
            if r["n"] <= enum_limit and r["n"] < r["total"] and r["p"] not in ("rdfs:label", "rdfs:comment", "skos:prefLabel"):
                vals = self.select(f"SELECT DISTINCT ?o WHERE {{ ?s {r['p']} ?o }} LIMIT {enum_limit}")
                if all(isinstance(v["o"], str) for v in vals):
                    enums[r["p"]] = [v["o"] for v in vals]

        lines = ["PREFIXES (already declared - you may omit PREFIX lines for these):"]
        used_ns = {c["c"].split(":")[0] for c in classes} | {p["p"].split(":")[0] for p in props}
        for p in sorted(used_ns | {"rdf", "rdfs", "xsd"}):
            if p in self.prefixes:
                lines.append(f"  {p}: <{self.prefixes[p]}>")

        lines.append("\nCLASSES (number of instances; sample instance IRIs with labels):")
        for c in classes:
            cls = c["c"]
            desc = f" - {comments[cls]}" if cls in comments else ""
            lines.append(f"  {cls} ({c['n']}){desc}")
            sample = self.select(f"""
                SELECT ?s (SAMPLE(?l) AS ?label) WHERE {{ ?s a {cls} . OPTIONAL {{ ?s rdfs:label ?l }} }}
                GROUP BY ?s ORDER BY ?s LIMIT {samples_per_class}""") if not cls.startswith("<") else []
            if sample:
                lines.append("      e.g. " + ", ".join(
                    f'{s["s"]} "{s["label"]}"' if s.get("label") else s["s"] for s in sample))

        lines.append("\nPROPERTIES (number of triples): observed domain -> observed range")
        for p in props:
            prop = p["p"]
            dom = " | ".join(sorted(domains.get(prop, ["?"])))
            rng = " | ".join(sorted(self.compact(x) if x.startswith("http") else x
                                    for x in ranges.get(prop, ["?"])))
            desc = f" - {comments[prop]}" if prop in comments else ""
            lines.append(f"  {prop} ({p['n']}): {dom} -> {rng}{desc}")
            if prop in enums:
                lines.append("      values: " + ", ".join(f'"{v}"' for v in enums[prop]))

        if notes.strip():
            lines.append("\nNOTES AND CONVENTIONS:\n" + notes.strip())
        return "\n".join(lines)
