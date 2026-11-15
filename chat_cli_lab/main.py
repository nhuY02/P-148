"""Run from this folder: python main.py --mode offline|live."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from data_source import DataSource
from logic import ChatLab
from providers import JevIntentClient, ProviderError, WriterClient
from storage import FAQStore
from json_data import SessionJournal
from social_faq import SocialFAQ


ROOT = Path(__file__).resolve().parent
ENV_KEYS = {"TYPESAFE_API_KEY", "TYPESAFE_API_URL", "TYPESAFE_MODEL_NAME",
            "OPENAI_API_KEY", "OPENAI_BASE_URL", "MODEL_NAME",
            "P148_FUZZY_MIN_SIMILARITY", "P148_FUZZY_MIN_GAP",
            "P148_JEV_INTENT_MIN_CONFIDENCE",
            "P148_JEV_INTENT_MIN_PROB",
            "INTENT_PROB_MIN",
            "P148_JEV_FAQ_MIN_CONFIDENCE",
            "P148_JEV_VERIFIED_FAQ_MIN_CONFIDENCE",
            "P148_RAG_RELATED_LIMIT", "P148_RECOMMEND_RANGE_FACTOR",
            "P148_RECOMMEND_MAX_RESULTS"}


def load_env_file(path: Path | None) -> None:
    if path is None:
        return
    if not path.is_file():
        raise FileNotFoundError(f"Không thấy env file: {path}")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
            continue
        name, raw = line.split("=", 1)
        name = name.strip()
        if name in ENV_KEYS:
            os.environ.setdefault(name, raw.strip().strip('"').strip("'"))


def show(result: dict, as_json: bool, trace: bool) -> None:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print("\nAI:", result["answer"])
    for name, path in result.get('data_files', {}).items():
        print(f'  Data {name}: {path}')
    for source in result.get("citations", []):
        address = source.get("url") or "nguồn nội bộ Data v4"
        print(f"  [{source['number']}] {source['title']} "
              f"({source.get('evidence_level') or 'chưa rõ cấp nguồn'}): {address}")
    for warning in result.get("warnings", []):
        print("  Chú ý:", warning)
    if trace:
        decision = dict(result.get("decision", {}))
        intent_trace = decision.get('intent_trace') or {}
        jev_trace = decision.get('jev_trace') or {}
        faq_decision = decision.get('faq_decision') or {}
        faq_gate = decision.get('faq_gate') or {}
        faq_validation = decision.get('faq_validation') or {}
        writer_trace = dict(result.get('writer', {'called': False, 'applied': False}))

        def call_label(call: dict) -> str:
            return 'CÓ' if call.get('called') is True else 'KHÔNG'

        def usage_label(call: dict) -> str:
            usage = call.get('usage') or {}
            if not isinstance(usage, dict) or not usage:
                return ''
            input_tokens = usage.get('input_tokens', usage.get('prompt_tokens'))
            output_tokens = usage.get('output_tokens', usage.get('completion_tokens'))
            total_tokens = usage.get('total_tokens')
            values = []
            if input_tokens is not None:
                values.append(f'input={input_tokens}')
            if output_tokens is not None:
                values.append(f'output={output_tokens}')
            if total_tokens is not None:
                values.append(f'total={total_tokens}')
            cost = usage.get('cost_usd', usage.get('cost'))
            if cost is not None:
                label = 'cost_usd' if 'cost_usd' in usage else 'reported_cost'
                values.append(f'{label}={cost}')
            return ', '.join(values)

        selected_key = faq_decision.get('selected_key')
        faq_hit = (decision.get('source') == 'faq_hit' or
                   (selected_key and faq_validation.get('valid') is True))
        faq_reason = faq_decision.get('reason') or faq_gate.get('path') or 'unknown'
        print('  Kiểm tra FAQ/API:')
        if faq_hit:
            print(f'    FAQ cache: HIT (key={selected_key or "selected"}; {faq_reason})')
        else:
            print(f'    FAQ cache: MISS ({faq_reason})')
        intent_detail = intent_trace.get('model') or intent_trace.get('error_code')
        intent_usage = usage_label(intent_trace)
        print('    Jev Intent API:', call_label(intent_trace),
              f'({intent_detail})' if intent_detail else '',
              f'[{intent_usage}]' if intent_usage else '')
        jev_detail = jev_trace.get('reason') or jev_trace.get('error_code')
        print('    Jev API trả lời trực tiếp:', call_label(jev_trace),
              f'({jev_detail})' if jev_detail else '')

        source_context = decision.get('source_context') or {}
        stages = source_context.get('stages') or []
        if stages:
            print(f'    AI API chọn nguồn: CÓ ({len(stages)} lượt)')
            for index, stage in enumerate(stages, 1):
                stage_usage = usage_label({'usage': stage.get('usage')})
                print(f'      lượt {index}: {stage_usage or "không có usage"}')
        elif (decision.get('source_recovery_by_code') or {}).get('reason') == 'explicit_structured_property':
            print('    AI API chọn nguồn: KHÔNG (chọn thuộc tính bằng code)')
        elif decision.get('source') == 'faq_hit':
            print('    AI API chọn nguồn: KHÔNG (trả từ FAQ cache)')
        else:
            print('    AI API chọn nguồn: không có trace lượt gọi')

        verify_trace = writer_trace.get('verification') or {}
        writer_usage = usage_label(writer_trace)
        verify_usage = usage_label(verify_trace)
        print('    Writer API:', call_label(writer_trace),
              f'(áp dụng={writer_trace.get("applied")})',
              f'[{writer_usage}]' if writer_usage else '')
        print('    Verifier API:', call_label(verify_trace),
              f'[{verify_usage}]' if verify_usage else '')
        save_trace = result.get('faq_save') or result.get('session_close')
        if isinstance(save_trace, dict):
            saved = 'CÓ' if save_trace.get('saved') is True else 'KHÔNG'
            print(f'    FAQ ghi vào DB lượt này: {saved} ({save_trace.get("reason", "")})')

        print("  Luồng:", result.get("route"))
        if result.get('presentation'):
            view = result['presentation']
            print('  Trình bày:', json.dumps({k: view[k] for k in
                  ('mode', 'total_models', 'shown_entity_ids')}, ensure_ascii=False))
        print("  Chi tiết:", json.dumps(result.get("units", []), ensure_ascii=False))
        if 'selected_evidence' in decision:
            selected = decision.pop('selected_evidence')
            decision['selected_evidence_summary'] = {'count': len(selected), 'ids': [r['id'] for r in selected]}
        jev_trace = decision.pop("jev_trace", None)
        routing = decision.pop("routing", None)
        if jev_trace is not None:
            print("  Jev gốc:", json.dumps(jev_trace, ensure_ascii=False))
        if routing is not None:
            print("  Định tuyến:", json.dumps(routing, ensure_ascii=False))
        print("  Kế hoạch dùng:", json.dumps(decision, ensure_ascii=False))
        if result.get('evidence_review') is not None:
            print('  AI đánh giá chứng cứ:', json.dumps(result['evidence_review'], ensure_ascii=False))
        if result.get('tool_results') is not None:
            print('  Tool:', json.dumps(result['tool_results'], ensure_ascii=False))
            print('  Thay đổi đầu vào:', json.dumps(result['input_changes'], ensure_ascii=False))
        if result.get('feedback_review') is not None:
            label = ('  AI đọc phản hồi (cùng lượt chọn chứng cứ):'
                     if result['feedback_review'].get('shared_call') else '  AI đọc phản hồi:')
            print(label, json.dumps(result['feedback_review'], ensure_ascii=False))
        writer_trace = dict(result.get('writer', {'called': False}))
        if result.get('presentation', {}).get('mode') == 'catalog_preview' and writer_trace.get('proposal'):
            proposal = writer_trace.pop('proposal')
            writer_trace['proposal_summary'] = {'canonical_question': proposal['canonical_question'],
                                               'answer_part_count': len(proposal['answer_parts'])}
        print("  Model viết:", json.dumps(writer_trace, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="P-148 chat CLI độc lập, Data v4 chỉ đọc")
    parser.add_argument("question", nargs="*", help="Câu hỏi một lượt; để trống để chat nhiều lượt")
    parser.add_argument("--mode", choices=["offline", "live"], default="offline")
    parser.add_argument("--data-root", type=Path, default=ROOT.parent / "data_v4")
    parser.add_argument("--db", type=Path, default=ROOT / "state" / "faq.json",
                        help="File JSON FAQ chính (mặc định state/faq.json)")
    parser.add_argument("--env-file", type=Path, help="File cấu hình; live mặc định đọc .env cạnh main.py")
    parser.add_argument("--json", action="store_true", help="In kết quả JSON")
    parser.add_argument("--trace", action="store_true", help="Hiện nhãn, FAQ, luồng")
    parser.add_argument("--stats", action="store_true", help="Xem số mục FAQ và thoát")
    parser.add_argument("--prune", action="store_true", help="Xóa FAQ quá 30 ngày rồi thoát")
    args = parser.parse_args(argv)
    try:
        env_file = args.env_file
        if env_file is None and args.mode == "live":
            env_file = ROOT / ".env"
        load_env_file(env_file)
        data = DataSource(args.data_root)
        intent_jev = JevIntentClient() if args.mode == "live" else None
        writer = WriterClient() if args.mode == "live" else None
        store = FAQStore(args.db)
        try:
            if args.prune:
                print(f"Đã xóa {store.prune()} FAQ hết hạn.")
                return 0
            if args.stats:
                print(json.dumps(store.stats(), ensure_ascii=False))
                return 0
            # Temporary trial: live requests use AI source selection/writing; tool18 execution stays disabled.
            social_faq = SocialFAQ(ROOT / 'social_faq.json')
            chat = ChatLab(data, store, args.mode, None, writer,
                           tools_enabled=args.mode != 'live', social_faq=social_faq,
                           intent_jev=intent_jev)
            try:
                journal = SessionJournal(args.db.parent / 'sessions', chat._session_view())
            except OSError as exc:
                journal = None
                print('Không tạo được JSON phiên:', type(exc).__name__, file=sys.stderr)
            print(f'Data FAQ JSON: {store.json_path} | Data phiên JSON: {journal.path if journal else "chưa ghi được"}', file=sys.stderr)

            def answer_with_files(message):
                result = chat.answer(message)
                try:
                    if journal is None:
                        raise OSError('session journal unavailable')
                    journal.record('turn', result['session'], message, result)
                    result['data_files'] = {'session': str(journal.path.resolve())}
                except OSError as exc:
                    result.setdefault('warnings', []).append('Không ghi được JSON phiên: ' + type(exc).__name__)
                if (result.get('faq_save', {}).get('saved') or
                        result.get('feedback_review', {}).get('previous_faq_save', {}).get('saved')):
                    if store.export_error:
                        result.setdefault('warnings', []).append('Chưa ghi được FAQ JSON: ' + store.export_error)
                    else:
                        result.setdefault('data_files', {})['faq'] = str(store.json_path)
                return result
            def close_with_files(display=True):
                result = chat.close_session()
                if journal is not None:
                    try:
                        journal.record('close', result['session'], result=result)
                    except OSError as exc:
                        result.setdefault('warnings', []).append('Không ghi được JSON đóng phiên: ' + type(exc).__name__)
                if result['faq_save']['saved']:
                    if store.export_error:
                        result.setdefault('warnings', []).append('Chưa ghi được FAQ JSON: ' + store.export_error)
                    else:
                        result['data_files'] = {'faq': str(store.json_path)}
                    if display:
                        show(result, args.json, args.trace)
                return result
            print(f"P-148 CLI [{args.mode.upper()}] | Data v4: {data.root} | "
                  f"{len(data.vehicles)} xe | FAQ: {store.path}", file=sys.stderr)
            if args.question:
                result = answer_with_files(" ".join(args.question))
                closed = close_with_files(display=False)
                result['session_close'] = closed['faq_save']
                result.setdefault('data_files', {}).update(closed.get('data_files', {}))
                result.setdefault('warnings', []).extend(closed.get('warnings', []))
                show(result, args.json, args.trace)
                return 0
            print("Nhập /help, /stats, /reset, /quit để điều khiển.")
            while True:
                try:
                    message = input("\nBạn: ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    close_with_files()
                    return 0
                if message == "/quit":
                    close_with_files()
                    return 0
                if message == "/help":
                    print("/stats: kích thước FAQ; /reset: xóa ngữ cảnh phiên; /quit: thoát")
                    continue
                if message == "/stats":
                    print(json.dumps(store.stats(), ensure_ascii=False))
                    continue
                if message == "/reset":
                    chat.reset()
                    try:
                        if journal is not None:
                            journal.record('reset', chat._session_view())
                    except OSError as exc:
                        print('Không ghi được JSON reset:', type(exc).__name__)
                    print("Đã xóa ngữ cảnh phiên; FAQ dùng chung vẫn còn.")
                    continue
                if message:
                    try:
                        show(answer_with_files(message), args.json, args.trace)
                    except ProviderError as exc:
                        print(f"Lỗi live: {exc}. Chưa dùng/lưu FAQ cho lượt này.")
                        if journal is not None:
                            try:
                                journal.record('error', chat._session_view(), message,
                                               {'route': 'provider_error'})
                            except OSError:
                                print('Không ghi được JSON cho lượt lỗi.')
        finally:
            store.close()
    except (FileNotFoundError, ProviderError, ValueError) as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

