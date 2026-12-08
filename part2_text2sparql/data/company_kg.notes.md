- Naming conventions for IRIs (all in the ex: namespace):
  employees  ex:Firstname_Lastname      (ex:Alice_Johnson)
  departments ex:dept_<Name>            (ex:dept_Engineering, ex:dept_DataScience, ex:dept_HR, ex:dept_Executive)
  projects   ex:proj_<Name>             (ex:proj_Atlas)
  skills     ex:skill_<Name>            (ex:skill_Python, ex:skill_PyTorch, ex:skill_SQL)
  offices    ex:office_<City>           (ex:office_Berlin)
  cities and countries use their English name (ex:Berlin, ex:Germany)
- Every individual has an rdfs:label with its human-readable name. Show labels, not IRIs, in answers.
- Users may refer to people by first name only ("Alice"); resolve with find_entities or a label filter.
- "Engineers" means members of ex:dept_Engineering (ex:worksIn), not a job title match.
- ex:salary and ex:budget are xsd:integer amounts in EUR. ex:hireDate and ex:startDate are xsd:date;
  use YEAR(?d) or compare with "2024-01-01"^^xsd:date.
- The management chain is ex:reportsTo (employee -> direct manager); use the property path
  ex:reportsTo+ for indirect reports. A project lead is linked with ex:leads AND ex:worksOn.
- An employee's city is reached via ex:basedIn / ex:locatedIn, and the country via ex:inCountry.
