"""
Builds data/company_kg.ttl - a small knowledge graph about a fictional company
("Nordwind Analytics") made for this assignment.

The five employees of the SQL tutorial (Alice, Bob, Carol, Dave, Eve) keep their
departments, salaries and hire dates, so the tutorial questions can be asked to both
systems.  The graph adds what a single table does not model well: a management
hierarchy, mentoring, projects, required skills, offices, cities and countries.

    python build_kg.py            # writes data/company_kg.ttl
"""
from pathlib import Path

from rdflib import RDF, RDFS, XSD, Graph, Literal, Namespace, OWL

EX = Namespace("http://example.org/company#")
OUT = Path(__file__).parent / "data" / "company_kg.ttl"

# ------------------------------------------------------------------ data
# key, full name, department, job title, salary, hire date, office, manager
EMPLOYEES = [
    ("Alice_Johnson", "Alice Johnson", "Engineering", "Senior Software Engineer", 120000, "2023-01-15", "Berlin", "Carol_White"),
    ("Bob_Miller", "Bob Miller", "Marketing", "Marketing Specialist", 85000, "2023-06-01", "Munich", "Grace_Lee"),
    ("Carol_White", "Carol White", "Engineering", "Engineering Manager", 135000, "2022-03-20", "Berlin", "Henry_Clark"),
    ("Dave_Brown", "Dave Brown", "Sales", "Account Executive", 90000, "2024-01-10", "Munich", "Ivan_Petrov"),
    ("Eve_Davis", "Eve Davis", "Engineering", "Data Engineer", 110000, "2024-07-01", "Amsterdam", "Carol_White"),
    ("Frank_Wilson", "Frank Wilson", "Engineering", "Machine Learning Engineer", 128000, "2022-11-07", "Berlin", "Carol_White"),
    ("Grace_Lee", "Grace Lee", "Marketing", "Head of Marketing", 125000, "2021-04-12", "Munich", "Henry_Clark"),
    ("Henry_Clark", "Henry Clark", "Executive", "Chief Executive Officer", 210000, "2019-09-01", "Berlin", None),
    ("Ivan_Petrov", "Ivan Petrov", "Sales", "Head of Sales", 130000, "2020-02-17", "Munich", "Henry_Clark"),
    ("Julia_Schmidt", "Julia Schmidt", "Engineering", "Frontend Developer", 98000, "2023-09-04", "Amsterdam", "Carol_White"),
    ("Kevin_Nguyen", "Kevin Nguyen", "Engineering", "DevOps Engineer", 115000, "2022-06-13", "Berlin", "Carol_White"),
    ("Laura_Rossi", "Laura Rossi", "DataScience", "Data Scientist", 118000, "2023-02-27", "Amsterdam", "Maya_Kapoor"),
    ("Maya_Kapoor", "Maya Kapoor", "DataScience", "Head of Data Science", 140000, "2021-08-30", "Amsterdam", "Henry_Clark"),
    ("Nikolai_Sokolov", "Nikolai Sokolov", "DataScience", "Junior Data Analyst", 72000, "2024-10-14", "Berlin", "Maya_Kapoor"),
    ("Olivia_Martin", "Olivia Martin", "Sales", "Sales Representative", 78000, "2024-03-25", "Amsterdam", "Ivan_Petrov"),
    ("Paul_Fischer", "Paul Fischer", "HR", "HR Manager", 95000, "2020-11-02", "Munich", "Henry_Clark"),
    ("Quinn_Taylor", "Quinn Taylor", "HR", "Recruiter", 68000, "2025-01-20", "Berlin", "Paul_Fischer"),
    ("Rita_Gomez", "Rita Gomez", "Marketing", "Content Writer", 70000, "2025-05-12", "Amsterdam", "Grace_Lee"),
]

SKILLS_OF = {
    "Alice_Johnson": ["Python", "SQL", "Docker"],
    "Bob_Miller": ["SEO", "Copywriting"],
    "Carol_White": ["Python", "Kubernetes", "Leadership"],
    "Dave_Brown": ["Negotiation", "CRM"],
    "Eve_Davis": ["Python", "SQL", "Spark"],
    "Frank_Wilson": ["Python", "PyTorch", "Docker"],
    "Grace_Lee": ["Leadership", "SEO", "Analytics"],
    "Henry_Clark": ["Leadership", "Negotiation"],
    "Ivan_Petrov": ["Negotiation", "CRM", "Leadership"],
    "Julia_Schmidt": ["JavaScript", "React"],
    "Kevin_Nguyen": ["Docker", "Kubernetes", "Terraform"],
    "Laura_Rossi": ["Python", "Statistics", "PyTorch"],
    "Maya_Kapoor": ["Statistics", "Python", "Leadership"],
    "Nikolai_Sokolov": ["SQL", "Analytics"],
    "Olivia_Martin": ["CRM"],
    "Paul_Fischer": ["Recruiting", "Leadership"],
    "Quinn_Taylor": ["Recruiting"],
    "Rita_Gomez": ["Copywriting", "SEO"],
}

