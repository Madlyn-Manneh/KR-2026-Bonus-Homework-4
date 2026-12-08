# Evaluation: opencode:glm-5.3-flash (oxigraph)

Accuracy (heuristic): 12/12

Average per question: 2.42 model requests, 4.4 s

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most, with a yearly gross salary of EUR 210,000.
- auto-check: correct; model requests: 2; 2.9s

```sparql
SELECT ?name ?salary WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:salary ?salary } ORDER BY DESC(?salary) LIMIT 1
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers (employees working in the Engineering department).
- auto-check: correct; model requests: 2; 2.2s

```sparql
SELECT (COUNT(?e) AS ?n) WHERE { ?e a ex:Employee ; ex:worksIn ex:dept_Engineering }
```

## 3. Who was hired in 2024?
- gold: ['Nikolai Sokolov', 'Eve Davis', 'Olivia Martin', 'Dave Brown']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10), Olivia Martin (2024-03-25), Eve Davis (2024-07-01), and Nikolai Sokolov (2024-10-14).
- auto-check: correct; model requests: 2; 2.7s

```sparql
SELECT ?name ?d WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:hireDate ?d . FILTER(YEAR(?d)=2024) } ORDER BY ?d
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 3; 6.9s

```sparql
SELECT ?name WHERE { ex:Eve_Davis ex:reportsTo ?m . ?m rdfs:label ?name }
```

## 5. Which employees based in Germany know Python?
- gold: ['Carol White', 'Frank Wilson', 'Alice Johnson']
- agent: Three employees based in Germany know Python: Alice Johnson, Carol White, and Frank Wilson.
- auto-check: correct; model requests: 2; 2.6s

```sparql
SELECT ?name WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:basedIn ?o . ?o ex:locatedIn/ex:inCountry ex:Germany . ?e ex:hasSkill ex:skill_Python }
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: 17 people report to Henry Clark, directly or indirectly (his entire chain covers 17 employees).
- auto-check: correct; model requests: 3; 4.5s

```sparql
SELECT (COUNT(?e) AS ?n) WHERE { ?e ex:reportsTo+ ex:Henry_Clark }
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of all active projects is €1,100,000.
- auto-check: correct; model requests: 2; 2.7s

```sparql
SELECT (SUM(?b) AS ?total) WHERE { ?p ex:status "active" ; ex:budget ?b }
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Only Eve Davis works on a project requiring PyTorch (Delta and Beacon) but lacks the PyTorch skill.
- auto-check: correct; model requests: 2; 3.1s

```sparql
SELECT ?name ?proj WHERE { ?p ex:requiresSkill ex:skill_PyTorch . ?e ex:worksOn ?p ; rdfs:label ?name . ?p rdfs:label ?proj . FILTER NOT EXISTS { ?e ex:hasSkill ex:skill_PyTorch } }
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) mentors Nikolai Sokolov (Data Science) — the only cross-department mentoring relationship.
- auto-check: correct; model requests: 2; 5.5s

```sparql
SELECT ?mName ?eName ?md ?ed WHERE { ?m ex:mentors ?e ; rdfs:label ?mName ; ex:worksIn ?md . ?e rdfs:label ?eName ; ex:worksIn ?ed . FILTER(?md != ?ed) }
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson leads project Delta, which is owned by the Data Science department even though he works in Engineering.
- auto-check: correct; model requests: 4; 6.2s

```sparql
SELECT ?name ?pname ?dname ?oname WHERE { ?e ex:leads ?p ; ex:worksIn ?dept ; rdfs:label ?name . ?p ex:ownedBy ?own ; rdfs:label ?pname . ?dept rdfs:label ?dname . ?own rdfs:label ?oname . FILTER(?dept != ?own) }
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: The active project with the highest combined team salary is Atlas, with a total of €468,000.
- auto-check: correct; model requests: 2; 5.6s

```sparql
SELECT ?name (SUM(?sal) AS ?total) WHERE { ?p a ex:Project ; ex:status "active" ; rdfs:label ?name . ?e ex:worksOn ?p ; ex:salary ?sal } GROUP BY ?p ?name ORDER BY DESC(?total) LIMIT 1
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: None. Atlas requires Python, JavaScript and Docker, and every one of those skills is held by 4 members of the Atlas team, so no required skill is missing from the team.
- auto-check: correct; model requests: 3; 8.2s

```sparql
SELECT ?skill ?n WHERE { ex:proj_Atlas ex:requiresSkill ?s . ?s rdfs:label ?skill . OPTIONAL { SELECT ?s (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e ex:worksOn ex:proj_Atlas . FILTER EXISTS { ?e ex:hasSkill ?s } } GROUP BY ?s } }
```

