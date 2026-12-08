# Evaluation: opencode:deepseek-v4.1-flash (oxigraph)

Accuracy (heuristic): 12/12

Average per question: 5.08 model requests, 21.3 s

## 1. Who earns the most?
- gold: ['Henry Clark']
- agent: Henry Clark earns the most, with a yearly gross salary of 210,000 EUR (next highest is Maya Kapoor at 140,000 EUR).
- auto-check: correct; model requests: 3; 11.0s

```sparql
SELECT ?label ?salary WHERE {
  ?e a ex:Employee ;
     ex:salary ?salary ;
     rdfs:label ?label .
} ORDER BY DESC(?salary) LIMIT 5
```

## 2. How many engineers are there?
- gold: [6]
- agent: There are 6 engineers — the members of the Engineering department (ex:dept_Engineering): Alice Johnson, Carol White, Eve Davis, Frank Wilson, Julia Schmidt and Kevin Nguyen.
- auto-check: correct; model requests: 5; 10.6s

```sparql
SELECT (COUNT(DISTINCT ?e) AS ?n) WHERE {
  ?e a ex:Employee ;
     ex:worksIn ex:dept_Engineering .
}
```

## 3. Who was hired in 2024?
- gold: ['Nikolai Sokolov', 'Eve Davis', 'Olivia Martin', 'Dave Brown']
- agent: Four employees were hired in 2024: Dave Brown (2024-01-10, Account Executive), Olivia Martin (2024-03-25, Sales Representative), Eve Davis (2024-07-01, Data Engineer) and Nikolai Sokolov (2024-10-14, Junior Data Analyst).
- auto-check: correct; model requests: 4; 12.3s

```sparql
SELECT ?name ?date ?title WHERE {
  ?e a ex:Employee ; ex:hireDate ?date ; rdfs:label ?name .
  OPTIONAL { ?e ex:jobTitle ?title }
  FILTER(YEAR(?date) = 2024)
} ORDER BY ?date
```

## 4. Who is Eve's manager?
- gold: ['Carol White']
- agent: Eve Davis's manager is Carol White.
- auto-check: correct; model requests: 5; 9.8s

```sparql
SELECT ?manager ?managerLabel WHERE {
  ex:Eve_Davis ex:reportsTo ?manager .
  ?manager rdfs:label ?managerLabel .
}
```

## 5. Which employees based in Germany know Python?
- gold: ['Carol White', 'Frank Wilson', 'Alice Johnson']
- agent: Three employees based in Germany know Python: Alice Johnson, Carol White and Frank Wilson (all at the Berlin office).
- auto-check: correct; model requests: 4; 9.9s

```sparql
SELECT ?name ?officeLabel WHERE {
  ?emp a ex:Employee ;
       ex:basedIn ?office ;
       ex:hasSkill ?skill .
  ?skill rdfs:label "Python" .
  ?office ex:locatedIn ?city .
  ?city ex:inCountry ex:Germany .
  ?emp rdfs:label ?name .
  ?office rdfs:label ?officeLabel .
} ORDER BY ?name
```

## 6. How many people are in Henry Clark's reporting chain, directly or indirectly?
- gold: [17]
- agent: 17 people are in Henry Clark's reporting chain, directly or indirectly — that is every other employee in the company, since Henry Clark is at the top of the hierarchy and reports to no one. 5 of them report to him directly: Carol White, Grace Lee, Ivan Petrov, Maya Kapoor and Paul Fischer. The full list: Kevin Nguyen, Quinn Taylor, Dave Brown, Rita Gomez, Julia Schmidt, Olivia Martin, Eve Davis, Bob Miller, Nikolai Sokolov, Paul Fischer, Frank Wilson, Laura Rossi, Ivan Petrov, Grace Lee, Alice Johnson, Maya Kapoor, Carol White.
- auto-check: correct; model requests: 5; 27.5s

```sparql
SELECT (COUNT(DISTINCT ?e) AS ?n) (GROUP_CONCAT(DISTINCT ?lbl; separator=", ") AS ?people) WHERE {
  ?e ex:reportsTo+ ex:Henry_Clark .
  ?e rdfs:label ?lbl .
}
```

## 7. What is the total budget of all active projects?
- gold: [1100000]
- agent: The total budget of all active projects is €1,100,000 (3 active projects: Atlas €500,000, Beacon €320,000, Delta €280,000).
- auto-check: correct; model requests: 5; 11.6s