SKILL_CATEGORY = {
    "Python": "technical", "SQL": "technical", "Docker": "technical", "Kubernetes": "technical",
    "Terraform": "technical", "Spark": "technical", "PyTorch": "technical", "Statistics": "technical",
    "JavaScript": "technical", "React": "technical", "SEO": "business", "Copywriting": "business",
    "Analytics": "business", "Negotiation": "business", "CRM": "business", "Leadership": "management",
    "Recruiting": "management",
}

DEPARTMENTS = {  # key: (label, head)
    "Engineering": ("Engineering", "Carol_White"),
    "Marketing": ("Marketing", "Grace_Lee"),
    "Sales": ("Sales", "Ivan_Petrov"),
    "DataScience": ("Data Science", "Maya_Kapoor"),
    "HR": ("Human Resources", "Paul_Fischer"),
    "Executive": ("Executive Board", "Henry_Clark"),
}

# key: label, description, owner department, lead, budget, start, status, required skills, members
PROJECTS = {
    "Atlas": ("Atlas", "Rebuild of the customer self-service portal", "Engineering", "Carol_White",
              500000, "2023-03-01", "active", ["Python", "JavaScript", "Docker"],
              ["Alice_Johnson", "Carol_White", "Julia_Schmidt", "Kevin_Nguyen"]),
    "Beacon": ("Beacon", "Company-wide data pipeline platform", "Engineering", "Alice_Johnson",
               320000, "2023-10-15", "active", ["Python", "SQL", "Spark"],
               ["Alice_Johnson", "Eve_Davis", "Kevin_Nguyen"]),
    "Comet": ("Comet", "Brand relaunch campaign", "Marketing", "Grace_Lee",
              150000, "2024-02-01", "completed", ["SEO", "Copywriting"],
              ["Bob_Miller", "Grace_Lee", "Julia_Schmidt", "Rita_Gomez"]),
    "Delta": ("Delta", "Demand forecasting model", "DataScience", "Frank_Wilson",
              280000, "2024-05-20", "active", ["Python", "PyTorch", "Statistics"],
              ["Eve_Davis", "Frank_Wilson", "Laura_Rossi"]),
    "Echo": ("Echo", "Customer churn analytics", "DataScience", "Maya_Kapoor",
             120000, "2022-09-01", "completed", ["SQL", "Statistics", "Analytics"],
             ["Laura_Rossi", "Maya_Kapoor", "Nikolai_Sokolov"]),
}

MENTORING = [("Carol_White", "Eve_Davis"), ("Frank_Wilson", "Nikolai_Sokolov"),
             ("Maya_Kapoor", "Laura_Rossi"), ("Alice_Johnson", "Julia_Schmidt"),
             ("Grace_Lee", "Rita_Gomez")]

OFFICES = {"Berlin": ("Berlin", "Germany", 2019), "Munich": ("Munich", "Germany", 2020),
           "Amsterdam": ("Amsterdam", "Netherlands", 2021)}
COUNTRIES = {"Germany": "Germany", "Netherlands": "Netherlands"}


