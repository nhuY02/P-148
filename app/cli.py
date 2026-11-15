"""Interactive diagnostics for native tool calling and the legacy runtime."""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from uuid import uuid4

from app.answer_format import format_response


class TurnTrace(logging.Handler):
    """Capture safe runtime logs without prompts, tool arguments or credentials."""

    def __init__(self):
        super().__init__(logging.INFO)
        self.events: list[str] = []
        self.failures: list[str] = []

    def emit(self, record):
        text = record.getMessage()
        if text.startswith(("native_verification_failed", "native_agent_failed", "native_client_close_failed")):
            self.failures.append(text)
        if text.startswith("native_"):
            self.events.append(text)


def _diagnostics(result, state, runtime, trace, debug):
    details = [
        f"runtime={state.get('runtime', runtime)}",
        f"stop={result.get('stop_reason', 'legacy_complete')}",
        f"verify={result.get('verifier_pass', 'unknown')}",
        f"model_calls={result.get('model_call_count', 0)}",
        f"tool_steps={result.get('tool_steps', 0)}",
        f"repair={result.get('retry_count', 0)}",
        f"latency={result.get('latency_ms', '?')} ms",
    ]
    print("         [" + " | ".join(details) + "]")
    print("         tools_successful=" + (" → ".join(result.get("used_tools", [])) or "none"))
    if result.get("faq_id"):
        print(f"         path=faq | faq_id={result['faq_id']}")
    if runtime == "legacy":
        print(f"         [legacy: path={result.get('path')} | intent={result.get('intent')} | mask={result.get('mask')}]")
    if result.get("clarify"):
        print("         Đang chờ hỏi rõ hoặc xác nhận; chưa coi là tác vụ hoàn tất.")
    if result.get("needs_handoff"):
        print("         Đã có yêu cầu chuyển nhân viên trong phiên thử.")
    for event in trace.events if debug else trace.failures:
        print("         [trace] " + event)
    if debug:
        print(f"         model={result.get('model', '?')} | tokens_in={result.get('input_tokens')} "
              f"| tokens_out={result.get('output_tokens')} | cost_usd={result.get('cost_usd')}")
        print(f"         sources={len(result.get('sources', []))} | model_calls_total={state.get('total_model_calls', 0)}")


