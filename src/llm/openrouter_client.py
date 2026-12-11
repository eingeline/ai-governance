import os
from openai import OpenAI, APIError, APITimeoutError, AuthenticationError, RateLimitError
class ProviderError(Exception):
    def __init__(self, message, usage=None, finish_reason=None):
        super().__init__(message)
        self.usage = usage or {}
        self.finish_reason = finish_reason

def generate(system, user):
    key, model = os.getenv("OPENROUTER_API_KEY"), os.getenv("OPENROUTER_MODEL")
    if not key or not model: raise ProviderError("Set OPENROUTER_API_KEY and OPENROUTER_MODEL in .env")
    client = OpenAI(api_key=key, base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"), timeout=float(os.getenv("LLM_TIMEOUT_SECONDS", "60")), max_retries=0)
    try:
        response = client.chat.completions.create(model=model, messages=[{"role":"system", "content":system}, {"role":"user", "content":user}], temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")), max_tokens=int(os.getenv("LLM_MAX_TOKENS", "2048")))
        usage = response.usage.model_dump() if response.usage else {}
        choice = response.choices[0] if response.choices else None
        finish_reason = choice.finish_reason if choice else None
        content = choice.message.content if choice else None
        if not content: raise ProviderError("Provider returned an empty response", usage, finish_reason)
        usage["finish_reason"] = finish_reason
        return content, usage
    except RateLimitError: raise ProviderError("Provider rate limit reached; try later") from None
    except AuthenticationError: raise ProviderError("Provider authentication failed; check configuration") from None
    except APITimeoutError: raise ProviderError("Provider request timed out") from None
    except APIError: raise ProviderError("Provider request failed; check model and provider availability") from None