def build() -> Graph:
    g = Graph()
    g.bind("ex", EX)
    g.bind("owl", OWL)

    # ---- schema (TBox) -------------------------------------------------
    classes = {
        "Employee": "A person employed by the company.",
        "Department": "An organisational unit of the company.",
        "Project": "An internal project carried out by employees.",
        "Skill": "A competence an employee has or a project requires.",
        "Office": "A company office.",
        "City": "A city.",
        "Country": "A country.",
    }
    for c, comment in classes.items():
        g.add((EX[c], RDF.type, OWL.Class))
        g.add((EX[c], RDFS.label, Literal(c)))
        g.add((EX[c], RDFS.comment, Literal(comment)))

    obj_props = {  # name: (domain, range, comment)
        "worksIn": ("Employee", "Department", "employee belongs to the department"),
        "reportsTo": ("Employee", "Employee", "direct line manager of the employee"),
        "headOf": ("Employee", "Department", "employee is the head of the department"),
        "mentors": ("Employee", "Employee", "subject mentors the object"),
        "hasSkill": ("Employee", "Skill", "employee has the skill"),
        "worksOn": ("Employee", "Project", "employee is a member of the project"),
        "leads": ("Employee", "Project", "employee is the project lead (leads implies worksOn)"),
        "basedIn": ("Employee", "Office", "office the employee works from"),
        "ownedBy": ("Project", "Department", "department responsible for the project"),
        "requiresSkill": ("Project", "Skill", "skill needed by the project"),
        "locatedIn": ("Office", "City", "city of the office"),
        "inCountry": ("City", "Country", "country of the city"),
    }
    for p, (d, r, comment) in obj_props.items():
        g.add((EX[p], RDF.type, OWL.ObjectProperty))
        g.add((EX[p], RDFS.domain, EX[d]))
        g.add((EX[p], RDFS.range, EX[r]))
        g.add((EX[p], RDFS.comment, Literal(comment)))

    data_props = {
        "salary": ("Employee", XSD.integer, "yearly gross salary in EUR"),
        "hireDate": ("Employee", XSD.date, "date the employee was hired"),
        "jobTitle": ("Employee", XSD.string, "job title"),
        "budget": ("Project", XSD.integer, "project budget in EUR"),
        "startDate": ("Project", XSD.date, "project start date"),
        "status": ("Project", XSD.string, "'active' or 'completed'"),
        "description": ("Project", XSD.string, "short description of the project"),
        "category": ("Skill", XSD.string, "'technical', 'business' or 'management'"),
        "openedIn": ("Office", XSD.gYear, "year the office was opened"),
    }
    for p, (d, r, comment) in data_props.items():
        g.add((EX[p], RDF.type, OWL.DatatypeProperty))
        g.add((EX[p], RDFS.domain, EX[d]))
        g.add((EX[p], RDFS.range, r))
        g.add((EX[p], RDFS.comment, Literal(comment)))

    # ---- instances (ABox) ----------------------------------------------
    for key, label in COUNTRIES.items():
        g.add((EX[key], RDF.type, EX.Country))
        g.add((EX[key], RDFS.label, Literal(label)))

    for key, (city, country, year) in OFFICES.items():
        office = EX[f"office_{key}"]
        g.add((EX[city], RDF.type, EX.City))
        g.add((EX[city], RDFS.label, Literal(city)))
        g.add((EX[city], EX.inCountry, EX[country]))
        g.add((office, RDF.type, EX.Office))
        g.add((office, RDFS.label, Literal(f"{city} office")))
        g.add((office, EX.locatedIn, EX[city]))
        g.add((office, EX.openedIn, Literal(str(year), datatype=XSD.gYear)))

    for skill, cat in SKILL_CATEGORY.items():
        s = EX[f"skill_{skill}"]
        g.add((s, RDF.type, EX.Skill))
        g.add((s, RDFS.label, Literal(skill)))
        g.add((s, EX.category, Literal(cat)))

    for key, (label, head) in DEPARTMENTS.items():
        d = EX[f"dept_{key}"]
        g.add((d, RDF.type, EX.Department))
        g.add((d, RDFS.label, Literal(label)))
        g.add((EX[head], EX.headOf, d))

    for key, name, dept, title, salary, hired, office, manager in EMPLOYEES:
        e = EX[key]
        g.add((e, RDF.type, EX.Employee))
        g.add((e, RDFS.label, Literal(name)))
        g.add((e, EX.worksIn, EX[f"dept_{dept}"]))
        g.add((e, EX.jobTitle, Literal(title)))
        g.add((e, EX.salary, Literal(salary, datatype=XSD.integer)))
        g.add((e, EX.hireDate, Literal(hired, datatype=XSD.date)))
        g.add((e, EX.basedIn, EX[f"office_{office}"]))
        if manager:
            g.add((e, EX.reportsTo, EX[manager]))
        for skill in SKILLS_OF[key]:
            g.add((e, EX.hasSkill, EX[f"skill_{skill}"]))

    for key, (label, desc, dept, lead, budget, start, status, req, members) in PROJECTS.items():
        p = EX[f"proj_{key}"]
        g.add((p, RDF.type, EX.Project))
        g.add((p, RDFS.label, Literal(label)))
        g.add((p, EX.description, Literal(desc)))
        g.add((p, EX.ownedBy, EX[f"dept_{dept}"]))
        g.add((p, EX.budget, Literal(budget, datatype=XSD.integer)))
        g.add((p, EX.startDate, Literal(start, datatype=XSD.date)))
        g.add((p, EX.status, Literal(status)))
        g.add((EX[lead], EX.leads, p))
        for s in req:
            g.add((p, EX.requiresSkill, EX[f"skill_{s}"]))
        for m in members:
            g.add((EX[m], EX.worksOn, p))

    for mentor, mentee in MENTORING:
        g.add((EX[mentor], EX.mentors, EX[mentee]))

    return g


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    graph = build()
    graph.serialize(OUT, format="turtle")
    print(f"wrote {len(graph)} triples to {OUT}")
