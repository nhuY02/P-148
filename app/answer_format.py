"""Plain-text presentation shared by chat transports and CLI."""
import re


def format_answer(text: str) -> str:
    text = re.sub(r"(?m)^(\s*)\*\s+", r"\1- ", text)
    return text.replace("*", "")


def format_response(metrics, state):
    for key in ("reply", "answer_text"):
        if isinstance(metrics.get(key), str):
            metrics[key] = format_answer(metrics[key])
    if state.get("history") and state["history"][-1].get("role") == "assistant":
        state["history"][-1]["content"] = format_answer(state["history"][-1]["content"])
    return metrics, state
