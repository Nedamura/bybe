"""Subject areas for modules (DEC-029): titles such as "Undergraduate in Databases" come from them.

The CS/IT check at import suggests one (Gemini, in the same request); offline, a keyword guess.
The student can change it. General Computing is the fallback.
"""

import re

GENERAL_COMPUTING = "General Computing"

SUBJECT_AREAS = (
    "Programming",
    "Data Structures & Algorithms",
    "Databases",
    "Networking",
    "Operating Systems",
    "Web Development",
    "Software Engineering",
    "Cybersecurity",
    "Artificial Intelligence",
    "Computer Hardware",
    "IT & Society",
    GENERAL_COMPUTING,
)

# A few telling words for each area, for the offline guess (General Computing has none)
def area_slug(area):
    """The subject area as a style name, for its colour: "IT & Society" -> "it-society"."""
    return re.sub(r"[^a-z]+", "-", (area or GENERAL_COMPUTING).lower()).strip("-")


AREA_KEYWORDS = {
    "Programming": (
        "variable",
        "function",
        "loop",
        "recursion",
        "class",
        "object",
        "python",
        "java",
        "compiler",
        "syntax",
        "inheritance",
        "polymorphism",
    ),
    "Data Structures & Algorithms": (
        "algorithm",
        "stack",
        "queue",
        "linked list",
        "binary tree",
        "sorting",
        "big o",
        "graph",
        "hash table",
        "complexity",
    ),
    "Databases": (
        "database",
        "sql",
        "table",
        "primary key",
        "foreign key",
        "query",
        "dbms",
        "normalization",
        "relational",
        "record",
    ),
    "Networking": (
        "network",
        "protocol",
        "tcp",
        "ip address",
        "router",
        "packet",
        "lan",
        "osi",
        "bandwidth",
        "dns",
    ),
    "Operating Systems": (
        "operating system",
        "process",
        "thread",
        "kernel",
        "scheduling",
        "memory management",
        "file system",
        "deadlock",
    ),
    "Web Development": (
        "html",
        "css",
        "javascript",
        "web page",
        "browser",
        "http",
        "front end",
        "backend",
        "website",
    ),
    "Software Engineering": (
        "requirements",
        "software development",
        "testing",
        "agile",
        "scrum",
        "uml",
        "waterfall",
        "maintenance",
    ),
    "Cybersecurity": (
        "security",
        "encryption",
        "malware",
        "attack",
        "firewall",
        "password",
        "phishing",
        "vulnerability",
    ),
    "Artificial Intelligence": (
        "artificial intelligence",
        "machine learning",
        "neural network",
        "training data",
        "model",
        "ai",
    ),
    "Computer Hardware": (
        "cpu",
        "processor",
        "motherboard",
        "ram",
        "hard drive",
        "hardware",
        "input device",
        "transistor",
    ),
    "IT & Society": (
        "society",
        "ethics",
        "digital divide",
        "privacy",
        "history of computing",
        "social media",
        "information age",
    ),
}

AREA_PATTERNS = {
    area: re.compile(r"\b(" + "|".join(re.escape(word) for word in words) + r")s?\b")
    for area, words in AREA_KEYWORDS.items()
}


def guess_subject_area(text):
    """The area whose keywords appear most often in the text, or General Computing."""
    lowered = text.lower()
    counts = {area: len(pattern.findall(lowered)) for area, pattern in AREA_PATTERNS.items()}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else GENERAL_COMPUTING


def known_subject_area(name):
    """The area from the list matching this name (ignoring case and spaces), or None."""
    if not isinstance(name, str):
        return None
    wanted = " ".join(name.split()).lower()
    for area in SUBJECT_AREAS:
        if area.lower() == wanted:
            return area
    return None
