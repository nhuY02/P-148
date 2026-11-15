"""Deterministic FAQ matching; all changing facts come from EvidenceBundle."""

from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, ConfigDict, Field

from app.agent.contracts import ScopeDecision


def _normalize_text(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn").replace("đ", "d")


class FAQDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    faq_id: str
    examples: list[str] = Field(default_factory=list)
    patterns: list[str] = Field(default_factory=list)
    required_fact_keys: list[str] = Field(default_factory=list)
    required_policy_ids: list[str] = Field(default_factory=list)
    template: str
    suggestion_ids: list[str] = Field(default_factory=list)


class FAQMatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    definition: FAQDefinition
    confidence: float


# Order matters: specific intents precede broader words such as "pin" and "sạc".
# Templates are identifiers, never stored values, prices, ranges, or policy terms.
FAQ_REGISTRY = (
    FAQDefinition(
        faq_id="supported_vehicle_catalog",
        examples=["Hệ thống hỗ trợ những mẫu xe nào?", "Bạn tư vấn những dòng xe nào?", "Có những mẫu xe điện nào?", "Danh sách xe hỗ trợ gồm những gì?"],
        patterns=[
            r"he thong.{0,35}ho tro.{0,25}(?:mau|xe)",
            r"(?:mau|xe).{0,25}nao.{0,20}ho tro",
            r"tu van.{0,20}(?:nhung|cac).{0,15}(?:mau|dong) xe",
            r"^co nhung mau xe dien nao[?!. ]*$",
            r"danh sach.{0,20}xe.{0,15}(?:ho tro|tu van)",
        ],
        required_fact_keys=["catalog.vehicle_id"],
        template="supported_vehicle_catalog",
    ),
    FAQDefinition(
        faq_id="battery_rental_monthly_fee",
        examples=["Phí thuê 1/2 pin bao nhiêu?", "Thuê pin một tháng hết bao nhiêu?", "Tiền thuê hai viên pin mỗi tháng thế nào?", "Phí thuê pin tính theo tháng ra sao?"],
        patterns=[
            r"(?:phi|gia).{0,20}thue.{0,20}pin",
            r"thue.{0,20}(?:1|2|mot|hai).{0,10}pin.{0,20}bao nhieu",
            r"thue.{0,20}pin.{0,35}(?:thang|bao nhieu|het bao|gia|tien)",
        ],
        required_policy_ids=["battery_rental_2026"],
        template="battery_rental_monthly_fee",
    ),
    FAQDefinition(
        faq_id="battery_rental_eligibility",
        examples=["Mẫu nào được thuê pin?", "Xe nào thuê pin được?", "Kyo có được thuê pin không?", "Những dòng xe nào áp dụng thuê pin?"],
        patterns=[
            r"(?:mau|xe).{0,20}duoc thue pin",
            r"thue pin.{0,25}(?:ap dung|dieu kien|mau nao)",
            r"(?:co|duoc).{0,20}thue pin.{0,15}(?:khong|duoc)",
            r"(?:xe|mau|dong).{0,30}(?:thue pin duoc|ap dung thue pin)",
        ],
        required_fact_keys=["battery_rental_2026.eligible_vehicle_ids"],
        template="battery_rental_eligibility",
    ),
    FAQDefinition(
        faq_id="battery_removal_vs_swap",
        examples=["Pin tháo rời có nghĩa là đổi được ở trạm không?", "Pin tháo được thì có dùng tủ đổi pin được không?", "Đổi pin tại tủ có áp dụng cho mọi pin tháo rời không?"],
        patterns=[
            r"pin.{0,20}(?:thao roi|thao duoc).{0,65}(?:doi pin|doi.{0,25}tram|tu doi|swap)",
            r"(?:doi pin|tu doi|swap).{0,65}pin.{0,20}(?:thao roi|thao duoc)",
        ],
        required_fact_keys=["rag.common_misconceptions"],
        template="battery_removal_vs_swap",
    ),
    FAQDefinition(
        faq_id="battery_swap_station",
        examples=["Trạm đổi pin ở đâu?", "Đổi pin ở chỗ nào?", "Tìm tủ đổi pin ở đâu?", "Có địa chỉ trạm đổi pin không?"],
        patterns=[
            r"tram doi pin",
            r"doi pin.{0,15}o dau",
            r"doi pin.{0,20}(?:cho nao|dia chi)",
            r"doi pin.{0,15}tai cho nao",
        ],
        required_fact_keys=["rag.battery_swap"],
        template="battery_swap_station",
    ),
    FAQDefinition(
        faq_id="battery_count_minimum",
        examples=["Xe cần tối thiểu bao nhiêu pin?", "Kinet có bắt buộc lắp đủ hai pin không?", "Xe cần ít nhất mấy pin để chạy?", "Chỉ một pin có vận hành được không?"],
        patterns=[
            r"(?:toi thieu|it nhat|bat buoc).{0,20}bao nhieu pin",
            r"bao nhieu pin.{0,20}(?:toi thieu|it nhat|bat buoc)",
            r"bat buoc.{0,15}(?:\d+|mot|hai)\s*pin",
            r"(?:toi thieu|it nhat|bat buoc).{0,25}(?:bao nhieu|may)(?: vien)? pin",
            r"(?:chi mot|chi 1).{0,10}pin.{0,25}(?:chay duoc|van hanh duoc)",
        ],
        required_fact_keys=["battery_system.minimum_operable_count"],
        template="battery_count_minimum",
    ),
    FAQDefinition(
        faq_id="battery_count_maximum",
        examples=["Xe hỗ trợ tối đa bao nhiêu pin?", "Lắp nhiều nhất mấy pin?", "Có thể lắp tối đa mấy viên pin?", "Xe gắn được tối đa bao nhiêu pin?"],
        patterns=[
            r"(?:toi da|nhieu nhat).{0,20}bao nhieu pin",
            r"bao nhieu pin.{0,20}(?:toi da|nhieu nhat)",
            r"(?:toi da|nhieu nhat).{0,25}(?:bao nhieu|may)(?: vien)? pin",
            r"(?:bao nhieu|may)(?: vien)? pin.{0,20}(?:toi da|nhieu nhat)",
        ],
        required_fact_keys=["battery_system.max_supported_count"],
        template="battery_count_maximum",
    ),
    FAQDefinition(
        faq_id="battery_count_default",
        examples=["Khi mua xe mặc định có bao nhiêu pin?", "Mua xe ban đầu kèm mấy pin?", "Cấu hình tiêu chuẩn có bao nhiêu pin?", "Xe bán mặc định kèm một hay hai pin?"],
        patterns=[
            r"(?:mac dinh|khi mua).{0,25}bao nhieu pin",
            r"bao nhieu pin.{0,25}(?:mac dinh|khi mua)",
            r"(?:mac dinh|khi mua|mua xe|ban dau|tieu chuan).{0,35}(?:bao nhieu|may|mot hay hai|1 hay 2)(?: vien)? pin",
        ],
        required_fact_keys=["battery_system.commercial_default_count"],
        template="battery_count_default",
    ),
    FAQDefinition(
        faq_id="battery_swap_supported",
        examples=["Kyo có hỗ trợ đổi pin không?", "Evo đổi pin tại tủ được không?", "Xe này có dùng tủ đổi pin được không?", "Mẫu này đổi pin được chứ?"],
        patterns=[
            r"(?:co|ho tro).{0,18}doi pin",
            r"doi pin.{0,18}(?:duoc|khong)",
            r"doi pin.{0,25}(?:duoc|khong|chu)",
        ],
        required_fact_keys=["battery_system.battery_swap_supported"],
        template="battery_swap_supported",
    ),
    FAQDefinition(
        faq_id="usb_charging",
        examples=["Kyo có cổng USB không?", "Xe có USB để sạc điện thoại chứ?", "Xe này hỗ trợ sạc điện thoại qua USB không?", "Có cổng USB trên xe không?"],
        patterns=[
            r"(?:co|ho tro).{0,18}(?:cong )?usb",
            r"usb.{0,18}(?:co|ho tro|khong)",
            r"(?:co|ho tro).{0,35}(?:cong )?usb",
        ],
        required_fact_keys=["features.usb_charging.status"],
        template="usb_charging",
    ),
    FAQDefinition(
        faq_id="vehicle_purchase_price",
        examples=["Giá xe Kyo bao nhiêu?", "Xe Kyo bao nhiêu tiền?", "Mua xe Kyo hết bao nhiêu?", "Giá bán xe Kyo là bao nhiêu?", "Xe Kyo bao tiền?"],
        patterns=[
            r"\bgia\b(?! dinh).{0,12}\bxe\b",
            r"\bxe\b.{0,20}(?:\bgia\b(?! dinh)|bao nhieu tien)",
            r"mua xe.{0,35}(?:bao nhieu|bao tien|het)",
            r"xe.{0,25}bao tien",
        ],
        required_fact_keys=["purchase_price_vnd"],
        template="vehicle_purchase_price",
    ),
    FAQDefinition(
        faq_id="vehicle_range",
        examples=["Kyo đi được bao xa?", "Một lần sạc xe đi được mấy km?", "Kyo chạy được bao nhiêu cây số?", "Xe đi được bao nhiêu kilomet?"],
        patterns=[
            r"(?:di|chay).{0,20}bao xa",
            r"(?:tam hoat dong|quang duong|range).{0,20}bao nhieu",
            r"(?:di|chay).{0,15}\d+\s*km",
            r"(?:di|chay).{0,25}(?:bao nhieu|may).{0,8}(?:km|kilomet|cay so)",
        ],
        required_fact_keys=["range_km"],
        template="vehicle_range",
    ),
    FAQDefinition(
        faq_id="charging_duration",
        examples=["Sạc xe mất bao lâu?", "Sạc đầy mất mấy tiếng?", "Nạp pin cần bao nhiêu giờ?", "Bao lâu mới sạc đầy pin?"],
        patterns=[
            r"(?:sac|nap).{0,18}bao lau",
            r"thoi gian sac",
            r"(?:sac|nap).{0,25}(?:may|bao nhieu).{0,12}(?:tieng|gio)",
            r"bao lau.{0,20}sac day",
        ],
        required_fact_keys=["rag.charging_guidance"],
        template="charging_duration",
    ),
    FAQDefinition(
        faq_id="overnight_charging",
        examples=["Có nên sạc pin qua đêm không?", "Cắm sạc cả đêm được không?", "Để xe sạc suốt đêm có sao không?", "Sạc pin ban đêm có an toàn không?"],
        patterns=[
            r"sac.{0,18}qua dem",
            r"sac.{0,20}(?:ca|suot|ban) dem",
        ],
        required_fact_keys=["rag.charging_safety"],
        template="overnight_charging",
    ),
    FAQDefinition(
        faq_id="charging_at_home",
        examples=["Tôi có thể sạc xe tại nhà không?", "Có thể cắm sạc ở nhà không?", "Sạc bằng điện gia đình được không?", "Nhà tôi có sạc xe được không?"],
        patterns=[
            r"sac.{0,18}(?:tai nha|o nha)",
            r"(?:tai nha|o nha).{0,18}sac",
            r"sac.{0,30}dien gia dinh",
            r"nha toi.{0,25}sac",
        ],
        required_fact_keys=["rag.charging_guidance"],
        template="charging_at_home",
    ),
    FAQDefinition(
        faq_id="charging_safety",
        examples=["Sạc pin an toàn thế nào?", "Những lưu ý an toàn lúc sạc?", "Đặt bộ sạc trong cốp kín có được không?", "Lưu ý gì khi sạc pin?"],
        patterns=[
            r"sac.{0,18}an toan",
            r"an toan.{0,18}sac",
            r"(?:luu y|chu y).{0,25}sac",
            r"(?:bo sac|sac).{0,30}(?:cop|khoang).{0,15}kin",
        ],
        required_fact_keys=["rag.charging_safety"],
        template="charging_safety",
    ),
    FAQDefinition(
        faq_id="battery_storage",
        examples=["Bảo quản pin khi không dùng xe thế nào?", "Để xe lâu ngày thì chăm pin thế nào?", "Không chạy xe một tháng nên giữ pin ra sao?", "Cất pin khi ít sử dụng cần lưu ý gì?"],
        patterns=[
            r"bao quan.{0,12}pin",
            r"pin.{0,25}(?:khong dung|de lau|luu tru)",
            r"(?:de xe|khong (?:dung|chay) xe|cat pin|it su dung).{0,35}(?:pin|lau|thang|luu y)",
        ],
        required_fact_keys=["rag.battery_storage"],
        template="battery_storage",
    ),
    FAQDefinition(
        faq_id="water_resistance_rating",
        examples=["Xe có IP67 có nghĩa là đi ngập an toàn không?", "Động cơ IP67 thì toàn xe có lội nước được không?", "Chống nước cho toàn xe có được suy ra từ IP của linh kiện không?"],
        patterns=[
            r"\bip\s*(?:\d{2}|rating)\b.{0,65}(?:ngap|nuoc|toan xe)",
            r"(?:ngap|nuoc|toan xe).{0,65}\bip(?:\s*(?:\d{2}|rating))?\b",
        ],
        required_fact_keys=["rag.water_and_flood_usage"],
        template="water_resistance_rating",
    ),
    FAQDefinition(
        faq_id="rain_usage",
        examples=["Đi xe khi trời mưa được không?", "Xe có chạy được dưới mưa không?", "Đi trời mưa có ảnh hưởng pin không?", "Xe chạy lúc mưa có sao không?"],
        patterns=[
            r"(?:di|chay|su dung).{0,18}troi mua",
            r"troi mua.{0,18}(?:di|chay)",
            r"(?:di|chay|su dung).{0,25}(?:duoi|khi|luc) mua",
        ],
        required_fact_keys=["rag.water_and_flood_usage"],
        template="rain_usage",
    ),
    FAQDefinition(
        faq_id="flood_usage",
        examples=["Xe đi qua đường ngập được không?", "Xe bị ngập nước rồi có nên chạy tiếp không?", "Xe lội nước được không?", "Xe có đi qua nước sâu được không?"],
        patterns=[
            r"ngap",
            r"loi nuoc",
            r"nuoc sau",
        ],
        required_fact_keys=["rag.water_and_flood_usage"],
        template="flood_usage",
    ),
    FAQDefinition(
        faq_id="fire_response",
        examples=["Pin bốc khói hoặc quá nhiệt phải làm gì?", "Pin đang bốc khói phải xử lý thế nào?", "Pin quá nóng bất thường thì làm gì?", "Pin nóng bất thường, tôi phải làm gì?"],
        patterns=[
            r"boc khoi",
            r"qua nhiet",
            r"pin.{0,12}(?<!chong )chay",
            r"chay.{0,12}pin",
            r"pin.{0,25}(?:qua nong|nong bat thuong)",
        ],
        required_fact_keys=["rag.fire_and_overheating_response"],
        template="fire_response",
    ),
    FAQDefinition(
        faq_id="absolute_safety",
        examples=["Pin có chống cháy 100% không?", "Pin LFP có chống cháy hoàn toàn không?", "Có BMS là chắc chắn không cháy phải không?", "Pin có an toàn tuyệt đối không?"],
        patterns=[
            r"chong chay",
            r"\bfireproof\b",
            r"an toan.{0,12}100",
            r"100.{0,12}an toan",
            r"an toan.{0,18}tuyet doi",
            r"(?:bms|lfp).{0,45}khong (?:the )?chay",
        ],
        required_fact_keys=["rag.battery_safety"],
        template="absolute_safety",
    ),
    FAQDefinition(
        faq_id="battery_safety",
        examples=["Pin xe có an toàn không?", "Dùng pin xe điện cần chú ý gì?", "Pin bị phồng có dùng tiếp được không?", "Có được tự mở vỏ pin để sửa không?"],
        patterns=[
            r"pin.{0,18}an toan",
            r"an toan.{0,18}pin",
            r"pin.{0,20}(?:bi phong|bien dang|can chu y)",
            r"(?:tu mo|tu thao|tu sua).{0,15}vo pin",
        ],
        required_fact_keys=["rag.battery_safety"],
        template="battery_safety",
    ),
    FAQDefinition(
        faq_id="warranty",
        examples=["Chính sách bảo hành xe như thế nào?", "Pin bảo hành mấy năm?", "Xe có bảo hành không giới hạn km không?", "Mua xe trước ngày áp dụng thì bảo hành ra sao?"],
        patterns=[
            r"bao hanh",
        ],
        required_fact_keys=["rag.warranty"],
        template="warranty",
    ),
    FAQDefinition(
        faq_id="maintenance",
        examples=["Bảo dưỡng xe như thế nào?", "Xe đi mấy km thì bảo dưỡng?", "Lịch bảo dưỡng định kỳ ra sao?", "Bao lâu phải bảo dưỡng xe một lần?"],
        patterns=[
            r"bao duong",
        ],
        required_fact_keys=["rag.maintenance"],
        template="maintenance",
    ),
    FAQDefinition(
        faq_id="service",
        examples=["Trung tâm dịch vụ sửa chữa xe ở đâu?", "Chỗ nào sửa xe điện?", "Tìm xưởng dịch vụ được ủy quyền ở đâu?", "Xe hỏng thì mang đi sửa ở đâu?"],
        patterns=[
            r"trung tam dich vu",
            r"(?:dich vu|sua chua).{0,18}xe",
            r"cho nao.{0,25}sua xe",
            r"xuong dich vu",
            r"xe.{0,30}(?:sua|sua chua).{0,15}o dau",
        ],
        required_fact_keys=["rag.service"],
        template="service",
    ),
    FAQDefinition(
        faq_id="legal_usage",
        examples=["Xe này có cần bằng lái không?", "Xe điện này cần bằng không?", "Mẫu này có phải có giấy phép lái xe không?", "Cần GPLX khi chạy xe này chứ?"],
        patterns=[
            r"bang lai",
            r"gplx",
            r"giay phep lai xe",
            r"can.{0,15}bang(?:\s+(?:khong|ko|k))",
        ],
        required_fact_keys=["rag.legal_usage"],
        template="legal_usage",
    ),
    FAQDefinition(
        faq_id="app_connectivity",
        examples=["Xe kết nối ứng dụng điện thoại được không?", "Xe có app điện thoại không?", "Ứng dụng VinFast kết nối với xe thế nào?", "Dùng điện thoại kết nối xe được chứ?"],
        patterns=[
            r"ket noi.{0,18}ung dung",
            r"ung dung.{0,18}xe",
            r"ket noi.{0,18}app",
            r"(?:app|ung dung).{0,35}xe",
            r"xe.{0,25}(?:co|dung|ho tro).{0,10}app",
            r"dien thoai.{0,25}ket noi xe",
        ],
        required_fact_keys=["rag.app_connectivity"],
        template="app_connectivity",
    ),
    FAQDefinition(
        faq_id="riding_modes",
        examples=["Xe có những chế độ lái nào?", "Xe có Eco và Sport không?", "Có những chế độ chạy nào?", "Đổi chế độ lái bằng cách nào?"],
        patterns=[
            r"che do lai",
            r"che do van hanh",
            r"che do chay",
            r"(?:eco|sport).{0,25}(?:sport|eco|khong|co)",
        ],
        required_fact_keys=["rag.operation_modes_features"],
        template="riding_modes",
    ),
    FAQDefinition(
        faq_id="unsupported_vehicle",
        examples=["VF11 bán như thế nào?"],
        template="unsupported_vehicle",
    ),
)


def match_faq(message: str, scope: ScopeDecision) -> FAQMatch | None:
    if scope.scope == "unsupported_entity":
        return FAQMatch(definition=FAQ_REGISTRY[-1], confidence=0.99)
    if scope.scope == "out_of_domain":
        return None
    text = _normalize_text(message).strip()
    if not text:
        return None
    # Clear emergencies take priority over charging, range and other FAQ words.
    # Bare unaccented "chay" may describe riding; it is not a fire signal.
    emergency = bool(re.search(r"boc khoi|qua nhiet|qua nong|nong bat thuong", text)) or bool(
        re.search(r"(?:đang|đã)\s+cháy\b|\bcháy rồi\b", message.casefold())
    )
    fire_premise = bool(re.search(r"chong chay|khong (?:the )?chay|an toan.{0,18}(?:100|tuyet doi)", text))
    fire_signal = emergency or (
        not fire_premise and bool(re.search(r"(?<!chống )\bcháy\b", message.casefold()))
    )
    if fire_signal:
        definition = next(row for row in FAQ_REGISTRY if row.faq_id == "fire_response")
        if any(re.search(pattern, text) for pattern in definition.patterns):
            return FAQMatch(definition=definition, confidence=0.95)
    for definition in FAQ_REGISTRY[:-1]:
        if definition.faq_id == "fire_response":
            continue
        if definition.faq_id == "vehicle_range" and re.search(r"bao duong|km\s*/\s*h|toc do|nhanh nhat", text):
            # A speed unit or maintenance mileage is not the vehicle's range.
            continue
        if definition.faq_id == "vehicle_purchase_price" and re.search(
            r"\b(?:tien dien|chi phi sac|gia pin|mua pin|gia bo sac|mua bo sac)\b", text
        ):
            # Accessory prices and charging costs are different evidence targets.
            continue
        if any(re.search(pattern, text) for pattern in definition.patterns):
            return FAQMatch(definition=definition, confidence=0.95)
    return None
