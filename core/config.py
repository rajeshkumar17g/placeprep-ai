"""All settings in one place. Change values here, not inside the logic files."""

APP_NAME = "PlacePrep AI"

# Models are tried from left to right. If one is busy, the next one is used.
TEXT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
EMBED_MODEL = "gemini-embedding-001"

BRANCHES = ["CSE", "CSE (AI & ML)", "CSE (Data Science)", "IT", "ECE", "EEE", "Mechanical", "Civil", "Other"]
ROLES = ["Java Developer", "Python Developer", "Full Stack Developer", "Software Engineer", "Data Analyst"]
INTERVIEW_TYPES = ["Mixed (Technical + HR)", "Technical", "HR"]
DIFFICULTY = ["Match my level", "Easy", "Medium", "Hard"]

# Skills are grouped by the readiness category they count towards.
SKILLS = {
    "Programming": ["Java", "Python", "C", "C++", "JavaScript"],
    "DSA": ["DSA"],
    "Core CS": ["OOPS", "DBMS", "SQL", "MongoDB", "Operating Systems", "Computer Networks"],
    "Development": ["HTML & CSS", "React", "Node.js", "Spring Boot", "Django", "Git", "Pandas", "Power BI"],
}
ALL_SKILLS = [skill for group in SKILLS.values() for skill in group]

LEVELS = ["Beginner", "Basic", "Intermediate", "Advanced", "Expert"]
LEVEL_HELP = {
    "Beginner": "I know the name and the idea. Example: I can say what a loop is.",
    "Basic": "I can write small programs with help. Example: print a pattern using a loop.",
    "Intermediate": "I solve common problems alone. Example: reverse a string or join two tables.",
    "Advanced": "I build features and explain my choices. Example: a login module with a database.",
    "Expert": "I can design, optimise and teach it. Example: improve a slow system and explain why.",
}

# Category weights for each role. Every row adds up to 100.
CATEGORIES = ["Programming", "DSA", "Core CS", "Development", "Projects", "Communication"]
ROLE_WEIGHTS = {
    "Java Developer":       [25, 20, 15, 15, 15, 10],
    "Python Developer":     [25, 20, 15, 15, 15, 10],
    "Full Stack Developer": [20, 10, 15, 30, 15, 10],
    "Software Engineer":    [20, 25, 20, 10, 15, 10],
    "Data Analyst":         [15, 5, 30, 20, 15, 15],
}
PROJECT_POINTS = {"None yet": 0, "1 project": 40, "2 projects": 70, "3 or more": 100}

# The most useful skills for each role are asked first.
ROLE_FOCUS = {
    "Java Developer": ["Java", "OOPS", "Spring Boot", "SQL", "DSA", "DBMS"],
    "Python Developer": ["Python", "Django", "SQL", "DSA", "OOPS", "DBMS"],
    "Full Stack Developer": ["JavaScript", "React", "Node.js", "SQL", "HTML & CSS", "MongoDB"],
    "Software Engineer": ["DSA", "OOPS", "Operating Systems", "DBMS", "Computer Networks", "SQL"],
    "Data Analyst": ["SQL", "Pandas", "Power BI", "Python", "DBMS"],
}

# How much each part of an answer is worth. Adds up to 100.
ANSWER_WEIGHTS = {"correctness": 30, "relevance": 20, "completeness": 20, "clarity": 15, "explanation": 15}

STRONG, WEAK = 7.0, 5.0      # skill averages out of 10
MAX_ANSWER_CHARS = 2500
