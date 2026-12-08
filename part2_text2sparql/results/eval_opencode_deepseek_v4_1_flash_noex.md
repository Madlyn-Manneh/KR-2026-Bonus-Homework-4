# Evaluation: opencode:deepseek-v4.1-flash (oxigraph)

Accuracy (heuristic): 12/12

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most, with a yearly gross salary of €210,000. (Next highest is Maya Kapoor at €140,000.)
- auto-check: correct; model requests: 2; 7.4s

```sparql
SELECT ?name ?salary WHERE { ?e a ex:Employee ; rdfs:label ?name ; ex:salary ?salary } ORDER BY DESC(?salary) LIMIT 5
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers (employees in the Engineering department): Alice Johnson, Carol White, Eve Davis, Frank Wilson, Julia Schmidt and Kevin Nguyen.
- auto-check: correct; model requests: 4; 10.9s

```sparql
SELECT ?name WHERE { ?e ex:worksIn ex:dept_Engineering ; rdfs:label ?name . } ORDER BY ?name
```

## 3. Who was hired in 2024?
- gold: ['Nikolai Sokolov', 'Eve Davis', 'Olivia Martin', 'Dave Brown']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10), Olivia Martin (2024-03-25), Eve Davis (2024-07-01) and Nikolai Sokolov (2024-10-14).
- auto-check: correct; model requests: 3; 9.1s

```sparql
SELECT ?name ?d WHERE {
  ?e a ex:Employee ;
     rdfs:label ?name ;
     ex:hireDate ?d .
  FILTER(YEAR(?d) = 2024)
}
ORDER BY ?d
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 4; 8.5s

```sparql
SELECT ?managerLabel WHERE {
  ex:Eve_Davis ex:reportsTo ?manager .
  ?manager rdfs:label ?managerLabel .
}
```

## 5. Which employees based in Germany know Python?
- gold: ['Carol White', 'Frank Wilson', 'Alice Johnson']
- agent: Three employees based in Germany know Python, all working from the Berlin office: Alice Johnson, Carol White, and Frank Wilson.
- auto-check: correct; model requests: 4; 12.4s

```sparql
SELECT DISTINCT ?empLabel ?officeLabel ?skillLabel WHERE {
  ?emp a ex:Employee ;
       ex:hasSkill ex:skill_Python ;
       ex:basedIn ?office .
  ?office ex:locatedIn ?city .
  ?city ex:inCountry ex:Germany .
  ?emp rdfs:label ?empLabel .
  ?office rdfs:label ?officeLabel .
  ex:skill_Python rdfs:label ?skillLabel .
} ORDER BY ?empLabel
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: Henry Clark has 17 people in his reporting chain, directly or indirectly.
- auto-check: correct; model requests: 5; 15.8s

```sparql
SELECT (COUNT(DISTINCT ?person) AS ?count) WHERE {
  ?person ex:reportsTo+ ex:Henry_Clark .
}
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of all active projects is €1,100,000 (EUR), across 3 active projects: Atlas (€500,000), Beacon (€320,000) and Delta (€280,000).
- auto-check: correct; model requests: 4; 10.0s

```sparql
SELECT (SUM(?b) AS ?total) (COUNT(?p) AS ?n) WHERE {
  ?p a ex:Project ; ex:status "active" ; ex:budget ?b .
}
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Eve Davis works on the project Delta, which requires PyTorch, but she does not have the PyTorch skill.
- auto-check: correct; model requests: 3; 10.8s

```sparql
PREFIX ex: <http://example.org/company#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT DISTINCT ?employee ?employeeLabel ?project ?projectLabel WHERE {
  ?project ex:requiresSkill ex:skill_PyTorch .
  ?employee ex:worksOn ?project .
  ?employee rdfs:label ?employeeLabel .
  ?project rdfs:label ?projectLabel .
  FILTER NOT EXISTS { ?employee ex:hasSkill ex:skill_PyTorch . }
}
ORDER BY ?employeeLabel ?projectLabel
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) mentors Nikolai Sokolov (Data Science), so they are in different departments.
- auto-check: correct; model requests: 3; 11.0s

```sparql
SELECT ?mentorLabel ?menteeLabel ?mentorDeptLabel ?menteeDeptLabel WHERE {
  ?mentor ex:mentors ?mentee .
  ?mentor ex:worksIn ?mentorDept .
  ?mentee ex:worksIn ?menteeDept .
  FILTER(?mentorDept != ?menteeDept)
  ?mentor rdfs:label ?mentorLabel .
  ?mentee rdfs:label ?menteeLabel .
  ?mentorDept rdfs:label ?mentorDeptLabel .
  ?menteeDept rdfs:label ?menteeDeptLabel .
}
ORDER BY ?mentorLabel ?menteeLabel
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson — he leads project Delta, which is owned by Data Science, while he himself works in Engineering.
- auto-check: correct; model requests: 4; 17.8s

```sparql
SELECT ?employeeName ?projectName ?ownDeptName ?empDeptName WHERE {
  ?employee ex:leads ?project .
  ?project ex:ownedBy ?ownDept .
  ?employee ex:worksIn ?empDept .
  FILTER(?ownDept != ?empDept)
  ?employee rdfs:label ?employeeName .
  ?project rdfs:label ?projectName .
  ?ownDept rdfs:label ?ownDeptName .
  ?empDept rdfs:label ?empDeptName .
}
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: Atlas is the active project with the highest combined team salary: €468,000 across 4 team members.
- auto-check: correct; model requests: 3; 10.6s

```sparql
SELECT ?projectLabel (SUM(?salary) AS ?totalSalary) (COUNT(DISTINCT ?employee) AS ?members)
WHERE {
  ?project a ex:Project ;
           ex:status "active" ;
           rdfs:label ?projectLabel .
  ?employee ex:worksOn ?project ;
            ex:salary ?salary .
}
GROUP BY ?project ?projectLabel
ORDER BY DESC(?totalSalary)
LIMIT 5
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: No skills fit that description — all three skills required by project Atlas (Docker, JavaScript, and Python) are held by at least one Atlas team member, so the result set is empty.
- auto-check: correct; model requests: 5; 17.4s

```sparql
SELECT ?skillLabel WHERE {
  ex:proj_Atlas ex:requiresSkill ?skill .
  ?skill rdfs:label ?skillLabel .
  FILTER NOT EXISTS {
    ?emp ex:worksOn ex:proj_Atlas ;
         ex:hasSkill ?skill .
  }
}
ORDER BY ?skillLabel
```

