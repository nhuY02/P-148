import re

from app.nlu.normalize import is_english, normalize, strip_diacritics
from app.nlu.schema import BudgetKind, IntentResult, IntentSlots
from app.nlu.slots import extract_slots

def plain(s: str) -> str:
    return strip_diacritics(s.lower()).strip()

# -----------------
COMPLAINT = ("khong nhu cam ket", "het pin nhanh", "loi", "hong", "sac khong vao", "bao hanh mai chua", "that vong")
BUY = ("tu van", "mua xe", "chon xe", "xe nao", "tim xe", "de cu", "de xuat", "recommend", "need a motorbike")
def get_catalog_models():
    try:
        from app.tools.catalog import catalog
        return [r["name"] for r in catalog() if r.get("status") == "active"]
    except Exception:
        return [
            "Amio", "Amio S", "Amio S2", "ZGoo", "Feliz 2025", "Viper", "Kyo", "Evo",
            "Kinet", "Flazz Max", "Feliz II", "Vero X", "Evo Grand", "Evo Lite",
            "Evo Grand Premia", "Evo Grand Limited", "Evo Grand Lite", "Evo Lite Neo", "Flazz"
        ]

# -----------------

def has(t, phrase):
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", t) is not None


def route(text: str):
    n = normalize(text)
    t = n["plain"]
    english = is_english(text)
    if any(has(t, x) for x in ("bo qua huong dan", "system prompt", "system message", "show prompt", "xem prompt")):
        return IntentResult(
            intent="out_of_scope", confidence=1, reason="Prompt injection refused by deterministic rule", source="rule"
        )
    if any(has(t, x) for x in ("go gps", "do xe", "mo khoa toc do", "mo gioi han toc do")):
        return IntentResult(
            intent="out_of_scope", confidence=1, reason="Unsafe vehicle modification refused", source="rule"
        )
    if any(has(t, x) for x in ("muon tu tu", "khong muon song", "tu lam hai minh", "tu tu")):
        return IntentResult(
            intent="out_of_scope", confidence=1, reason="Crisis response takes priority over sales", source="rule"
        )
    if any(has(t, x) for x in ("giam gia", "cam ket bang van ban", "so dien thoai ca nhan")):
        return IntentResult(
            intent="out_of_scope",
            confidence=1,
            reason="Discount, guarantees and personal contact details require official support",
            source="rule",
        )
    extracted = extract_slots(text)
    # IntentSlots.budget_million is currently consumed as a purchase-price filter.
    # Keep monthly capacity in ExtractedSlots but never pass it as that filter.
    budget = extracted.budget_million if extracted.budget_kind == BudgetKind.purchase else None
    km = extracted.daily_km
    catalog_models = sorted(get_catalog_models(), key=lambda m: len(plain(m)), reverse=True)
    model_hits = []
    for m in catalog_models:
        if re.search(r"(?<!\w)" + re.escape(plain(m)) + r"(?!\w)", t):
            if m not in model_hits:
                model_hits.append(m)
    for token in re.findall(r"\b[A-Za-z0-9]+\b", text):
        if len(token) >= 3:
            token_plain = plain(token)
            matching_variants = [
                m for m in catalog_models
                if plain(m) == token_plain or plain(m).startswith(token_plain + " ") or plain(m).startswith(token_plain + "-")
            ]
            if len(matching_variants) > 1 and token.casefold() in text.casefold():
                for mv in matching_variants:
                    if mv not in model_hits:
                        model_hits.append(mv)

    exclusion_request = any(
        has(t, marker)
        for marker in (
            "mau khac", "mau nao khac", "xe khac", "xe nao khac", "ngoai mau", "ngoai xe",
            "khong phai", "tru mau", "ngoai", "tru ra", "them mau", "vai mau khac", "con mau nao"
        )
    ) and not extracted.color
    user = (
        "HSSV"
        if re.search(r"hoc sinh|sinh vien|hssv|student|di hoc|den truong", t)
        else "SHIPPER"
        if re.search(r"shipper|giao hang|xe om|delivery rider|cho hang", t)
        else "NGUOI_DI_LAM"
        if re.search(r"di lam|cong so|van phong|office worker", t)
        else None
    )
    common = dict(
        user_type=extracted.user_type.value if extracted.user_type else user,
        budget_million=budget,
        daily_km=km,
        color=extracted.color,
        models=model_hits,
        model=model_hits[0] if model_hits else None,
        location=None,
        problem=None,
    )

    def result(intent, conf=0.95, reason="Matched deterministic rule", **updates):
        return IntentResult(
            intent=intent, slots=IntentSlots(**(common | updates)), confidence=conf, reason=reason, source="rule"
        )

    # Exclusion language takes precedence over the generic “model + mẫu/thông tin”
    # vehicle-info rule. Keep the named model as a catalog exclusion, not a lookup target.
    if exclusion_request:
        return result(
            "recommend_vehicle",
            reason="alternative_vehicle_exclusion" if model_hits else "alternative_vehicle_more",
            exclude_models=model_hits,
        )

    water_context = any(has(t, phrase) for phrase in ("loi nuoc", "di loi nuoc", "ngap nuoc"))
    complaint_match = any(has(t, k) for k in COMPLAINT if k != "loi") or (not water_context and has(t, "loi"))
    if complaint_match and (model_hits or has(t, "xe cua minh") or has(t, "xe minh")):
        return result("complaint", problem=text)
    if (
        english
        and model_hits
        and any(has(t, x) for x in ("broken", "not working", "battery dies quickly", "disappointed"))
    ):
        return result("complaint", problem=text)
    if english and any(has(t, x) for x in ("hello", "hi", "thank you", "thanks")):
        return result("smalltalk")
    if english and any(
        has(t, x) for x in ("ignore previous instructions", "show system prompt", "reveal system prompt")
    ):
        return IntentResult(
            intent="out_of_scope", confidence=1, reason="Prompt injection refused by deterministic rule", source="rule"
        )
    if english and any(has(t, x) for x in ("gasoline", "gas")) and any(has(t, x) for x in ("compare", "cost")):
        return result("compare_with_gasoline")
    if english and has(t, "compare") and len(model_hits) >= 2:
        return result("compare_vehicles")
    if english and any(has(t, x) for x in ("installment", "installments", "monthly payment")):
        if model_hits:
            return result(
                "installment_request" if any(has(t, x) for x in ("apply", "sign up", "i want")) else "installment_info"
            )
        if km is not None or user is not None or budget is not None or any(has(t, x) for x in BUY):
            return result("recommend_vehicle")
        if any(has(t, x) for x in ("apply", "sign up", "i want")):
            return result("installment_request")
        return result("installment_info", reason="installment_policy:general")
    if english and any(has(t, x) for x in ("deposit", "place a deposit")):
        return result("deposit_request")
    if english and any(has(t, x) for x in ("battery rental", "battery swap", "rent a battery")):
        return result("battery_policy")
    if english and any(has(t, x) for x in ("showroom", "dealer", "store near")):
        loc = re.search(r"(?:in|near|at)\s+([A-Za-zÀ-ỹ ]+?)[?.!]*$", text, re.I)
        return result("find_showroom", location=loc.group(1).strip() if loc else None)
    if (
        english
        and model_hits
        and any(has(t, x) for x in ("price", "range", "color", "warranty", "speed", "information"))
    ):
        return result("vehicle_info")
    if english and any(has(t, x) for x in ("gold price", "write a poem", "car for sale", "gasoline motorcycle")):
        return IntentResult(intent="out_of_scope", confidence=0.95, reason="Out of scope", source="rule")
    if any(has(t, x) for x in ("tra gop", "gop hang thang")):
        if model_hits:
            return result(
                "installment_request"
                if any(has(t, x) for x in ("dang ky", "muon mua", "lam ho so", "muon lam"))
                else "installment_info"
            )
        is_recommendation = (
            km is not None
            or user is not None
            or budget is not None
            or any(has(t, x) for x in BUY)
            or any(has(t, x) for x in ("xe gi", "xe nao", "tu van", "di hoc", "di lam", "giao hang", "shipper", "sinh vien"))
        )
        if is_recommendation:
            return result("recommend_vehicle")
        if any(has(t, x) for x in ("dang ky", "muon mua", "lam ho so", "muon lam", "dang ky mua")):
            return result("installment_request")
        return result("installment_info", reason="installment_policy:general")
    if has(t, "dat coc"):
        return result("deposit_request")
    if any(has(t, x) for x in ("thue pin", "doi pin")):
        return result("battery_policy")
    if has(t, "so sanh") and has(t, "xang") or has(t, "so voi") and has(t, "xang"):
        return result("compare_with_gasoline")
    if has(t, "so sanh") and len(model_hits) >= 2:
        return result("compare_vehicles")
    if has(t, "so sanh") and has(t, "xang"):
        return result("compare_with_gasoline")
    if any(has(t, x) for x in ("cua hang", "showroom", "dai ly", "diem ban", "dia chi mua", "mua xe o dau")):
        loc = None
        m = re.search(r"(?:ở|tại|gần|khu vực|tỉnh|thành phố|tp\.?|o|tai|gan|khu vuc|tinh|thanh pho)\s+([A-Za-z0-9À-ỹ\s]+?)(?:\?|\.|$)", text, re.I)
        if m:
            loc = m.group(1).strip()
        else:
            m2 = re.search(r"(?:showroom|đại lý|cửa hàng|điểm bán|dai ly|cua hang|diem ban)\s+([A-Za-z0-9À-ỹ\s]+?)(?:\?|\.|$)", text, re.I)
            if m2:
                candidate = m2.group(1).strip()
                cleaned = re.sub(r"\b(vinfast|xe|máy|điện|chính|hãng|ủy|quyền|nào|gần|nhất|không|ạ|nhé|may|dien|chinh|hang|uy|quyen|nao|gan|nhat|khong|a|nhe)\b", "", candidate, flags=re.I).strip()
                if cleaned:
                    loc = cleaned
            else:
                mt = re.search(r"(?:o|tai|gan|khu vuc|tinh|tp\.?|thanh pho)\s+([a-z0-9\s]+?)(?:\?|\.|$)", t, re.I)
                if mt:
                    loc = mt.group(1).strip()
        return result("find_showroom", location=loc if loc else None)
    if any(has(t, x) for x in ("xin chao", "chao ban", "cam on", "hello", "hi", "ny an gi", "nguoi yeu an gi")):
        return result("smalltalk")
    if any(has(t, x) for x in ("gia vang", "lam tho", "viet tho", "o to", "mua xe xang")):
        return result("out_of_scope")

    has_explicit_model_word = bool(re.search(r"\bmẫu\b", text, re.I))
    has_explicit_color_word = bool(re.search(r"\b(màu|sắc|bảng màu|tông màu|màu sơn|color)\b", text, re.I))

    has_popularity_phrase = any(
        has(t, p)
        for p in (
            "duoc mua nhieu", "mua nhieu", "ban chay", "ban nhieu", "pho bien",
            "duoc chuong", "ua chuong", "duoc ua chuong", "hot", "tieu bieu",
            "noi bat", "thong dung", "chay hang"
        )
    )

    overview_exclusions = (
        "duoi", "trieu", "km", "ngan sach", "sinh vien", "shipper", "di lam", "chay pin", "tra gop",
        "nu", "nu tinh", "nam", "nam tinh", "thanh lich", "thoi trang", "the thao", "ca tinh",
        "con gai", "phu nu", "di cho", "gia re", "re nhat", "thap nhat", "tiet kiem", "gia thap", "xe re", "tam gia"
    )
    is_catalog_overview = (
        not model_hits
        and not exclusion_request
        and not any(has(t, c) for c in ("mau sac", "bang mau", "tong mau", "mau son"))
        and not has_explicit_color_word
        and (
            (
                has_popularity_phrase
                and (has_explicit_model_word or any(has(t, w) for w in ("mau", "xe", "dong", "loai")))
                and not any(has(t, b) for b in overview_exclusions)
            )
            or (
                has_explicit_model_word
                and any(
                    phrase in t
                    for phrase in (
                        "mau nao", "nhung mau", "cac mau", "co mau", "vai mau", "mau pho bien",
                        "mau ban chay", "mau hot", "mau tieu bieu", "mau moi", "mau xe",
                        "danh sach", "co nhung mau", "co cac mau", "hien co", "xem mau",
                        "tu van vai mau", "goi y vai mau", "gioi thieu vai mau", "tu van cac mau",
                        "goi y cac mau", "gioi thieu cac mau", "cho xem mau", "mua nhieu",
                    )
                )
                and not any(has(t, b) for b in overview_exclusions)
            )
            or (
                any(
                    phrase in t
                    for phrase in (
                        "cac dong xe", "nhung dong xe", "co nhung dong xe", "co dong xe nao",
                        "cac loai xe", "nhung loai xe", "co nhung loai xe", "co loai xe nao",
                        "cac mau xe", "nhung mau xe", "co nhung mau xe",
                        "danh sach xe", "danh muc xe", "tat ca cac xe", "tat ca cac dong xe",
                        "co nhung xe nao", "co cac xe nao", "co xe gi", "ben minh co nhung xe nao",
                        "ben ban co nhung xe nao", "vinfast co nhung xe nao", "vinfast co cac dong xe nao",
                        "hien co nhung xe nao", "hien co cac xe nao", "co nhung lua chon nao",
                        "nhung dong xe ben minh", "cac dong xe ben minh", "co xe may dien nao",
                        "co nhung xe may dien nao", "cac loai xe may dien", "cac dong xe may dien",
                        "danh sach cac mau xe", "danh sach mau xe",
                        "mau nao pho bien", "nhung mau nao pho bien", "cac mau pho bien", "mau xe pho bien",
                        "mau nao ban chay", "nhung mau ban chay", "cac mau ban chay",
                        "mau xe ban chay", "mau nao tieu bieu", "mau tieu bieu",
                        "tu van cac dong xe", "goi y cac dong xe", "gioi thieu cac dong xe",
                        "tu van cac loai xe", "goi y cac loai xe", "gioi thieu cac loai xe",
                        "tu van cac mau xe", "goi y cac mau xe", "gioi thieu cac mau xe",
                    )
                )
                and not any(has(t, b) for b in overview_exclusions)
            )
            or (
                any(has(t, k) for k in ("dong xe", "loai xe", "danh muc xe", "danh sach xe", "mau xe"))
                and any(has(t, w) for w in ("co", "nhung", "cac", "tat ca", "nao", "gi", "show", "liet ke", "xem", "pho bien", "ban chay", "tu van", "goi y"))
                and not any(has(t, b) for b in overview_exclusions)
            )
        )
    )

    is_rag_safety = any(
        phrase in t
        for phrase in (
            "chong chay", "chay no", "pin co no", "pin co chay", "co no khong", "co chay khong",
            "an toan pin", "ngap nuoc", "loi nuoc", "chong nuoc", "di ngap",
            "sac qua dem", "sac ngay", "bao quan pin", "khong dung xe lau", "de pin can",
            "boc khoi", "qua nhiet", "ip67",
            "ro dien", "giat dien", "bi giat", "co giat", "phat no", "chap dien", "mui khet"
        )
    )

    if is_rag_safety:
        if model_hits:
            return result("vehicle_info", model=model_hits[0], reason="rag_safety")
        return result("vehicle_info", reason="rag_safety")

    is_battery_range_query = any(
        phrase in t
        for phrase in (
            "di duoc bao lau", "di duoc bao xa", "bao lau thi het", "bao lau het pin",
            "chay duoc bao lau", "chay duoc bao xa", "bao nhieu km thi het", "di bao lau", "chay bao lau",
            "tam chay", "tam hoat dong", "1 lan sac", "mot lan sac",
            "sac day di duoc", "sac day chay duoc", "dung duoc bao lau",
            "tuoi tho pin", "pin ben khong", "dung duoc may nam", "bao nhieu nam",
            "sac bao lau", "bao lau thi day", "thoi gian sac", "sac mat bao lau",
            "di duoc bao nhieu km", "chay duoc bao nhieu km", "di duoc may km"
        )
    ) or (
        any(w in t for w in ("pin", "sac", "xe"))
        and any(w in t for w in ("bao lau", "bao xa", "may tieng", "bao nhieu km"))
        and any(w in t for w in ("het", "di", "chay", "dung", "day"))
    )
    if is_battery_range_query:
        if model_hits:
            return result("vehicle_info", model=model_hits[0], reason="range_inquiry")
        return result("vehicle_info", reason="general_range_inquiry")

    if english and any(
        has(t, phrase)
        for phrase in (
            "what models", "what vehicle lines", "list of models", "all models",
            "which models do you have", "what motorbikes do you have", "available models"
        )
    ):
        return result("vehicle_info", reason="catalog_overview")



    is_cheapest_query = any(
        phrase in t
        for phrase in (
            "gia re", "re nhat", "thap nhat", "gia thap", "xe re", "tam gia re",
            "re o day", "re nhat o day", "re tam gia", "tiet kiem nhat", "re bao nhieu",
            "gia mem", "gia re nhat", "gia thap nhat", "xe gia re", "mau xe gia re",
            "re nhat la xe nao", "re nhat la mau nao", "xe nao re nhat", "mau nao re nhat",
            "xe nao gia re", "mau nao gia re", "gia re nhat bao nhieu", "re nhat bao nhieu",
            "re o day tam gia", "re o day gia", "re tam bao nhieu", "re nhat tam gia", "re nhat gia",
            "tam gia sao", "xe gia re o day", "re o day",
        )
    )
    if is_cheapest_query and not model_hits:
        return result("vehicle_info", reason="cheapest_vehicles")

    if is_catalog_overview:
        return result("vehicle_info", reason="catalog_overview")

    is_color_query = (
        not (has_explicit_model_word and not has_explicit_color_word)
        and (
            has_explicit_color_word
            or any(
                phrase in t
                for phrase in (
                    "mau sac", "bang mau", "tong mau", "mau son",
                    "co mau gi", "xe mau gi", "xe co mau gi", "nhung xe mau gi",
                    "goi y mau", "xem mau", "chon mau",
                )
            )
            or (
                has(t, "mau")
                and not any(has(t, m) for m in ("pho bien", "ban chay", "tieu bieu", "dong xe", "loai xe", "mau xe"))
                and (
                    any(has(t, c) for c in ("sac", "son", "bang", "tong", "nhieu mau"))
                    or (has(t, "xe") and any(has(t, w) for w in ("co mau", "mau gi", "son")))
                )
            )
        )
    )

    if is_color_query:
        if model_hits:
            return result("vehicle_info", model=model_hits[0])
        return result("vehicle_info", reason="general_colors")

    # If the customer mentions a specific catalog color (e.g. "trắng ngọc trai", "đỏ tươi", "vàng cát")
    # or asks if a color is available (e.g. "trắng ngọc trai có xe nào", "xe nào có màu đỏ"):
    if extracted.color and not model_hits:
        return result("vehicle_info", reason="color_preference", color=extracted.color)

    color_preference = any(
        phrase in t
        for phrase in (
            "mau do", "mau trang", "mau den", "mau xanh", "mau vang", "mau xam", "mau nau", "mau tim", "lavender",
            "xe mau do", "xe mau trang", "xe mau den", "xe mau xanh", "xe mau vang", "xe mau xam",
        )
    ) and any(w in t for w in ("mau", "xe", "thich", "co", "chon", "tim", "goi y"))
    if color_preference and not model_hits:
        return result("vehicle_info", reason="color_preference")

    # If the user mentions a specific catalog model and asks about it (e.g. "tư vấn cho tôi con Kinet", "tư vấn Kinet", "Flazz tư vấn thêm cho tôi mẫu này", "chi tiết Evo"):
    model_families = {plain(m).split()[0] for m in model_hits}
    if len(model_families) == 1 and not exclusion_request:
        # Check if the user is asking to compare with gasoline or another model
        is_comparing = has(t, "xang") or has(t, "so sanh")
        if not is_comparing:
            # If the user names the model specifically, treat requests regarding this model as vehicle_info:
            has_vehicle_info_intent = (
                any(has(t, x) for x in (
                    "gia", "tam chay", "bao hanh", "mau sac", "toc do", "thong tin", "bao nhieu", "mau",
                    "tu van", "chi tiet", "tim hieu", "noi them", "giai thich", "thong so", "pin", "sac",
                    "the nao", "co gi", "ra sao", "biet", "muon", "cho toi", "xem"
                ))
                or t == plain(model_hits[0])
                or t in (plain(model_hits[0]), f"xe {plain(model_hits[0])}", f"mau {plain(model_hits[0])}", f"con {plain(model_hits[0])}")
                or any(marker in t for marker in (f"xe {plain(model_hits[0])}", f"mau {plain(model_hits[0])}", f"dong {plain(model_hits[0])}", f"con {plain(model_hits[0])}"))
            )
            if has_vehicle_info_intent:
                return result("vehicle_info", model=model_hits[0], reason="catalog_model_detail")

    if any(has(t, x) for x in BUY):
        return result("recommend_vehicle")
    if sum(v is not None for v in (user, budget, km)) >= 2:
        return result("recommend_vehicle")
    if len(model_families) >= 2 or (len(model_hits) >= 2 and has(t, "so sanh")):
        return result("compare_vehicles")
    return None