```sparql
SELECT (SUM(?budget) AS ?total) (COUNT(?p) AS ?n) WHERE {
  ?p a ex:Project ;
     ex:status "active" ;
     ex:budget ?budget .
}
```

## 8. Which project members work on a project that requires PyTorch but do not have the PyTorch skill?
- gold: ['Eve Davis']
- agent: Eve Davis is the only project member who works on a project requiring PyTorch (project Delta) but does not have the PyTorch skill. The other Delta members (Frank Wilson, Laura Rossi) do have PyTorch.
- auto-check: correct; model requests: 6; 16.1s

```sparql
SELECT DISTINCT ?empLabel ?projLabel WHERE {
  ?proj ex:requiresSkill ex:skill_PyTorch .
  ?emp ex:worksOn ?proj .
  ?emp rdfs:label ?empLabel .
  ?proj rdfs:label ?projLabel .
  FILTER NOT EXISTS { ?emp ex:hasSkill ex:skill_PyTorch }
} ORDER BY ?empLabel
```

## 9. Who mentors somebody from a different department?
- gold: ['Frank Wilson']
- agent: Frank Wilson (Engineering) mentors Nikolai Sokolov, who works in Data Science — a different department.
- auto-check: correct; model requests: 5; 13.7s

```sparql
SELECT ?mentorLabel ?mentorDeptLabel ?menteeLabel ?menteeDeptLabel WHERE {
  ?mentor ex:mentors ?mentee .
  ?mentor ex:worksIn ?mentorDept .
  ?mentee ex:worksIn ?menteeDept .
  FILTER(?mentorDept != ?menteeDept)
  ?mentor rdfs:label ?mentorLabel .
  ?mentee rdfs:label ?menteeLabel .
  ?mentorDept rdfs:label ?mentorDeptLabel .
  ?menteeDept rdfs:label ?menteeDeptLabel .
} ORDER BY ?mentorLabel
```

## 10. Who leads a project that is owned by a department other than their own?
- gold: ['Frank Wilson']
- agent: Frank Wilson is the only one: he leads project Delta, which is owned by Data Science, while he himself belongs to Engineering. All other project leads (Alice Johnson, Carol White, Grace Lee, Maya Kapoor) lead projects owned by their own department.
- auto-check: correct; model requests: 5; 18.1s

```sparql
SELECT ?employeeLabel ?deptOwnLabel ?deptEmpLabel ?projLabel WHERE {
  ?emp ex:leads ?proj .
  ?proj ex:ownedBy ?deptOwn .
  ?emp ex:worksIn ?deptEmp .
  FILTER(?deptOwn != ?deptEmp)
  ?emp rdfs:label ?employeeLabel .
  ?deptOwn rdfs:label ?deptOwnLabel .
  ?deptEmp rdfs:label ?deptEmpLabel .
  ?proj rdfs:label ?projLabel .
}
ORDER BY ?employeeLabel
```

## 11. Which active project has the highest combined salary of its team members?
- gold: ['Atlas']
- agent: Atlas is the active project with the highest combined team salary: €468,000 in total across its 4 members (Carol White €135,000, Alice Johnson €120,000, Kevin Nguyen €115,000, Julia Schmidt €98,000). The other active projects rank lower: Delta €356,000 and Beacon €345,000.
- auto-check: correct; model requests: 7; 76.7s

```sparql
SELECT ?projectLabel (SUM(?sal) AS ?totalSalary) (COUNT(?emp) AS ?members)
WHERE {
  {
    SELECT DISTINCT ?p ?emp WHERE { { ?emp ex:worksOn ?p } UNION { ?emp ex:leads ?p } }
  }
  ?p ex:status "active" ; rdfs:label ?projectLabel .
  ?emp ex:salary ?sal .
}
GROUP BY ?projectLabel
ORDER BY DESC(?totalSalary)
```

## 12. Which skills required by project Atlas does nobody on the Atlas team have?
- gold: none
- agent: None — there is no skill required by Atlas that nobody on the Atlas team has. Atlas requires three skills, and each is held by at least one team member: Docker (2 members), Python (2 members) and JavaScript (1 member).
- auto-check: correct; model requests: 7; 38.9s

```sparql
SELECT ?skillLabel (COUNT(DISTINCT ?holder) AS ?holders) WHERE {
  ex:proj_Atlas ex:requiresSkill ?skill .
  ?skill rdfs:label ?skillLabel .
  OPTIONAL {
    ?holder ex:worksOn ex:proj_Atlas ;
            ex:hasSkill ?skill .
  }
}
GROUP BY ?skillLabel
ORDER BY ?skillLabel
```

