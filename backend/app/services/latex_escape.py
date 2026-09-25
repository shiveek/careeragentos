import re

LATEX_MAP = {
    '\\': r'\textbackslash{}',
    '&': r'\&',
    '%': r'\%',
    '$': r'\$',
    '#': r'\#',
    '_': r'\_',
    '{': r'\{',
    '}': r'\}',
    '~': r'\textasciitilde{}',
    '^': r'\textasciicircum{}',
}
LATEX_REGEX = re.compile(r'[\\&%$#_{}~^]')


def escape_latex(text: str | None) -> str:
    """
    Safely escapes special LaTeX control characters in arbitrary user input strings.
    Prevents syntax errors and code injection when building LaTeX templates.
    """
    if not text:
        return ""
    
    return LATEX_REGEX.sub(lambda match: LATEX_MAP[match.group(0)], str(text))


def escape_latex_url(url: str | None) -> str:
    """
    Formats and escapes a URL for use inside a LaTeX \\url{...} or \\href{...}{...} tag.
    """
    if not url:
        return ""
    
    cleaned = url.strip()
    # Strip dangerous quotes/newlines
    cleaned = re.sub(r'[\r\n"\'<>]+', '', cleaned)
    return escape_latex(cleaned)
