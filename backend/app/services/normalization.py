import re


def normalize_string(text: str | None) -> str | None:
    """Normalize a single string by trimming whitespace and cleaning punctuation artifacts."""
    if text is None:
        return None

    cleaned = text.strip()
    # Strip accidental surrounding quotes or trailing commas/punctuation
    cleaned = re.sub(r'^[,\."\'`\s]+|[,\."\'`\s]+$', '', cleaned)
    return cleaned if cleaned else None


def normalize_string_list(items: list[str] | None) -> list[str]:
    """
    Deterministically normalize a list of strings (skills, keywords, qualifications):
    1. Clean whitespace and surrounding punctuation artifacts.
    2. Deduplicate case-insensitively while preserving the best-cased version and order.
    3. Keep distinct technologies (e.g., 'React' vs 'React Native', 'Java' vs 'JavaScript').
    """
    if not items:
        return []

    seen_lower: dict[str, str] = {}
    ordered_keys: list[str] = []

    for raw in items:
        cleaned = normalize_string(raw)
        if not cleaned:
            continue

        lower_key = cleaned.lower()

        if lower_key not in seen_lower:
            seen_lower[lower_key] = cleaned
            ordered_keys.append(lower_key)
        else:
            existing = seen_lower[lower_key]
            # Prefer canonical casing (e.g. "Python" over "python" or "PYTHON")
            if cleaned != existing:
                # If new clean string has mixed/capital casing while existing is lower or upper, update
                if existing.islower() or existing.isupper():
                    if not (cleaned.islower() or cleaned.isupper()):
                        seen_lower[lower_key] = cleaned

    return [seen_lower[k] for k in ordered_keys]
