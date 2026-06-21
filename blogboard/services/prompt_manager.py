"""
Prompt Manager.

The original project optionally fetched prompts from Opik (a prompt
management platform) and fell back to local prompt strings if Opik wasn't
configured. Since this build only depends on Groq, Opik has been removed
entirely — prompts are always formatted locally. The class/method names
are kept identical so the agent code doesn't need to change.
"""


class PromptManager:
    def get_prompt(self, prompt_name: str, fallback_prompt: str, **kwargs) -> str:
        """Formats and returns the local fallback prompt with the given kwargs."""
        return fallback_prompt.format(**kwargs)


prompt_manager = PromptManager()
