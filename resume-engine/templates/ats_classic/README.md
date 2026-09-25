# ATS Classic Resume Template

The `ats_classic` template is designed for maximum ATS (Applicant Tracking System) readability and machine parseability.

## Design Highlights
- **Single Column Layout**: Standard top-to-bottom reading flow for automated resume parsers.
- **No Graphics / Tables**: Avoids text frames, tables, skill bars, icons, or floating elements that cause ATS parsing failures.
- **Standard Typography**: Uses standard 10pt letter fonts with explicit section titles (`SUMMARY`, `SKILLS`, `EXPERIENCE`, `PROJECTS`, `EDUCATION`).
- **Selectable & Searchable PDF**: Text rendered as plain vector text without rasterization or canvas wrapping.
- **Safe Escaping**: All dynamic candidate data is sanitized and escaped before LaTeX compilation.
