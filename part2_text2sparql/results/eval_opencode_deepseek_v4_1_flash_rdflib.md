# Evaluation: opencode:deepseek-v4.1-flash (rdflib)

Accuracy (heuristic): 12/12

Average per question: 3.17 model requests, 9.5 s

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most, with a yearly gross salary of €210,000.
- auto-check: correct; model requests: 2; 5.2s

```sparql
SELECT ?name ?salary WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:salary ?salary } ORDER BY DESC(?salary) LIMIT 1
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers (employees in the Engineering department).
- auto-check: correct; model requests: 2; 3.3s

```sparql
SELECT (COUNT(?e) AS ?n) WHERE { ?e ex:worksIn ex:dept_Engineering }
```

## 3. Who was hired in 2024?
- gold: ['Dave Brown', 'Olivia Martin', 'Eve Davis', 'Nikolai Sokolov']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10), Olivia Martin (2024-03-25), Eve Davis (2024-07-01) and Nikolai Sokolov (2024-10-14).
- auto-check: correct; model requests: 2; 3.6s

```sparql
SELECT ?name ?hireDate WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:hireDate ?hireDate . FILTER(YEAR(?hireDate) = 2024) }
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 4; 7.2s

```sparql
SELECT ?managerName WHERE {
  ex:Eve_Davis ex:reportsTo ?m .
  ?m rdfs:label ?managerName
}
```

## 5. Which employees based in Germany know Python?
- gold: ['Alice Johnson', 'Frank Wilson', 'Carol White']
- agent: Employees based in Germany who know Python: Alice Johnson, Carol White, and Frank Wilson.
- auto-check: correct; model requests: 3; 6.5s

```sparql
SELECT ?name WHERE {
  ?e a ex:Employee ; rdfs:label ?name ;
     ex:basedIn/ex:locatedIn/ex:inCountry ex:Germany ;
     ex:hasSkill ex:skill_Python .
} ORDER BY ?name
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: Henry Clark has 17 people in his reporting chain, directly or indirectly.
- auto-check: correct; model requests: 4; 8.4s

```sparql
SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {
  ?e ex:reportsTo+ ex:Henry_Clark .
}
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of all active projects is €1,100,000, spread over 3 active projects: Atlas (€500,000), Beacon (€320,000) and Delta (€280,000).
- auto-check: correct; model requests: 4; 7.7s

```sparql
SELECT (SUM(?b) AS ?total) (COUNT(?p) AS ?n) WHERE { ?p a ex:Project ; ex:status "active" ; ex:budget ?b }
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Eve Davis — she works on project Delta (which requires PyTorch) but does not have the PyTorch skill herself.
- auto-check: correct; model requests: 3; 6.5s

```sparql
SELECT DISTINCT ?name ?projName WHERE {
  ?p ex:requiresSkill ex:skill_PyTorch ; rdfs:label ?projName .
  ?e ex:worksOn ?p ; rdfs:label ?name .
  FILTER NOT EXISTS { ?e ex:hasSkill ex:skill_PyTorch }
} ORDER BY ?name
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson, an engineer in Engineering, mentors Nikolai Sokolov, who works in Data Science — the only mentor/mentee pair spanning two different departments.
- auto-check: correct; model requests: 3; 20.5s

```sparql
SELECT ?mentorName ?mentorDept ?menteeName ?menteeDept WHERE {
  ?m ex:mentors ?x .
  ?m ex:worksIn ?d1 ; rdfs:label ?mentorName .
  ?x ex:worksIn ?d2 ; rdfs:label ?menteeName .
  ?d1 rdfs:label ?mentorDept . ?d2 rdfs:label ?menteeDept .
  FILTER(?d1 != ?d2)
}
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson leads Delta, which is owned by Data Science — not his own department, Engineering.
- auto-check: correct; model requests: 4; 17.6s

```sparql
SELECT ?employee ?project ?ownDept ?projectDept WHERE {
  ?e ex:leads ?p ;
     ex:worksIn ?ownDeptIri .
  ?p ex:ownedBy ?projectDeptIri .
  FILTER(?ownDeptIri != ?projectDeptIri)
  ?e rdfs:label ?employee .
  ?p rdfs:label ?project .
  ?ownDeptIri rdfs:label ?ownDept .
  ?projectDeptIri rdfs:label ?projectDept .
}
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: The active project with the highest combined team salary is Atlas, with a total team salary of €468,000.
- auto-check: correct; model requests: 3; 7.1s

```sparql
SELECT ?name (SUM(?salary) AS ?totalSalary) WHERE {
  ?p a ex:Project ; ex:status "active" ; rdfs:label ?name .
  ?e ex:worksOn ?p ; ex:salary ?salary .
} GROUP BY ?name ORDER BY DESC(?totalSalary) LIMIT 1
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: None — every skill required by Atlas (Docker, JavaScript, and Python) is held by at least one member of the Atlas team.
- auto-check: correct; model requests: 4; 20.6s

```sparql
SELECT ?skill WHERE {
  ex:proj_Atlas ex:requiresSkill ?s .
  ?s rdfs:label ?skill .
  FILTER NOT EXISTS {
    ?e ex:worksOn ex:proj_Atlas ;
       ex:hasSkill ?s .
  }
}
```

