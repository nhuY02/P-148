#!/usr/bin/env python3
"""Regenerate the Vietnamese Data v4 RAG corpus from canonical local evidence.

No network, embedding provider, or external vector database is used.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data_v4"
DOCS = DATA / "rag" / "documents"
CHUNKS = DATA / "rag" / "processed" / "rag_chunks.jsonl"
RAW_SOURCE = "raw_docx_vinfast_ai_2026_10_03"


def fact(value: Any) -> Any:
    return value.get("value") if isinstance(value, dict) and "value" in value else value


def status_vi(value: Any) -> str:
    labels = {
        "supported": "supported (đã xác nhận có)",
        "not_supported": "not_supported (đã xác nhận không hỗ trợ)",
        "optional": "optional (tùy chọn)",
        "unknown": "unknown (chưa xác minh; không được hiểu là không có)",
        "config_specific": "config_specific (phụ thuộc cấu hình)",
    }
    if isinstance(value, dict):
        value = value.get("status", "unknown")
    return labels.get(value, f"{value}")


def fmt(value: Any, suffix: str = "") -> str:
    value = fact(value)
    if value is None:
        return "unknown (chưa xác minh)"
    if isinstance(value, bool):
        return "true" if value else "false"
    return f"{value:g}{suffix}" if isinstance(value, float) else f"{value}{suffix}"


COMMON: dict[str, dict[str, Any]] = {
    "warranty": {
        "title": "Bảo hành",
        "topic": "warranty",
        "sources": ["vinfast_warranty_lfp_2025_08_15"],
        "dynamic": True,
        "effective_from": "2025-08-15",
        "body": """## THÔNG TIN NGUỒN

Policy `warranty_lfp_2025_08_15` áp dụng cho xe pin LFP xuất hóa đơn từ 2025-08-15: thời hạn tham chiếu là 6 năm cho xe và 8 năm cho pin, không giới hạn số km, kèm điều kiện và ngoại lệ trong sổ bảo hành chính thức.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Phải kiểm tra ngày xuất hóa đơn, đúng mẫu xe và sổ bảo hành hiện hành trước khi kết luận một trường hợp cụ thể được bảo hành. Không biến thời hạn chung thành cam kết chấp nhận hồ sơ.""",
    },
    "battery_rental": {
        "title": "Thuê pin",
        "topic": "battery_rental",
        "sources": ["project_clarifications_2026_10_03", "vinfast_battery_service"],
        "requires": {"battery_rental_supported": True},
        "dynamic": True,
        "effective_from": "2026-03-01",
        "body": """## THÔNG TIN NGUỒN

Policy `battery_rental_2026` chỉ áp dụng khi structured capability của xe là `battery_rental_supported=true`. Mức phí canonical hiện tại là 175.000 VNĐ/tháng cho 1 pin và 300.000 VNĐ/tháng cho 2 pin. Giá mua xe và phí thuê pin hàng tháng là hai khoản khác nhau.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Trước khi báo phí phải kiểm tra đúng mẫu xe, số pin và thời gian hiệu lực của policy. Không áp dụng policy thuê pin cho xe có capability `false` hoặc `unknown`.""",
    },
    "battery_swap": {
        "title": "Đổi pin",
        "topic": "battery_swap",
        "sources": [RAW_SOURCE, "vinfast_battery_service"],
        "requires": {"battery_swap_supported": True},
        "dynamic": True,
        "effective_from": "2026-02-10",
        "effective_to": "2028-06-30",
        "body": """## THÔNG TIN NGUỒN

