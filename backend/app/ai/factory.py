from .compatible_provider import CompatibleProvider
from .openai_provider import OpenAIProvider

def build_provider(s):
    if s.ai_provider == "gemini":
        return CompatibleProvider(
            "Gemini", "https://generativelanguage.googleapis.com/v1beta/openai/",
            s.gemini_api_key.get_secret_value(), s.gemini_model)
    if s.ai_provider == "ollama":
        return CompatibleProvider("Ollama", "http://127.0.0.1:11434/v1", "ollama",
                                  s.ollama_model, timeout=120)
    return OpenAIProvider(s.openai_api_key.get_secret_value(), s.openai_model)
