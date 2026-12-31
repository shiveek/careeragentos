import re

# Controlled canonical skill aliases dictionary
CANONICAL_ALIASES: dict[str, str] = {
    "rest api": "REST API",
    "rest apis": "REST API",
    "restful api": "REST API",
    "restful apis": "REST API",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "postgres sql": "PostgreSQL",
    "js": "JavaScript",
    "ts": "TypeScript",
    "py": "Python",
    "docker container": "Docker",
    "docker containers": "Docker",
    "k8s": "Kubernetes",
    "git version control": "Git",
}

# Technologies that must explicitly be kept distinct and never matched together
DISTINCT_TECH_PAIRS: set[tuple[str, str]] = {
    ("react", "react native"),
    ("java", "javascript"),
    ("aws", "azure"),
    ("postgresql", "mysql"),
    ("fastapi", "flask"),
    ("c", "c++"),
    ("c", "c#"),
}


def normalize_skill(skill: str) -> str:
    """Clean and normalize a skill string, resolving canonical aliases where defined."""
    if not skill:
        return ""

    cleaned = skill.strip()
    cleaned = re.sub(r'^[,\."\'`\s]+|[,\."\'`\s]+$', '', cleaned)
    lower_key = cleaned.lower()

    if lower_key in CANONICAL_ALIASES:
        return CANONICAL_ALIASES[lower_key]

    return cleaned


def skills_match(skill1: str, skill2: str) -> bool:
    """
    Check if two skill names match deterministically:
    1. Returns True if canonical representations or case-insensitive forms are equal.
    2. Enforces explicit distinction rules (e.g. 'Java' != 'JavaScript', 'React' != 'React Native').
    """
    norm1 = normalize_skill(skill1)
    norm2 = normalize_skill(skill2)

    if not norm1 or not norm2:
        return False

    lower1 = norm1.lower()
    lower2 = norm2.lower()

    # Exact or canonical equality match
    if lower1 == lower2:
        return True

    # Check distinct tech pair exclusions
    pair = tuple(sorted([lower1, lower2]))
    for d1, d2 in DISTINCT_TECH_PAIRS:
        if tuple(sorted([d1, d2])) == pair:
            return False

    # Whole-token/word-boundary match (prevents 'C' matching 'Docker'/'CSS', 'R' matching 'React', 'Go' matching 'Django', 'SQL' matching 'NoSQL')
    def _contains_token(needle: str, haystack: str) -> bool:
        pattern = re.compile(rf'(?:^|[^a-z0-9+#]){re.escape(needle)}(?:$|[^a-z0-9+#])')
        return bool(pattern.search(haystack))

    if _contains_token(lower1, lower2) or _contains_token(lower2, lower1):
        # Check if the difference is a distinct tech keyword like 'native' in 'react native'
        if ("native" in lower1 or "native" in lower2) and ("react" in lower1 or "react" in lower2):
            return False
        if ("script" in lower1 or "script" in lower2) and ("java" in lower1 or "java" in lower2):
            return False
        return True

    return False


def match_skill_sets(
    jd_skills: list[str],
    candidate_skills: list[str],
) -> tuple[list[tuple[str, str]], list[str]]:
    """
    Compare a list of required/preferred JD skills against candidate skills.
    Returns:
      - matched_pairs: list of (jd_skill, candidate_skill)
      - missing_jd_skills: list of jd_skill strings that could not be matched
    """
    matched_pairs: list[tuple[str, str]] = []
    missing_jd_skills: list[str] = []

    for jd_skill in jd_skills:
        found_match = False
        for cand_skill in candidate_skills:
            if skills_match(jd_skill, cand_skill):
                matched_pairs.append((jd_skill, cand_skill))
                found_match = True
                break
        if not found_match:
            missing_jd_skills.append(jd_skill)

    return matched_pairs, missing_jd_skills
