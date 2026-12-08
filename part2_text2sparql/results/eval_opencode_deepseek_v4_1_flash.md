# Evaluation: opencode:deepseek-v4.1-flash (oxigraph)

Accuracy (heuristic): 12/12

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most, with a yearly gross salary of €210,000.
- auto-check: correct; model requests: 3; 15.3s

```sparql
SELECT ?name ?salary WHERE {
  ?e a ex:Employee ; rdfs:label ?name ; ex:salary ?salary
} ORDER BY DESC(?salary) LIMIT 3
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers (employees in the Engineering department).
- auto-check: correct; model requests: 3; 9.3s

```sparql
SELECT (COUNT(?e) AS ?n) WHERE { ?e ex:worksIn ex:dept_Engineering }
```

## 3. Who was hired in 2024?
- gold: ['Nikolai Sokolov', 'Eve Davis', 'Olivia Martin', 'Dave Brown']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10), Olivia Martin (2024-03-25), Eve Davis (2024-07-01) and Nikolai Sokolov (2024-10-14).
- auto-check: correct; model requests: 3; 10.8s

```sparql
SELECT ?name ?date WHERE {
  ?e a ex:Employee ; rdfs:label ?name ; ex:hireDate ?date .
  FILTER(YEAR(?date) = 2024)
} ORDER BY ?date
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 4; 31.1s

```sparql
SELECT ?managerName WHERE { ex:Eve_Davis ex:reportsTo ?m . ?m rdfs:label ?managerName }
```

## 5. Which employees based in Germany know Python?
- gold: ['Carol White', 'Frank Wilson', 'Alice Johnson']
- agent: Three employees based in Germany know Python: Alice Johnson (Senior Software Engineer), Carol White (Engineering Manager) and Frank Wilson (Machine Learning Engineer).
- auto-check: correct; model requests: 4; 19.9s

```sparql
SELECT DISTINCT ?name ?title WHERE {
  ?e a ex:Employee ; rdfs:label ?name ;
     ex:basedIn/ex:locatedIn/ex:inCountry ex:Germany ;
     ex:hasSkill ex:skill_Python .
  OPTIONAL { ?e ex:jobTitle ?title }
} ORDER BY ?name
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: 17 people are in Henry Clark’s reporting chain, directly or indirectly.
- auto-check: correct; model requests: 3; 22.0s

```sparql
SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE { ?e ex:reportsTo+ ex:Henry_Clark }
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of all active projects is €1,100,000 (across 3 active projects).
- auto-check: correct; model requests: 3; 17.5s

```sparql
SELECT (SUM(?b) AS ?total) (COUNT(?p) AS ?n) WHERE {
  ?p a ex:Project ; ex:status "active" ; ex:budget ?b
}
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Eve Davis works on the Delta project, which requires PyTorch, but she does not have the PyTorch skill.
- auto-check: correct; model requests: 3; 15.3s

```sparql
SELECT ?name ?projectName WHERE {
  ?p a ex:Project ; ex:requiresSkill ex:skill_PyTorch ; rdfs:label ?projectName .
  ?e ex:worksOn ?p ; rdfs:label ?name .
  FILTER NOT EXISTS { ?e ex:hasSkill ex:skill_PyTorch }
}
ORDER BY ?projectName ?name
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) mentors Nikolai Sokolov (Data Science).
- auto-check: correct; model requests: 3; 17.0s

```sparql
SELECT ?mentorName ?menteeName ?mentorDept ?menteeDept WHERE {
  ?mentor ex:mentors ?mentee ;
          ex:worksIn ?d1 ;
          rdfs:label ?mentorName .
  ?mentee ex:worksIn ?d2 ;
          rdfs:label ?menteeName .
  FILTER(?d1 != ?d2)
  ?d1 rdfs:label ?mentorDept .
  ?d2 rdfs:label ?menteeDept .
} ORDER BY ?mentorName
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson leads the Delta project, which is owned by Data Science, while Frank belongs to Engineering.
- auto-check: correct; model requests: 4; 18.4s

```sparql
SELECT ?employee ?project ?ownDeptLabel ?empDeptLabel WHERE {
  ?e a ex:Employee ; rdfs:label ?employee ; ex:leads ?p ; ex:worksIn ?empDept .
  ?p rdfs:label ?project ; ex:ownedBy ?ownDept .
  ?ownDept rdfs:label ?ownDeptLabel .
  ?empDept rdfs:label ?empDeptLabel .
  FILTER (?ownDept != ?empDept)
}
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: The active project with the highest combined team salary is Atlas, with a total salary of €468,000.
- auto-check: correct; model requests: 3; 18.4s

```sparql
SELECT ?projectName (SUM(?salary) AS ?totalSalary)
WHERE {
  ?p a ex:Project ;
     ex:status "active" ;
     rdfs:label ?projectName .
  ?e ex:worksOn ?p ;
     ex:salary ?salary .
}
GROUP BY ?p ?projectName
ORDER BY DESC(?totalSalary)
LIMIT 1
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: None — every skill required by project Atlas (Docker, JavaScript, and Python) is held by at least one member of the Atlas team.
- auto-check: correct; model requests: 4; 27.4s

```sparql
SELECT ?skill WHERE {
  ex:proj_Atlas ex:requiresSkill ?s .
  ?s rdfs:label ?skill .
  FILTER NOT EXISTS {
    ?e ex:worksOn ex:proj_Atlas ;
       ex:hasSkill ?s .
  }
} ORDER BY ?skill
```

