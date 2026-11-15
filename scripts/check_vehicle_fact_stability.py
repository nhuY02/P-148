"""Opt-in repeated live fact checks; synthetic conversations, no database writes."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
from dataclasses import dataclass, field
import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = "sqlite://"

from app.agent.tool_calling.runtime import run_turn
from app.agent.tool_calling.model_client import ModelClient
from app.config import get_settings
from app.nlu.schema import ConversationState

@dataclass(frozen=True)
class Case:
    name: str
    message: str
    expected: tuple[str, ...]
    history: tuple = ()
    models: tuple = ()
    memory: dict = field(default_factory=dict)
    forbidden: tuple = ()
    fault: str | None = None


EVO_HISTORY = ({"role": "user", "content": "Giá và tầm chạy Evo?"},
               {"role": "assistant", "content": "Evo bản một pin, giá tham khảo 24.100.000 đồng, tầm chạy công bố 83 km."})
AMIO_HISTORY = ({"role": "user", "content": "Giá Amio?"},
                {"role": "assistant", "content": "Giá tham khảo Amio mua kèm pin là 11.600.000 đồng."})
CASES = [
    Case("evo_price_range", "VinFast Evo giá bao nhiêu và đi được bao xa?", ("24,100,000 VND", "83 km")),
    Case("evo_colloquial", "Evo bán nhiêu, chạy được mấy cây?", ("24,100,000 VND", "83 km")),
    Case("amio_price", "Giá VinFast Amio là bao nhiêu?", ("11,600,000 VND",)),
    Case("battery_followup", "Còn pin của nó, sạc bao lâu?", ("1.5 kWh", "4.5 giờ"), EVO_HISTORY, ("Evo",)),
    Case("two_batteries", "Kyo hai pin đi được bao xa và dung lượng pin bao nhiêu?", ("160 km", "3 kWh")),
    Case("missing_accents", "Vinfast Evo gia bao nhieu va di duoc bao xa?", ("24,100,000 VND", "83 km")),
    Case("short_reference", "Xe đó pin bao nhiêu kWh, sạc mấy tiếng?", ("1.5 kWh", "4.5 giờ"), EVO_HISTORY, ("Evo",)),
    Case("switch_to_amio", "Còn Amio giá bao nhiêu?", ("11,600,000 VND",), EVO_HISTORY, ("Evo",),
         {"fact_context":{"model":"Evo","configuration":"one_battery","price_basis":"with_battery"}}, ("24,100,000 VND",)),
    Case("switch_to_evo", "Chị đổi sang Evo nhé, giá và tầm chạy sao?", ("24,100,000 VND","83 km"), AMIO_HISTORY, ("Amio",),
         forbidden=("11,600,000 VND",)),
    Case("switch_configuration", "Evo bản hai pin tầm chạy và dung lượng pin bao nhiêu?", ("165 km","3 kWh"), EVO_HISTORY, ("Evo",),
         {"fact_context":{"model":"Evo","configuration":"one_battery","price_basis":"with_battery"}}, ("83 km",)),
    Case("connection_recovery", "VinFast Evo giá bao nhiêu và đi được bao xa?", ("24,100,000 VND","83 km"), fault="connection"),
    Case("timeout_recovery", "Giá VinFast Amio là bao nhiêu?", ("11,600,000 VND",), fault="timeout"),
]


class TransientOnce:
    """Inject one local transport failure before the real, billable provider call."""
    def __init__(self, client, kind):
        self.client, self.kind, self.failed = client, kind, False

    async def complete(self, *args, **kwargs):
        if not self.failed:
            self.failed = True
            if self.kind == "timeout":
                raise TimeoutError("synthetic timeout")
            raise httpx.ConnectError("synthetic connection failure")
        return await self.client.complete(*args, **kwargs)

    async def close(self):
        await self.client.close()


async def evaluate(repeat, output=None):
    cfg = get_settings()
    if not cfg.openai_api_key:
        print("No provider credential configured")
        return 2
    # Exercise semantic understanding instead of exact FAQ aliases, in this process only.
    cfg.native_faq_enabled = False
    semaphore = asyncio.Semaphore(3)
    answers = {}
    records = []
    async def check(case, iteration):
        old = ConversationState(session_id=f"fact-stability-{case.name}-{iteration}", history=list(case.history),
                                last_models=list(case.models), native_memory=case.memory)
        async with semaphore:
            client = TransientOnce(ModelClient(cfg), case.fault) if case.fault else None
            try:
                result, _ = await run_turn(old, case.message, client=client)
            finally:
                if client is not None:
                    await client.close()
        reply = result.get("answer_text", result["reply"])
        passed = (result["stop_reason"] == "vehicle_facts" and result["verifier_pass"]
                  and bool(result["sources"]) and all(call["stage"] == "scope" for call in result["llm_calls"])
                  and all(value in reply for value in case.expected) and not any(value in reply for value in case.forbidden)
                  and (not case.fault or result.get("transport_retry_count", 0) >= 1))
        fingerprint = hashlib.sha256(reply.encode()).hexdigest()[:12]
        answers.setdefault(case.name, set()).add(fingerprint)
        record = {"case": case.name, "iteration": iteration, "passed": passed,
            "stop_reason": result["stop_reason"], "model_calls": result["model_calls"],
            "transport_retries": result.get("transport_retry_count", 0), "answer_fingerprint": fingerprint}
        records.append(record)
        print(json.dumps(record), flush=True)
        return passed
    checks = await asyncio.gather(*(check(case, i + 1) for i in range(repeat) for case in CASES))
    stable = all(len(values) == 1 for values in answers.values())
    summary = {"passed": sum(checks), "total": len(checks), "same_answers_per_case": stable,
               "distinct_answers": {key: len(value) for key, value in answers.items()}}
    print(json.dumps(summary))
    if output:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"summary":summary,"checks":records},indent=2)+"\n",encoding="utf-8")
    return 0 if all(checks) and stable else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--repeat", type=int, default=10, choices=range(1, 21))
    parser.add_argument("--output", help="Save a sanitized JSON summary and per-case fingerprints")
    args = parser.parse_args()
    if not args.live:
        parser.error("Pass --live to enable billable provider requests")
    sys.exit(asyncio.run(evaluate(args.repeat, args.output)))
