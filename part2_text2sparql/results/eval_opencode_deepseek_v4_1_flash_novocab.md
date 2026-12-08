# Evaluation: opencode:deepseek-v4.1-flash (oxigraph)

Accuracy (heuristic): 12/12

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most: €210,000 per year (job title: Chief Executive Officer).
- auto-check: correct; model requests: 5; 16.3s

```sparql
SELECT ?name ?salary ?title WHERE {
  ?e a ex:Employee ; ex:salary ?salary ; rdfs:label ?name .
  OPTIONAL { ?e ex:jobTitle ?title }
} ORDER BY DESC(?salary) LIMIT 1
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers — the members of the Engineering department: Carol White, Alice Johnson, Eve Davis, Kevin Nguyen, Frank Wilson and Julia Schmidt.
- auto-check: correct; model requests: 5; 19.4s

```sparql
SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e ex:worksIn ex:dept_Engineering }
```

## 3. Who was hired in 2024?
- gold: ['Nikolai Sokolov', 'Eve Davis', 'Olivia Martin', 'Dave Brown']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10), Olivia Martin (2024-03-25), Eve Davis (2024-07-01), and Nikolai Sokolov (2024-10-14).
- auto-check: correct; model requests: 3; 9.2s

```sparql
SELECT ?name ?hireDate WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:hireDate ?hireDate . FILTER(YEAR(?hireDate) = 2024) } ORDER BY ?hireDate
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 5; 12.2s

```sparql
SELECT ?manager WHERE {
  ex:Eve_Davis ex:reportsTo ?m .
  ?m rdfs:label ?manager
}
```

## 5. Which employees based in Germany know Python?
- gold: ['Carol White', 'Frank Wilson', 'Alice Johnson']
- agent: Three employees based in Germany know Python: Alice Johnson, Carol White, and Frank Wilson.
- auto-check: correct; model requests: 4; 11.1s

```sparql
SELECT DISTINCT ?name WHERE {
  ?e a ex:Employee ; rdfs:label ?name ;
     ex:basedIn/ex:locatedIn/ex:inCountry ex:Germany ;
     ex:hasSkill ex:skill_Python .
} ORDER BY ?name
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: 17 people are in Henry Clark's reporting chain (directly or indirectly): Kevin Nguyen, Quinn Taylor, Dave Brown, Rita Gomez, Julia Schmidt, Olivia Martin, Eve Davis, Bob Miller, Nikolai Sokolov, Paul Fischer, Frank Wilson, Laura Rossi, Ivan Petrov, Grace Lee, Alice Johnson, Maya Kapoor, and Carol White. Henry Clark himself reports to no one.
- auto-check: correct; model requests: 4; 12.9s

```sparql
SELECT (COUNT(DISTINCT ?e) AS ?n) (GROUP_CONCAT(DISTINCT ?name; separator=", ") AS ?names)
WHERE { ?e ex:reportsTo+ ex:Henry_Clark ; rdfs:label ?name }
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of all active projects is €1,100,000. This covers three active projects: Atlas (€500,000), Beacon (€320,000) and Delta (€280,000). The other two projects (Comet and Echo) are completed.
- auto-check: correct; model requests: 6; 14.3s

```sparql
SELECT (SUM(?b) AS ?total) (COUNT(?p) AS ?n) WHERE {
  ?p a ex:Project ; ex:status "active" ; ex:budget ?b
}
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Only Eve Davis — she is a member of the project requiring PyTorch (Delta) but does not have the PyTorch skill.
- auto-check: correct; model requests: 6; 18.0s

```sparql
SELECT DISTINCT ?name ?projLabel WHERE {
  ?proj ex:requiresSkill ex:skill_PyTorch ; rdfs:label ?projLabel .
  ?e ex:worksOn ?proj ; rdfs:label ?name .
  FILTER NOT EXISTS { ?e ex:hasSkill ex:skill_PyTorch }
} ORDER BY ?name
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) mentors Nikolai Sokolov, who is in Data Science — the only mentoring relationship that crosses department lines.
- auto-check: correct; model requests: 4; 13.4s

```sparql
SELECT DISTINCT ?mentorName ?menteeName ?mentorDept ?menteeDept WHERE {
  ?mentor ex:mentors ?mentee ;
          rdfs:label ?mentorName ;
          ex:worksIn ?md .
  ?mentee rdfs:label ?menteeName ;
          ex:worksIn ?ed .
  ?md rdfs:label ?mentorDept .
  ?ed rdfs:label ?menteeDept .
  FILTER(?md != ?ed)
} ORDER BY ?mentorName
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) leads "Delta", a project owned by Data Science — the only employee leading a project owned by a department other than their own.
- auto-check: correct; model requests: 4; 11.8s

```sparql
SELECT ?name ?projLabel ?ownDeptLabel ?empDeptLabel WHERE {
  ?e a ex:Employee ; ex:leads ?p ; ex:worksIn ?empDept ; rdfs:label ?name .
  ?p rdfs:label ?projLabel ; ex:ownedBy ?ownDept .
  ?ownDept rdfs:label ?ownDeptLabel . ?empDept rdfs:label ?empDeptLabel .
  FILTER(?ownDept != ?empDept)
}
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: Atlas has the highest combined team salary: €468,000 per year across its 4 team members (ahead of Delta at €356,000 and Beacon at €345,000).
- auto-check: correct; model requests: 5; 15.6s

```sparql
SELECT ?name (SUM(?sal) AS ?total) (COUNT(?e) AS ?n) WHERE { ?p a ex:Project ; ex:status "active" ; rdfs:label ?name . ?e ex:worksOn ?p ; ex:salary ?sal } GROUP BY ?name ORDER BY DESC(?total)
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: None. Atlas requires three skills — Docker, Python and JavaScript — and each is held by at least one Atlas team member (Alice Johnson: Python, Docker; Carol White: Python; Julia Schmidt: JavaScript; Kevin Nguyen: Docker). So there is no required skill that nobody on the Atlas team has.
- auto-check: correct; model requests: 6; 20.6s

```sparql
SELECT ?skill WHERE {
  ex:proj_Atlas ex:requiresSkill ?s .
  ?s rdfs:label ?skill .
  FILTER NOT EXISTS { ?e ex:worksOn ex:proj_Atlas ; ex:hasSkill ?s }
}
```

