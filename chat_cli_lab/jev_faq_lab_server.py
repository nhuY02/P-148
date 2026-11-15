"""Local-only browser bridge for inspecting the current Jev/FAQ chat flow."""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile

from data_source import DataSource
from logic import ChatLab, render
from main import load_env_file
from parse import parse_message
from providers import JevIntentClient, ProviderError, WriterClient
from social_faq import SocialFAQ
from storage import FAQStore


ROOT = Path(__file__).resolve().parent
HTML = ROOT / "jev_faq_lab.html"
DATA = ROOT.parent / "data_v4"
FAQ = ROOT / "state" / "faq.json"


class Runtime:
    def __init__(self) -> None:
        env_file = ROOT / ".env"
        if env_file.is_file():
            load_env_file(env_file)
        self.chat_lab: ChatLab | None = None
        self.full_chat_lab: ChatLab | None = None
        self.store: FAQStore | None = None
        self.scratch: tempfile.TemporaryDirectory | None = None

    def jev(self, question: str) -> dict:
        response = JevIntentClient().classify(question, {})
        decision = response["decision"]
        return {
            "mode": "jev_only",
            "intent": decision["intent"],
            "intent_probability": decision["intent_probability"],
            "api_confidence": decision["api_confidence"],
            "accepted": decision["accepted"],
            "threshold": decision["threshold"],
            "top3": sorted(decision["probabilities"].items(),
                           key=lambda item: item[1], reverse=True)[:3],
            "usage": response["trace"].get("usage", {}),
            "note": "Jev riêng dùng context rỗng; không tra FAQ hay gọi AI viết.",
        }

    def _chat(self) -> ChatLab:
        if self.chat_lab is None:
            # The real FAQ is only read. All hits/updates occur in this scratch copy.
            self.scratch = tempfile.TemporaryDirectory(
                prefix="jev_faq_lab_", dir=ROOT / "state")
            scratch_faq = Path(self.scratch.name) / "faq.json"
            shutil.copyfile(FAQ, scratch_faq)
            self.store = FAQStore(scratch_faq)
            self.chat_lab = ChatLab(
                DataSource(DATA), self.store, "live", None, object(),
                tools_enabled=False, social_faq=SocialFAQ(ROOT / "social_faq.json"),
                intent_jev=JevIntentClient())
        return self.chat_lab

    def boundary(self, question: str, require_jev: bool) -> dict:
        # Run the real FAQ/Jev boundary only. The dummy writer has no AI methods,
        # so this endpoint cannot send catalog/RAG records to an external model.
        chat = self._chat()
        slots = parse_message(question, chat.data)
        decision = chat._classify_turn(question, slots, require_jev=require_jev)
        source = decision["source"]
        answer = None
        citations = []
        faq_key = None
        if source == "faq_hit":
            hit = decision["_faq_hit"]
            answer, citations = render(hit.items)
            faq_key = hit.row["canonical_key"]
        elif source == "social_faq_hit":
            answer = decision["social_entry"]["answer"]
            faq_key = decision["social_entry"]["key"]
        intent_decision = decision.get("intent_decision")
        route = ("jev_classified" if source == "unresolved" and
                 intent_decision and intent_decision.get("accepted") else source)
        next_step = (
            "FAQ đã trả đáp án có nguồn." if answer else
            "Jev chưa xác định intent đủ chắc; luồng chat sẽ hỏi lại." if source == "intent_clarify" else
            "Jev/FAQ đã kiểm; AI chọn nguồn và viết đáp án chưa chạy trong trang này."
        )
        return {
            "mode": "faq_jev_boundary",
            "answer": answer,
            "route": route,
            "decision_source": source,
            "citations": citations,
            "faq_key": faq_key,
            "faq_path": (decision.get("faq_gate") or {}).get("path"),
            "jev": intent_decision,
            "jev_called": (decision.get("intent_trace") or {}).get("called", False),
            "next_step": next_step,
        }

    def full_without_faq(self, question: str, *, with_faq: bool = False) -> dict:
        # Both full modes share a scratch FAQ; only the requested mode reads it.
        self._chat()
        if self.full_chat_lab is None:
            self.full_chat_lab = ChatLab(
                DataSource(DATA), self.store, "live", None, WriterClient(),
                tools_enabled=True, social_faq=SocialFAQ(ROOT / "social_faq.json"),
                intent_jev=JevIntentClient())
        result = self.full_chat_lab.answer(question, require_jev=True,
                                           faq_after_jev=with_faq)
        decision = result.get("decision") or {}
        intent = decision.get("intent_decision") or {}
        selection = decision.get("source_selection") or {}
        writer = result.get("writer") or {"called": False, "applied": False}
        source_context = decision.get("source_context") or {}
        source_stages = source_context.get("stages") or []
        source_recovery = decision.get("source_recovery") or {}
        return {
            "mode": ("jev_verified_faq_then_answer" if with_faq
                     else "jev_to_answer_without_faq"),
            "answer": result.get("answer", ""),
            "citations": result.get("citations", []),
            "source_details": result.get("source_details", []),
            "route": result.get("route"),
            "intent": {key: intent.get(key) for key in (
                "intent", "intent_probability", "api_confidence", "accepted", "threshold")},
            "jev_called": (decision.get("intent_trace") or {}).get("called", False),
            "faq_path": (decision.get("faq_gate") or {}).get("path",
                           "not_reached_after_jev" if with_faq
                           else "skipped_by_upstream_jev_priority"),
            "source_status": selection.get("status"),
            "source_relevance": decision.get("source_relevance"),
            "source_recovery_by_code": decision.get("source_recovery_by_code"),
            "feature_coverage": decision.get("feature_coverage"),
            "selected_source_ids": selection.get("selected_ids", []),
            "source_context": {
                "planner_calls": len(source_stages),
                "stages": [{key: stage.get(key) for key in (
                    "stage", "reason", "records", "index_records", "characters", "usage",
                    "invalid_read_request", "discarded_read_count")}
                    for stage in source_stages],
                "stop_reason": source_context.get("stop_reason"),
                "repair_calls": len(source_recovery.get("usage") or []),
            },
            "source_error": decision.get("source_error"),
            "writer": {key: writer.get(key) for key in (
                "called", "applied", "acceptance", "reason")},
            "faq_save": result.get("faq_save"),
        }

    def reset(self) -> None:
        self.chat_lab = None
        self.full_chat_lab = None
        if self.store is not None:
            self.store.db.close()
            self.store = None
        if self.scratch is not None:
            self.scratch.cleanup()
            self.scratch = None


