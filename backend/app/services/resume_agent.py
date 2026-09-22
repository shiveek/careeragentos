from app.core.config import settings
from app.models.job_description import JobDescription
from app.models.resume import ResumeDocument
from app.schemas.match import MatchResult
from app.schemas.resume import ResumeTailoringPlan
from app.services.ai_provider import AIProvider, OpenAIProvider

SYSTEM_INSTRUCTION = (
    "You are an evidence-grounded resume tailoring system.\n\n"
    "Adapt an existing candidate resume to a specific job description.\n\n"
    "You may:\n"
    "* improve wording\n"
    "* improve clarity\n"
    "* reorder information\n"
    "* prioritize relevant skills\n"
    "* prioritize relevant projects\n"
    "* rewrite supported bullets\n"
    "* align terminology with the job description\n\n"
    "You may ONLY state candidate facts supported by:\n"
    "1. the candidate knowledge base\n"
    "2. the original resume\n"
    "3. supplied candidate evidence\n\n"
    "The job description is not evidence that the candidate possesses a skill.\n\n"
    "Never invent:\n"
    "* skills\n"
    "* projects\n"
    "* experience\n"
    "* dates\n"
    "* employers\n"
    "* job titles\n"
    "* certifications\n"
    "* technologies\n"
    "* metrics\n"
    "* achievements\n"
    "* education\n"
    "* awards\n\n"
    "When evidence does not exist, omit the claim or mark it unsupported.\n\n"
    "Return structured output only."
)


class ResumeAgent:
    def __init__(self, ai_provider: AIProvider | None = None):
        if ai_provider is not None:
            self.ai_provider = ai_provider
        else:
            self.ai_provider = OpenAIProvider(
                api_key=settings.openai_api_key,
                model_name=settings.openai_model,
            )

    def create_tailoring_plan(
        self,
        master_resume: ResumeDocument,
        job_description: JobDescription,
        match_result: MatchResult,
        candidate_knowledge_base: dict,
    ) -> ResumeTailoringPlan:
        """Generate structured tailoring plan by prompting the AIProvider."""
        prompt = (
            f"=== TARGET JOB DESCRIPTION ===\n"
            f"Role Title: {job_description.role_title}\n"
            f"Company: {job_description.company_name}\n"
            f"Required Skills: {job_description.required_skills}\n"
            f"Preferred Skills: {job_description.preferred_skills}\n\n"
            f"=== CANDIDATE MATCH ANALYSIS ===\n"
            f"Job Fit Score: {match_result.overall_score}\n"
            f"Matched Required Skills: {[m.job_skill for m in match_result.matched_required_skills]}\n"
            f"Missing Required Skills: {match_result.missing_required_skills}\n"
            f"Missing Preferred Skills: {match_result.missing_preferred_skills}\n\n"
            f"=== CANDIDATE KNOWLEDGE BASE ===\n"
            f"Skills: {candidate_knowledge_base.get('skills', [])}\n"
            f"Projects: {candidate_knowledge_base.get('projects', [])}\n"
            f"Evidence Records: {candidate_knowledge_base.get('evidence', [])}\n\n"
            f"=== MASTER RESUME TEXT ===\n"
            f"{master_resume.raw_text}\n"
        )

        plan: ResumeTailoringPlan = self.ai_provider.parse_structured_output(
            prompt=prompt,
            system_instruction=SYSTEM_INSTRUCTION,
            schema=ResumeTailoringPlan,
        )

        return plan
