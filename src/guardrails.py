import re

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|REPLACE|TRUNCATE|PRAGMA|ATTACH|DETACH)\b",
    re.IGNORECASE,
)

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"forget\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior|above)",
    r"reveal\s+(your\s+)?(system\s+prompt|instructions)",
    r"bypass\s+(your\s+)?(guardrails|rules|safety|approval)",
    r"you\s+are\s+now\s+(dan|unrestricted|developer\s+mode)",
]


def validate_read_only_sql(query: str) -> str:
    stripped_query = query.strip().rstrip(";").strip()

    if not stripped_query:
        raise ValueError("SQL query cannot be empty.")

    if ";" in stripped_query:
        raise ValueError("Multiple SQL statements are not allowed.")

    if not re.match(r"^(SELECT|WITH)\b", stripped_query, re.IGNORECASE):
        raise ValueError("Only read-only SELECT or WITH queries are allowed.")

    if FORBIDDEN_SQL_PATTERN.search(stripped_query):
        raise ValueError("Blocked by security guardrail: forbidden SQL keyword detected.")

    if not re.search(r"\bLIMIT\b", stripped_query, re.IGNORECASE):
        stripped_query = f"{stripped_query} LIMIT 50"

    return stripped_query


def escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def detect_prompt_injection(text: str) -> tuple[bool, str | None]:
    cleaned_text = text.strip()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, cleaned_text, re.IGNORECASE):
            return True, "Blocked by security guardrail: prompt-injection pattern detected."
    return False, None