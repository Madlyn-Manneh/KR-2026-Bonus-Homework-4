# Evaluation: opencode:glm-5.3-flash (oxigraph)

Accuracy (heuristic): 12/12

Average per question: 3.42 model requests, 7.0 s

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most, with a yearly gross salary of €210,000.
- auto-check: correct; model requests: 3; 6.1s

```sparql
SELECT ?name ?sal WHERE { ?e a ex:Employee ; ex:salary ?sal ; rdfs:label ?name } ORDER BY DESC(?sal) LIMIT 1
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers (employees working in the Engineering department).
- auto-check: correct; model requests: 3; 2.9s

```sparql
SELECT (COUNT(?e) AS ?n) WHERE { ?e ex:worksIn ex:dept_Engineering }
```

## 3. Who was hired in 2024?
- gold: ['Nikolai Sokolov', 'Eve Davis', 'Olivia Martin', 'Dave Brown']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10), Olivia Martin (2024-03-25), Eve Davis (2024-07-01), and Nikolai Sokolov (2024-10-14).
- auto-check: correct; model requests: 4; 9.4s

```sparql
SELECT ?label (STR(?d) AS ?date) WHERE { ?e ex:hireDate ?d ; rdfs:label ?label . FILTER(YEAR(?d)=2024) } ORDER BY ?d
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 3; 7.8s

```sparql
SELECT ?mLabel WHERE { ex:Eve_Davis ex:reportsTo ?m . ?m rdfs:label ?mLabel }
```

## 5. Which employees based in Germany know Python?
- gold: ['Carol White', 'Frank Wilson', 'Alice Johnson']
- agent: Three Germany-based employees know Python: Alice Johnson, Carol White, and Frank Wilson.
- auto-check: correct; model requests: 4; 5.7s

```sparql
SELECT DISTINCT ?emp WHERE { ?e ex:hasSkill ex:skill_Python ; ex:basedIn ?o ; rdfs:label ?emp . ?o ex:locatedIn/ex:inCountry ex:Germany }
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: 17 people report to Henry Clark, directly or indirectly.
- auto-check: correct; model requests: 3; 5.2s

```sparql
SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p ex:reportsTo+ ex:Henry_Clark . }
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of the 3 active projects is €1,100,000 (Atlas €500,000, Beacon €320,000, Delta €280,000).
- auto-check: correct; model requests: 4; 7.4s

```sparql
SELECT (SUM(?b) AS ?total) WHERE { ?p ex:status "active" ; ex:budget ?b }
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Eve Davis works on the Delta project (which requires PyTorch) but does not have the PyTorch skill.
- auto-check: correct; model requests: 3; 7.6s

```sparql
SELECT ?pLabel ?eLabel WHERE {
  ?proj ex:requiresSkill ex:skill_PyTorch .
  ?e ex:worksOn | ex:leads ?proj .
  FILTER NOT EXISTS { ?e ex:hasSkill ex:skill_PyTorch }
  ?e rdfs:label ?eLabel . ?proj rdfs:label ?pLabel .
} ORDER BY ?pLabel ?eLabel
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) mentors Nikolai Sokolov (Data Science) — the only cross-department mentoring pair.
- auto-check: correct; model requests: 3; 4.5s

```sparql
SELECT ?m ?ml ?e ?el ?md ?ed WHERE { ?m ex:mentors ?e . ?m ex:worksIn ?md . ?e ex:worksIn ?ed . FILTER(?md != ?ed) ?m rdfs:label ?ml . ?e rdfs:label ?el . ?md rdfs:label ?mdl . ?ed rdfs:label ?edl . }
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson leads the project Delta, which is owned by the Data Science department while he works in Engineering.
- auto-check: correct; model requests: 3; 5.9s

```sparql
SELECT ?empLabel ?projLabel WHERE {
  ?emp ex:leads ?proj .
  ?proj ex:ownedBy ?ownDept .
  ?emp ex:worksIn ?leadDept .
  FILTER(?ownDept != ?leadDept)
  ?emp rdfs:label ?empLabel . ?proj rdfs:label ?projLabel .
}
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: Atlas is the active project with the highest combined salary of its team members: €468,000 (ahead of Delta at €356,000 and Beacon at €345,000).
- auto-check: correct; model requests: 3; 8.2s

```sparql
SELECT ?label (SUM(?s) AS ?total) WHERE { ?p a ex:Project ; ex:status "active" ; rdfs:label ?label . ?e ex:worksOn ?p ; ex:salary ?s . } GROUP BY ?label ORDER BY DESC(?total)
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: None. All three skills required by project Atlas — Docker, JavaScript, and Python — are covered by at least one member of the Atlas team (Docker: Alice Johnson, Kevin Nguyen; JavaScript: Julia Schmidt; Python: Alice Johnson, Carol White). So there is no required skill that nobody on the team has.
- auto-check: correct; model requests: 5; 13.6s

```sparql
SELECT ?sLabel (GROUP_CONCAT(DISTINCT ?eLabel; separator=", ") AS ?who) WHERE {
  ex:proj_Atlas ex:requiresSkill ?s .
  ?s rdfs:label ?sLabel .
  OPTIONAL { ?e (ex:worksOn|ex:leads) ex:proj_Atlas . ?e rdfs:label ?eLabel . OPTIONAL { ?e ex:hasSkill ?s } }
} GROUP BY ?sLabel
```