def make_handler(runtime: Runtime):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:
            # Never print user questions or responses in the terminal.
            return

        def send_payload(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/":
                body = HTML.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/api/health":
                self.send_payload(200, {
                    "jev_ready": bool(os.getenv("TYPESAFE_API_KEY")),
                    "ai_writer_enabled": bool(os.getenv("OPENAI_API_KEY")),
                })
            else:
                self.send_payload(404, {"error": "Không có đường dẫn này."})

        def do_POST(self) -> None:
            if self.path not in {"/api/jev", "/api/boundary", "/api/full",
                                 "/api/full-with-faq", "/api/reset"}:
                self.send_payload(404, {"error": "Không có đường dẫn này."})
                return
            try:
                origin = self.headers.get("Origin")
                if origin and origin != f"http://127.0.0.1:{self.server.server_port}":
                    self.send_payload(403, {"error": "Chỉ nhận yêu cầu từ trang localhost này."})
                    return
                if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/json":
                    raise ValueError("Yêu cầu phải dùng application/json.")
                size = int(self.headers.get("Content-Length", "0"))
                if size < 0 or size > 8192:
                    raise ValueError("Dữ liệu gửi lên quá lớn.")
                request = json.loads(self.rfile.read(size) or b"{}")
                if not isinstance(request, dict):
                    raise ValueError("Dữ liệu phải là object JSON.")
                if self.path == "/api/reset":
                    runtime.reset()
                    self.send_payload(200, {"reset": True})
                    return
                question = request.get("question")
                if not isinstance(question, str) or not question.strip() or len(question) > 1000:
                    raise ValueError("Nhập câu hỏi từ 1 đến 1.000 ký tự.")
                require_jev = request.get("require_jev", False)
                if type(require_jev) is not bool:
                    raise ValueError("require_jev phải là true hoặc false.")
                if self.path == "/api/jev":
                    self.send_payload(200, runtime.jev(question))
                elif self.path == "/api/boundary":
                    self.send_payload(200, runtime.boundary(question, require_jev))
                elif self.path == "/api/full-with-faq":
                    self.send_payload(200, runtime.full_without_faq(question, with_faq=True))
                else:
                    self.send_payload(200, runtime.full_without_faq(question))
            except (ValueError, UnicodeDecodeError) as exc:
                self.send_payload(400, {"error": str(exc)})
            except (ProviderError, OSError, FileNotFoundError) as exc:
                self.send_payload(502, {
                    "error": f"{type(exc).__name__}: {str(exc)}"})
            except Exception as exc:
                self.send_payload(500, {
                    "error": f"Lỗi nội bộ: {type(exc).__name__}"})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Jev/FAQ test page")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port phải từ 1 đến 65535")
    runtime = Runtime()
    server = HTTPServer(("127.0.0.1", args.port), make_handler(runtime))
    print(f"Mở http://127.0.0.1:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        runtime.reset()


if __name__ == "__main__":
    main()
