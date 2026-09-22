from abc import ABC, abstractmethod
from typing import TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class AIProviderError(Exception):
    """Base exception for AI provider operations."""
    def __init__(self, message: str = "AI service provider error"):
        self.message = message
        super().__init__(self.message)


class AIAuthenticationError(AIProviderError):
    """Raised when AI service authentication fails (e.g. missing or invalid API key)."""
    pass


class AITimeoutError(AIProviderError):
    """Raised when AI service call times out."""
    pass


class AIRateLimitError(AIProviderError):
    """Raised when AI service rate limit is exceeded."""
    pass


class AIOutputParsingError(AIProviderError):
    """Raised when AI service output fails Pydantic schema validation."""
    pass


class AIProvider(ABC):
    @abstractmethod
    def parse_structured_output(
        self,
        prompt: str,
        system_instruction: str,
        schema: type[T],
    ) -> T:
        """Parse unstructured text prompt into a structured Pydantic schema object."""
        pass


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str | None, model_name: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model_name = model_name

    def parse_structured_output(
        self,
        prompt: str,
        system_instruction: str,
        schema: type[T],
    ) -> T:
        if not self.api_key or not self.api_key.strip():
            raise AIAuthenticationError("OpenAI API key is missing or not configured.")

        try:
            import openai
        except ImportError:
            raise AIProviderError("The 'openai' library is not installed.")

        try:
            client = openai.OpenAI(api_key=self.api_key)
            completion = client.beta.chat.completions.parse(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                response_format=schema,
            )

            message = completion.choices[0].message
            if message.refusal:
                raise AIOutputParsingError(f"Model refused to process request: {message.refusal}")

            if message.parsed is None:
                raise AIOutputParsingError("Model failed to return structured output.")

            return message.parsed

        except openai.AuthenticationError as e:
            raise AIAuthenticationError(f"OpenAI authentication failed: {str(e)}") from e
        except openai.APITimeoutError as e:
            raise AITimeoutError(f"OpenAI request timed out: {str(e)}") from e
        except openai.RateLimitError as e:
            raise AIRateLimitError(f"OpenAI rate limit exceeded: {str(e)}") from e
        except openai.APIError as e:
            raise AIProviderError(f"OpenAI API error: {str(e)}") from e
        except Exception as e:
            if isinstance(e, AIProviderError):
                raise e
            raise AIOutputParsingError(f"Unexpected parsing error: {str(e)}") from e


class MockAIProvider(AIProvider):
    """Mock AI Provider for unit and integration testing without external API calls."""

    def __init__(self, mock_response: BaseModel | None = None, side_effect: Exception | None = None):
        self.mock_response = mock_response
        self.side_effect = side_effect
        self.last_prompt: str | None = None
        self.last_system_instruction: str | None = None

    def parse_structured_output(
        self,
        prompt: str,
        system_instruction: str,
        schema: type[T],
    ) -> T:
        self.last_prompt = prompt
        self.last_system_instruction = system_instruction

        if self.side_effect:
            raise self.side_effect

        if self.mock_response is not None:
            if isinstance(self.mock_response, schema):
                return self.mock_response
            # If a dict or different model was provided, construct schema
            return schema.model_validate(self.mock_response)

        # Fallback to an empty instance of the schema
        return schema()
