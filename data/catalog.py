"""Static, invented org catalog used to build the `mapping` table and to
assign every synthetic employee a cost center, capability and skill.

Everything here is made up. Change names freely; the generator only relies
on the shape of these structures.
"""

SEED = 42

# geo code -> (share of employees, "geography" bucket used in mapping, locations)
GEOS = {
    "KGS": (0.60, "India", ["Bangalore", "Hyderabad", "Pune", "Chennai", "Gurgaon"]),
    "US": (0.25, "US", ["Austin, TX", "New York, NY", "Atlanta, GA", "Chicago, IL", "Seattle, WA"]),
    "UK": (0.15, "UK", ["London", "Manchester", "Edinburgh", "Birmingham"]),
}

# Faker locale per geo, so names look plausible for the region
FAKER_LOCALES = {"KGS": "en_IN", "US": "en_US", "UK": "en_GB"}

# job level -> weight (pyramid shape: many junior, few senior)
JOB_LEVELS = {
    "Analyst": 25,
    "Consultant": 30,
    "Senior Consultant": 20,
    "Manager": 15,
    "Senior Manager": 7,
    "Director": 3,
}

# employee_type -> weight
EMPLOYEE_TYPES = {"Full-time": 85, "Contractor": 10, "Borrowed": 5}

# employee_status -> weight
EMPLOYEE_STATUSES = {"Active": 96, "On Leave": 4}

# Each cost center maps to ONE capability cluster / capability / service community
# (the real `mapping` table has primary key (geo, cost_center)).
# cost_center: (group, capability_cluster, capability, service_community, capability_lead, skills)
COST_CENTERS = {
    "Data Engineering": (
        "Core Consulting", "Data & Analytics", "Data Engineering", "Real-time Analytics",
        "Priya Raman", ["Python", "Spark", "Kafka", "Airflow", "SQL"],
    ),
    "Business Intelligence": (
        "Core Consulting", "Data & Analytics", "Business Intelligence", "Reporting & Dashboards",
        "Meera Iyer", ["Power BI", "Tableau", "SQL", "DAX"],
    ),
    "Data Science": (
        "Core Consulting", "Data & Analytics", "Data Science", "Applied ML",
        "Arjun Menon", ["Python", "Machine Learning", "PyTorch", "NLP"],
    ),
    "Cloud Engineering": (
        "Core Consulting", "Cloud Engineering", "AWS Migration", "AWS Infrastructure",
        "Rahul Verma", ["AWS", "Terraform", "Kubernetes", "Docker"],
    ),
    "Cloud Platform": (
        "Managed Services", "Cloud Engineering", "Azure Platform", "Azure Operations",
        "Sneha Kulkarni", ["Azure", "Bicep", "Kubernetes", "PowerShell"],
    ),
    "Cyber Security": (
        "Core Consulting", "Cyber Security", "Security Operations", "Threat Monitoring",
        "Vikram Shah", ["Splunk", "SIEM", "Incident Response", "Python"],
    ),
    "Identity & Access": (
        "Managed Services", "Cyber Security", "Identity Management", "IAM Implementation",
        "Nisha Pillai", ["Okta", "SailPoint", "Active Directory"],
    ),
    "SAP Services": (
        "Managed Services", "Enterprise Applications", "SAP ECC", "SAP Implementation",
        "Amit Patel", ["SAP MM", "SAP FICO", "SAP ABAP", "SAP SD"],
    ),
    "Oracle Applications": (
        "Managed Services", "Enterprise Applications", "Oracle Cloud", "Oracle Implementation",
        "Kavita Nair", ["Oracle Fusion", "PL/SQL", "OIC"],
    ),
    "Consulting Engineering": (
        "Core Consulting", "Application Development", "Java Engineering", "Backend Services",
        "James Wilson", ["Java", "Spring Boot", "Microservices", "AWS"],
    ),
    "Digital Experience": (
        "Core Consulting", "Application Development", "Frontend Engineering", "Web Experience",
        "Ananya Rao", ["React", "TypeScript", "Node.js", "UX Design"],
    ),
    "Quality Engineering": (
        "Managed Services", "Quality Engineering", "Test Automation", "Automation Testing",
        "Suresh Babu", ["Selenium", "Cypress", "Java", "Performance Testing"],
    ),
    "Infrastructure Operations": (
        "Managed Services", "Infrastructure & Operations", "Platform Operations", "Infrastructure Support",
        "Deepak Joshi", ["Linux", "VMware", "Ansible", "Monitoring"],
    ),
    "Digital Strategy": (
        "Core Consulting", "Digital Transformation", "Process Consulting", "Operating Model Design",
        "Laura Bennett", ["Business Analysis", "Agile Delivery", "Process Mapping"],
    ),
}

# how employees spread across cost centers (default 1.0 each); tweak to skew
COST_CENTER_WEIGHTS = {
    "Data Engineering": 1.6, "Cloud Engineering": 1.4, "Consulting Engineering": 1.6,
    "SAP Services": 1.2, "Digital Experience": 1.2, "Cyber Security": 0.9,
    "Digital Strategy": 0.6, "Identity & Access": 0.6, "Oracle Applications": 0.7,
}
