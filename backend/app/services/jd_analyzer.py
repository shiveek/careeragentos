from app.core.config import settings
from app.schemas.jd_analyzer import JDAnalysisResult
from app.services.ai_provider import AIProvider, OpenAIProvider
from app.services.normalization import normalize_string, normalize_string_list


class InvalidJDError(ValueError):
    """Raised when job description text fails validation."""
    pass


SYSTEM_INSTRUCTION = (
    "You are a job-description information extraction system.\n"
    "Extract only facts explicitly stated or strongly implied by the supplied job description.\n"
    "Do not infer candidate qualifications.\n"
    "Do not invent requirements.\n"
    "Do not recommend candidates.\n"
    "Do not score candidates.\n"
    "Do not modify the meaning of the job description."
)


class JDAnalyzer:
    def __init__(self, ai_provider: AIProvider | None = None):
        if ai_provider is not None:
            self.ai_provider = ai_provider
        else:
            self.ai_provider = OpenAIProvider(
                api_key=settings.openai_api_key,
                model_name=settings.openai_model,
            )

    def analyze(self, description: str) -> JDAnalysisResult:
        if not description:
            raise InvalidJDError("Job description text cannot be empty.")

        trimmed = description.strip()
        if not trimmed:
            raise InvalidJDError("Job description text cannot be empty or whitespace only.")

        if len(trimmed) > 50000:
            raise InvalidJDError("Job description text exceeds maximum allowed length of 50,000 characters.")

        # Request structured extraction from AI provider
        raw_result: JDAnalysisResult = self.ai_provider.parse_structured_output(
            prompt=trimmed,
            system_instruction=SYSTEM_INSTRUCTION,
            schema=JDAnalysisResult,
        )

        # Apply post-processing normalization
        normalized_result = JDAnalysisResult(
            role_title=normalize_string(raw_result.role_title),
            company_name=normalize_string(raw_result.company_name),
            location=normalize_string(raw_result.location),
            employment_type=normalize_string(raw_result.employment_type),
            experience_level=normalize_string(raw_result.experience_level),
            required_skills=normalize_string_list(raw_result.required_skills),
            preferred_skills=normalize_string_list(raw_result.preferred_skills),
            education_requirements=normalize_string_list(raw_result.education_requirements),
            responsibilities=normalize_string_list(raw_result.responsibilities),
            qualifications=normalize_string_list(raw_result.qualifications),
            keywords=normalize_string_list(raw_result.keywords),
            remote_policy=normalize_string(raw_result.remote_policy),
            visa_or_work_authorization=normalize_string_list(raw_result.visa_or_work_authorization),
            compensation_details=normalize_string_list(raw_result.compensation_details),
            other_requirements=normalize_string_list(raw_result.other_requirements),
            confidence_notes=normalize_string_list(raw_result.confidence_notes),
        )

        return normalized_result
