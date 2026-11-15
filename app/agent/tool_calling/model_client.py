"""Provider adapter: preserve native call IDs and report every request's usage."""
from openai import AsyncOpenAI
from .scope import ScopeDecision
from app.observability import traced


class ModelClient:
    def __init__(self, settings):
        self.settings = settings
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key, base_url=settings.openai_base_url or None,
            max_retries=0, timeout=settings.llm_timeout_seconds,
        )

    @traced("advisor.model", kind="generation", model_setting="executor_model")
    async def complete(self, messages, tools, *, timeout, allow_tools=True, scope=False):
        scope_schema = ScopeDecision.model_json_schema()
        # Provider strict schemas require nullable optional fields to be required.
        scope_schema["required"] = list(scope_schema["properties"])
        for field in scope_schema["properties"].values():
            field.pop("default", None)
        options = ({"response_format": {"type": "json_schema", "json_schema": {
            "name": "advisor_scope", "strict": True, "schema": scope_schema,
        }}} if scope else {"tools": tools,
            "tool_choice": "auto" if allow_tools else "none", "parallel_tool_calls": False})
        response = await self.client.chat.completions.create(
            model=self.settings.executor_model, messages=messages, **options,
            max_completion_tokens=self.settings.llm_max_output_tokens,
            timeout=timeout,
        )
        if not response.choices:
            raise ValueError("incomplete_model_response:empty_choices")
        if response.choices[0].finish_reason not in {"stop", "tool_calls"}:
            reason = response.choices[0].finish_reason
            raise ValueError("incomplete_model_response:" + (reason if reason in {"length", "content_filter"} else "unknown"))
        raw = response.choices[0].message
        result = {"role": "assistant", "content": raw.content}
        if raw.tool_calls:
            result["tool_calls"] = [call.model_dump(exclude_none=True) for call in raw.tool_calls]
        usage = response.usage
        return result, {
            "input_tokens": getattr(usage, "prompt_tokens", None),
            "output_tokens": getattr(usage, "completion_tokens", None),
        }

    async def close(self):
        await self.client.close()