Dịch vụ đổi pin chỉ áp dụng cho mẫu/cấu hình có structured capability `battery_swap_supported=true`. Pin tháo rời chỉ mô tả cách lắp đặt; thuộc tính đó không tự chứng minh xe tương thích tủ đổi pin hay đang đủ điều kiện chương trình.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Kiểm tra đúng vehicle_id, capability và policy hiện hành trước khi hướng dẫn đổi pin. Không suy diễn `main_battery_removable=true` thành `battery_swap_supported=true`.""",
    },
    "charging_guidance": {
        "title": "Hướng dẫn sạc",
        "topic": "charging_guidance",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Sạc tiêu chuẩn, sạc nhanh DC và đổi pin là ba capability riêng. Việc một xe hỗ trợ đổi pin không có nghĩa xe đó có cổng sạc nhanh DC. Raw evidence lặp lại yêu cầu dùng bộ sạc phù hợp và khu vực sạc khô ráo, thoáng mát.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Làm theo hướng dẫn riêng của mẫu xe và bộ sạc đi kèm. Không dùng thông số sạc của một mẫu cho mẫu khác; không để bộ sạc hoạt động trong khoang kín dễ tích nhiệt.""",
    },
    "legal_usage": {
        "title": "Điều kiện sử dụng hợp pháp",
        "topic": "legal_usage",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Yêu cầu giấy phép lái xe được lưu theo từng vehicle_id trong structured data; hồ sơ dự án không coi mọi mẫu xe có cùng yêu cầu. Đăng ký xe và yêu cầu đối với người lái phải được kiểm tra theo quy định hiện hành.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Không dùng RAG để thay thế tư vấn pháp lý cập nhật. Khi câu hỏi phụ thuộc tuổi, công suất hoặc loại xe, cần tra đúng structured field và quy định hiện hành.""",
    },
    "maintenance": {
        "title": "Bảo dưỡng",
        "topic": "maintenance",
        "sources": [RAW_SOURCE, "vinfast_motorbike_maintenance"],
        "body": """## THÔNG TIN NGUỒN

Policy tham chiếu `maintenance_motorbike_standard` nêu mốc đầu tiên 1.000 km hoặc 1 tháng; các mốc tiếp theo mỗi 5.000 km hoặc 6 tháng. Hướng dẫn riêng của mẫu xe hoặc trung tâm dịch vụ được ưu tiên khi có khác biệt.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Theo dõi phanh, lốp, đèn, hệ thống treo, cổng sạc và kết nối pin ở các kỳ bảo dưỡng. Không coi checklist chung là chẩn đoán hoặc ủy quyền sửa chữa.""",
    },
    "service": {
        "title": "Dịch vụ kỹ thuật",
        "topic": "service",
        "sources": ["vinfast_motorbike_maintenance"],
        "body": """## THÔNG TIN NGUỒN

Công việc có ảnh hưởng bảo hành cần đi qua kênh dịch vụ chính thức. Corpus không cấp quyền cho trợ lý chẩn đoán chắc chắn hoặc hướng dẫn tháo sửa hệ thống điện áp cao.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Khi có dấu hiệu điện bất thường, hỏng vỏ pin, mất phanh hoặc lỗi không xác định, dừng sử dụng và liên hệ điểm dịch vụ được ủy quyền.""",
    },
    "battery_safety": {
        "title": "An toàn pin",
        "topic": "battery_safety",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Raw evidence mô tả cơ chế BMS có thể bảo vệ khi quá nhiệt, quá tải hoặc ngắn mạch ở các mẫu phù hợp, đồng thời ghi nhận pin vẫn có thể phồng, nứt, biến dạng hoặc chập cháy khi chịu nhiệt cao, va đập, dị vật dẫn điện, thiết bị sạc không tương thích hoặc bảo quản sai. Đây là cơ chế giảm rủi ro, không phải bằng chứng “chống cháy 100%”.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Không tự mở vỏ pin, đấu nối phụ kiện ngoài thiết kế hoặc tiếp tục dùng pin có biến dạng, nứt, mùi hay hành vi điện bất thường. Dùng đúng bộ sạc, tránh nguồn nhiệt và nhờ dịch vụ được ủy quyền kiểm tra.

## GIỚI HẠN KẾT LUẬN

Không xếp hạng mẫu xe là “chống cháy” chỉ từ chemistry, IP rating hoặc BMS. Muốn nói một cơ chế cụ thể phải có evidence đúng vehicle_id/cấu hình.""",
    },
    "charging_safety": {
        "title": "An toàn khi sạc",
        "topic": "charging_safety",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Raw evidence lặp lại các điều kiện sạc: khu vực khô ráo, thoáng mát, tránh ánh nắng trực tiếp, nguồn nhiệt, nước/ẩm và vật liệu dễ cháy; dùng nguồn điện và bộ sạc phù hợp. Nhiều đoạn nêu vùng nhiệt độ tối ưu 10°C–35°C và không sạc khi pin từ khoảng 45°C trở lên; ngưỡng tự ngắt cụ thể thay đổi theo mẫu nên không được dùng chéo.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Sau khi xe vừa vận hành tải nặng và pin nóng, để pin nguội rồi mới sạc. Không đóng kín bộ sạc đang hoạt động trong cốp. Corpus không có rule chung khẳng định “sạc qua đêm luôn an toàn”; chỉ sạc khi điều kiện, thiết bị và hướng dẫn model-specific cho phép.

## DẤU HIỆU CẦN DỪNG

Nếu pin, dây, đầu nối hoặc bộ sạc nóng bất thường, biến dạng hay có hành vi điện bất thường, ngừng sạc khi có thể thực hiện an toàn và liên hệ dịch vụ được ủy quyền; không tự sửa.""",
    },
    "water_and_flood_usage": {
        "title": "Sử dụng khi mưa và ngập nước",
        "topic": "water_and_flood_usage",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Raw evidence có nhiều phát biểu IP67 nhưng phạm vi được mô tả không đồng nhất: có đoạn nói động cơ, có đoạn nói toàn xe. Vì vậy IP của một linh kiện không được chuyển thành độ sâu ngập an toàn cho toàn xe. Hồ sơ cũng ghi nhận hư hỏng do ngập vượt giới hạn thiết kế có thể nằm ngoài phạm vi bảo hành.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Tránh đi vào vùng ngập, đặc biệt khi không rõ độ sâu, dòng chảy hoặc thời gian ngâm. Không dùng con số thử nghiệm của động cơ để cam kết xe đi qua nước an toàn. Sau khi xe bị ngập hoặc có hành vi điện bất thường, ngừng sử dụng và nhờ dịch vụ được ủy quyền kiểm tra.

## GIỚI HẠN KẾT LUẬN

Không nói “đi ngập không sao” hoặc “chống nước tuyệt đối”. Câu trả lời phải phân biệt rating của linh kiện, điều kiện thử và giới hạn của toàn xe.""",
    },
    "battery_storage": {
        "title": "Bảo quản pin khi không sử dụng",
        "topic": "battery_storage",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Raw evidence lặp lại hướng dẫn cho lưu trữ dài hạn: không để pin cạn kéo dài; với nhiều mẫu, duy trì khoảng 50%–80%, cất nơi khô mát và kiểm tra hàng tháng. Nhiều đoạn yêu cầu sạc lại sớm khi mức pin xuống dưới 20%. Các ngưỡng chi tiết phải theo hướng dẫn đúng mẫu xe.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Trước thời gian dài không dùng xe, đọc manual của mẫu xe, đưa pin về vùng lưu trữ được khuyến nghị và đặt lịch kiểm tra định kỳ. Tránh nhiệt độ cao, ẩm, ánh nắng trực tiếp và không để pin ở mức rất thấp trong thời gian dài.

## GIỚI HẠN KẾT LUẬN

Không biến mức 50%–80% thành rule tuyệt đối cho mọi pin/cấu hình nếu hướng dẫn model-specific quy định khác.""",
    },
    "fire_and_overheating_response": {
        "title": "Ứng phó quá nhiệt và nguy cơ cháy",
        "topic": "fire_and_overheating_response",
        "sources": [RAW_SOURCE],
        "body": """## THÔNG TIN NGUỒN

Evidence nội bộ hỗ trợ các biện pháp phòng ngừa: không sạc pin đang quá nóng, tránh môi trường nhiệt độ cao, vật liệu dễ cháy, nước/ẩm và thiết bị cấp điện không tương thích. Corpus không cung cấp một quy trình chữa cháy chi tiết đủ để trợ lý hướng dẫn như quy trình khẩn cấp chính thức.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Khi pin hoặc hệ thống điện quá nóng hay có dấu hiệu bất thường, ưu tiên an toàn con người, ngừng sử dụng/sạc nếu có thể làm an toàn, tránh tự tháo sửa và liên hệ dịch vụ được ủy quyền. Nếu đã có khói hoặc cháy, rời khỏi vùng nguy hiểm và liên hệ lực lượng khẩn cấp theo hướng dẫn tại chỗ.

## GIỚI HẠN KẾT LUẬN

Không hứa BMS loại bỏ hoàn toàn nguy cơ. Không tự tạo ngưỡng hoặc thao tác chữa cháy ngoài evidence/hướng dẫn chính thức.""",
    },
    "common_misconceptions": {
        "title": "Các nhầm lẫn thường gặp",
        "topic": "common_misconceptions",
        "sources": [RAW_SOURCE, "project_clarifications_2026_10_03"],
        "body": """## THÔNG TIN NGUỒN

- `main_battery_removable=true` không đồng nghĩa `battery_swap_supported=true`.
- `unknown` không phải `false` và không phải `0`.
- IP rating của động cơ/linh kiện không chứng minh toàn xe đi ngập an toàn.
- BMS hoặc chemistry LFP không chứng minh “chống cháy 100%”.
- Giá mua xe, giá pin rời, phí thuê pin và phí đổi pin là các khái niệm khác nhau.
- Cấu hình thương mại mặc định 2 pin không đồng nghĩa xe kỹ thuật bắt buộc đủ 2 pin mới vận hành.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Luôn kiểm tra structured capability, configuration_id và policy_id trước khi trả lời. Không chuyển fact của sibling/platform sang mẫu đang hỏi và không trộn số giữa cấu hình 1 pin với 2 pin.""",
    },
}


def write_common() -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}
    folder = DOCS / "common"
    folder.mkdir(parents=True, exist_ok=True)
    for name, spec in COMMON.items():
        path = folder / f"{name}.md"
        path.write_text(f"# {spec['title']}\n\n{spec['body'].strip()}\n", encoding="utf-8")
        metadata[f"common-{name}"] = {
            "path": path,
            "vehicle_id": None,
            "topic": spec["topic"],
            "applicability": {"scope": "common"},
            "configuration_id": None,
            "requires_capability": spec.get("requires", {}),
            "evidence_level": "official_primary" if all(s.startswith("vinfast_") for s in spec["sources"]) else "official_ai_secondary",
            "source_ids": spec["sources"],
            "effective_from": spec.get("effective_from"),
            "effective_to": spec.get("effective_to"),
            "dynamic": spec.get("dynamic", False),
        }
    return metadata


def vehicle_docs(vehicle: dict[str, Any]) -> list[tuple[str, str, str]]:
    name = vehicle["name"]
    performance = vehicle.get("performance", {})
    system = vehicle.get("battery_system", {})
    charging = vehicle.get("charging", {})
    features = vehicle.get("features", {})
    connectivity = vehicle.get("connectivity", {})
    policy_refs = vehicle.get("policy_refs", {})
    default_count = fact(system.get("commercial_default_count"))
    default_range = next((row for row in vehicle.get("ranges", []) if fact(row.get("battery_count")) == default_count), {})
    feature_lines = "\n".join(
        f"- `{key}`: {status_vi(features.get(key, {'status': 'unknown'}))}"
        for key in ("usb_charging", "reverse", "auto_hold", "side_stand_sensor", "pedals")
    )
    connection_lines = "\n".join(
        f"- `{key}`: {status_vi(connectivity.get(key, {'status': 'unknown'}))}"
        for key in ("app_supported", "gps", "remote_find", "trip_history", "battery_status", "geofence", "bluetooth", "esim", "fota")
    )
    return [
        ("01_controls_hmi_keys", "controls_hmi_keys", f"""# {name}: điều khiển, HMI và chìa khóa

## THÔNG TIN NGUỒN

Trạng thái capability trong structured Data v4:

{feature_lines}

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

`unknown` nghĩa là chưa xác minh, không được diễn đạt thành “không có”. Không dùng trang bị của mẫu khác để lấp chỗ trống."""),
        ("02_operation_modes_features", "operation_modes_features", f"""# {name}: vận hành và tính năng

## THÔNG TIN NGUỒN

Tốc độ tối đa canonical: {fmt(performance.get('max_speed_kmh'), ' km/h')}. Công suất động cơ tối đa canonical: {fmt(performance.get('max_motor_power_w'), ' W')}.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Đây là hard fact từ structured data. Không suy diễn độ êm, ổn định, an toàn hay ưu thế của mẫu xe chỉ từ tốc độ/công suất; không chuyển fact từ sibling/platform."""),
        ("03_battery_charging_swap", "battery_charging_swap", f"""# {name}: pin, sạc và đổi pin

## THÔNG TIN NGUỒN

Cấu hình thương mại mặc định: {fmt(system.get('commercial_default_count'))} pin. Số pin tối thiểu để vận hành: {fmt(system.get('minimum_operable_count'))}. Số pin tối đa hỗ trợ: {fmt(system.get('max_supported_count'))}. Thời gian sạc tiêu chuẩn: {fmt(charging.get('standard_charge_hours'), ' giờ')}. `battery_swap_supported`: {fmt(system.get('battery_swap_supported'))}. `battery_rental_supported`: {fmt(system.get('battery_rental_supported'))}.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Sạc tiêu chuẩn, pin tháo rời, thuê pin, đổi pin và sạc nhanh DC là các capability riêng. Chỉ áp dụng policy khi capability tương ứng là `true`; `unknown` không được đổi thành `false`."""),
        ("04_app_connectivity", "app_connectivity", f"""# {name}: ứng dụng và kết nối

## THÔNG TIN NGUỒN

Trạng thái connectivity trong structured Data v4:

{connection_lines}

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Không suy diễn một tính năng kết nối từ việc xe có ứng dụng. Mỗi capability phải được đọc riêng; `unknown` là chưa xác minh."""),
        ("05_maintenance_storage", "maintenance_storage", f"""# {name}: bảo dưỡng và bảo quản

## THÔNG TIN NGUỒN

Vehicle record tham chiếu maintenance policy `{policy_refs.get('maintenance_policy_id')}` và warranty policy `{policy_refs.get('warranty_policy_id')}`.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Ưu tiên manual của đúng mẫu xe và hướng dẫn của dịch vụ được ủy quyền khi chi tiết hơn policy chung. Khi lưu trữ dài hạn, không tự áp một ngưỡng của mẫu khác cho {name}."""),
        ("06_troubleshooting", "troubleshooting", f"""# {name}: xử lý bất thường

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Dừng sử dụng và liên hệ dịch vụ được ủy quyền khi pin quá nóng, vỏ pin hư hỏng, dây dẫn lộ, có khói/cháy, mất phanh hoặc hành vi điện bất thường. Corpus không cung cấp quy trình tự sửa và không được dùng để ủy quyền tháo hệ thống điện.

## GIỚI HẠN KẾT LUẬN

Không chẩn đoán chắc chắn nguyên nhân từ một triệu chứng ngắn; không dùng quy trình của mẫu khác cho {name}."""),
        ("07_customer_faq", "customer_faq", f"""# {name}: câu hỏi thường gặp

## THÔNG TIN NGUỒN

Cấu hình thương mại mặc định dùng {fmt(default_count)} pin và có quãng đường tham chiếu {fmt(default_range.get('range_km'), ' km')} ở configuration `{default_range.get('config_id')}`. Giá mua xe, phí thuê pin hàng tháng, phí đổi pin và giá mua pin rời là các khái niệm riêng.

## HƯỚNG DẪN / LƯU Ý SỬ DỤNG

Khi trả lời số liệu phải giữ nguyên configuration_id. Không trộn range, energy hoặc price giữa cấu hình 1 pin và 2 pin."""),
    ]


def write_vehicle_documents(vehicles: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}
    for vehicle in vehicles:
        vehicle_id = vehicle["vehicle_id"]
        folder = DOCS / "vehicles" / vehicle_id
        folder.mkdir(parents=True, exist_ok=True)
        source_id = vehicle.get("source_summary", {}).get("primary_product_source_id") or RAW_SOURCE
        default_count = fact(vehicle.get("battery_system", {}).get("commercial_default_count"))
        default_range = next((row for row in vehicle.get("ranges", []) if fact(row.get("battery_count")) == default_count), {})
        for stem, topic, content in vehicle_docs(vehicle):
            path = folder / f"{stem}.md"
            path.write_text(content.strip() + "\n", encoding="utf-8")
            document_id = f"{vehicle_id}-{stem}"
            metadata[document_id] = {
                "path": path,
                "vehicle_id": vehicle_id,
                "topic": topic,
                "applicability": {"vehicle_ids": [vehicle_id]},
                "configuration_id": default_range.get("config_id") if stem in {"03_battery_charging_swap", "07_customer_faq"} else None,
                "requires_capability": {},
                "evidence_level": "official_ai_secondary",
                "source_ids": [source_id, RAW_SOURCE],
                "effective_from": None,
                "effective_to": None,
                "dynamic": False,
            }
    return metadata


def slug(value: str) -> str:
    plain = "".join(char for char in unicodedata.normalize("NFD", value.casefold()) if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-") or "section"


def sections(text: str) -> list[tuple[str, str]]:
    title = next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), "Tài liệu")
    parts = re.split(r"(?m)^##\s+", text)
    if len(parts) == 1:
        return [(title, text.strip())]
    result = []
    for part in parts[1:]:
        heading, _, body = part.partition("\n")
        result.append((heading.strip(), f"# {title}\n\n## {heading.strip()}\n\n{body.strip()}"))
    return result


def build_chunks(metadata: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for document_id, meta in sorted(metadata.items()):
        text = meta["path"].read_text(encoding="utf-8")
        doc_sections = sections(text)
        for index, (heading, section_text) in enumerate(doc_sections, start=1):
            chunks.append({
                "chunk_id": f"v4-{document_id}-{index:02d}-{slug(heading)}",
                "document_id": document_id,
                "vehicle_id": meta["vehicle_id"],
                "topic": meta["topic"],
                "applicability": meta["applicability"],
                "configuration_id": meta["configuration_id"],
                "requires_capability": meta["requires_capability"],
                "evidence_level": meta["evidence_level"],
                "source_ids": list(dict.fromkeys(meta["source_ids"])),
                "effective_from": meta["effective_from"],
                "effective_to": meta["effective_to"],
                "dynamic": meta["dynamic"],
                "language": "vi",
                "text": section_text,
                "path": str(meta["path"].relative_to(DATA / "rag")).replace("\\", "/"),
            })
    return chunks


def main() -> int:
    vehicles = json.loads((DATA / "structured" / "vehicles.json").read_text(encoding="utf-8"))["vehicles"]
    metadata = write_common()
    metadata.update(write_vehicle_documents(vehicles))
    chunks = build_chunks(metadata)
    CHUNKS.parent.mkdir(parents=True, exist_ok=True)
    CHUNKS.write_text("".join(json.dumps(chunk, ensure_ascii=False) + "\n" for chunk in chunks), encoding="utf-8")
    print(json.dumps({"documents": len(metadata), "chunks": len(chunks), "language": "vi"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
