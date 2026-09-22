import re


SECTION_HEADER_MAP: dict[str, str] = {
    "SUMMARY": "summary",
    "PROFILE": "summary",
    "PROFESSIONAL SUMMARY": "summary",
    "EXECUTIVE SUMMARY": "summary",
    "SKILLS": "skills",
    "TECHNICAL SKILLS": "skills",
    "CORE COMPETENCIES": "skills",
    "EXPERIENCE": "experience",
    "WORK EXPERIENCE": "experience",
    "PROFESSIONAL EXPERIENCE": "experience",
    "EMPLOYMENT": "experience",
    "PROJECTS": "projects",
    "KEY PROJECTS": "projects",
    "ACADEMIC PROJECTS": "projects",
    "EDUCATION": "education",
    "ACADEMIC BACKGROUND": "education",
    "CERTIFICATIONS": "certifications",
    "CERTIFICATES": "certifications",
    "LICENSES": "certifications",
    "ACHIEVEMENTS": "achievements",
    "HONORS": "achievements",
    "AWARDS": "achievements",
}


class ResumeParser:
    """Deterministic section parser for master resume text."""

    @staticmethod
    def parse_sections(raw_text: str) -> list[dict]:
        """
        Parses raw resume text into structured section blocks:
        returns list of dicts with:
        - section_type
        - section_order
        - title
        - content
        """
        if not raw_text or not raw_text.strip():
            return []

        lines = raw_text.strip().splitlines()
        sections: list[dict] = []

        current_title: str = "Header / General"
        current_type: str = "other"
        current_lines: list[str] = []
        section_counter = 1

        header_regex = re.compile(r'^(?:[A-Z\s]{2,40}|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*):?$')

        for line in lines:
            stripped = line.strip()
            if not stripped:
                current_lines.append("")
                continue

            # Clean header candidate (strip trailing colons, uppercase)
            clean_hdr = re.sub(r'[:#*]+$', '', stripped).strip().upper()

            if clean_hdr in SECTION_HEADER_MAP or (header_regex.match(stripped) and len(stripped) <= 40 and not stripped.endswith(".")):
                if current_lines and "".join(current_lines).strip():
                    sections.append({
                        "section_type": current_type,
                        "section_order": section_counter,
                        "title": current_title,
                        "content": "\n".join(current_lines).strip(),
                    })
                    section_counter += 1
                    current_lines = []

                current_title = stripped.rstrip(":")
                current_type = SECTION_HEADER_MAP.get(clean_hdr, "other")
            else:
                current_lines.append(line)

        if current_lines and "".join(current_lines).strip():
            sections.append({
                "section_type": current_type,
                "section_order": section_counter,
                "title": current_title,
                "content": "\n".join(current_lines).strip(),
            })

        return sections
