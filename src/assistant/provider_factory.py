from rule_provider import RuleProvider
from openai_provider import OpenAIProvider
from ollama_provider import OllamaProvider


def get_provider(
    provider_name: str
):

    name = provider_name.lower().strip()

    if name == "rule":
        return RuleProvider()

    if name == "openai":
        return OpenAIProvider()

    if name == "ollama":
        return OllamaProvider()

    raise ValueError(
        "Provider must be one of: "
        "rule, openai, ollama"
    )