async def _chat_loop(args, process, cfg):
    runtime = "legacy" if args.offline else args.runtime or cfg.agent_runtime
    session_id = str(uuid4())
    state = {"runtime": runtime}
    trace = TurnTrace()
    loggers = [logging.getLogger("app.agent.tool_calling.runtime"),
               logging.getLogger("app.agent.tool_calling.tool_executor")]
    previous_levels = [logger.level for logger in loggers]
    for logger in loggers:
        logger.addHandler(trace)
        logger.setLevel(logging.INFO)
    print("Chatbot tư vấn xe máy điện — nhập câu hỏi rồi nhấn Enter.")
    print("Lệnh: /reset tạo phiên mới, /status xem phiên, /help trợ giúp, /quit thoát.")
    print(f"Runtime: {runtime} | model: {cfg.executor_model} | debug: {'on' if args.debug else 'off'}")
    print("Offline: không gọi provider; thử luồng legacy." if args.offline else
          "Dùng provider cấu hình trong .env. Dữ liệu phiên chỉ giữ trong bộ nhớ CLI.")
    if runtime == "native":
        print("LLM tự chọn tool. tools_successful liệt kê tool đã trả kết quả thành công; stop cho biết lý do kết thúc.")
    try:
        while True:
            try:
                message = input("Bạn > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nĐã thoát CLI.")
                return 0
            if not message:
                continue
            command = message.casefold()
            if command in {"/quit", "/exit"}:
                print("Đã thoát CLI.")
                return 0
            if command == "/reset":
                session_id, state = str(uuid4()), {"runtime": runtime}
                trace.events.clear()
                trace.failures.clear()
                print(f"Đã tạo phiên mới; runtime={runtime}; bộ nhớ hội thoại được xóa.")
                continue
            if command == "/status":
                print(f"session={session_id} | runtime={state.get('runtime', runtime)} "
                      f"| turns={len(state.get('history', [])) // 2} "
                      f"| model_calls_total={state.get('total_model_calls', 0)}")
                continue
            if command == "/help":
                print("/reset xóa lịch sử và ngân sách phiên; /status xem runtime và số lượt; /quit thoát.")
                print("--runtime native|legacy chọn luồng; --debug hiện trace tool/verifier; --offline chỉ chạy legacy.")
                continue
            if command.startswith("/"):
                print("Lệnh không hợp lệ; nhập /help để xem hướng dẫn.")
                continue
            trace.events.clear()
            trace.failures.clear()
            try:
                result, new_state = await process(session_id, message, state)
                state = new_state
            except KeyboardInterrupt:
                print("\nĐã dừng lượt gọi và thoát CLI.")
                return 0
            except Exception as exc:
                print(f"Chatbot > Lượt này gặp lỗi ({type(exc).__name__}). Bạn có thể thử lại.")
                continue
            result, state = format_response(result, state)
            print(f"Chatbot > {result['reply']}")
            for action in result.get("suggested_actions", []):
                if action.get("action_type") == "open_url":
                    print(f"         {action['label']}: {action['href']}")
                elif action.get("action_type") == "send_message":
                    print(f"         {action['label']} — nhập: {action['prompt']}")
            _diagnostics(result, state, runtime, trace, args.debug)
    finally:
        for logger, level in zip(loggers, previous_levels, strict=True):
            logger.removeHandler(trace)
            logger.setLevel(level)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Thử hội thoại và chẩn đoán tool calling trong terminal.")
    parser.add_argument("--runtime", choices=("native", "legacy"), help="Mặc định lấy AGENT_RUNTIME từ .env.")
    parser.add_argument("--debug", action="store_true", help="Hiện trace tool, verifier và thống kê model.")
    parser.add_argument("--offline", action="store_true", help="Không gọi provider; chỉ thử runtime legacy.")
    args = parser.parse_args(argv)
    if args.offline and args.runtime == "native":
        parser.error("--offline không hỗ trợ native vì native cần LLM chọn tool. Dùng --runtime legacy --offline.")

    from app.config import get_settings

    cfg = get_settings()
    previous_keys = cfg.openai_api_key, cfg.typesafe_api_key
    original_classifier = None
    graph = None
    quota_token, quota_engine = None, None
    try:
        if args.offline:
            # Empty env vars can fall through to .env; clear process settings.
            cfg.openai_api_key, cfg.typesafe_api_key = "", ""
        import app.graph as graph

        if args.offline:
            from app.nlu.classifier import UnavailableIntentClassifier

            original_classifier = graph.CLASSIFIER
            graph.CLASSIFIER = UnavailableIntentClassifier()
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if not args.offline and (args.runtime or cfg.agent_runtime) == "native" and cfg.native_window_quota_enabled:
            from app.agent.tool_calling.quota import cli_controller, quota_context

            controller, quota_engine = cli_controller()
            quota_token = quota_context.set(controller)
        return asyncio.run(_chat_loop(args, graph.process, cfg))
    except ImportError as exc:
        print(f"Thiếu dependency: {exc}. Cài requirements.txt rồi thử lại.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nĐã thoát CLI.")
        return 0
    finally:
        if quota_token is not None:
            quota_context.reset(quota_token)
        if quota_engine is not None:
            quota_engine.dispose()
        if original_classifier is not None and graph is not None:
            graph.CLASSIFIER = original_classifier
        if args.offline:
            cfg.openai_api_key, cfg.typesafe_api_key = previous_keys


if __name__ == "__main__":
    raise SystemExit(main())
