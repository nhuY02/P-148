"""API-free rule executor. The live CLI never dispatches label answers here."""
import re
from data_source import fold, value
from settings import integer, number
from budget import purchase_ceiling, ceiling_conditions


class OfflineRuntime:
    def _answer_from_labels(self, message, parsed, decision):
        from logic import render
        q = parsed['normalized_message']
        frame = decision.get("query_frame")
        if frame:
            confirmed = {condition["field"]: condition["value"]
                         for unit in frame["question_units"]
                         for condition in unit["conditions"]}
            for field, slot in (("purchase_budget", "budget_vnd"),
                                ("monthly_income", "monthly_income_vnd"),
                                ("down_payment", "down_payment_vnd"),
                                ("monthly_payment_limit", "monthly_payment_limit_vnd"),
                                ("daily_distance_km", "daily_km")):
                if field in confirmed:
                    parsed[slot] = confirmed[field]
            if ("down_payment" in confirmed or "monthly_payment_limit" in confirmed
                    or "monthly_income" in confirmed) and "purchase_budget" not in confirmed:
                # The old parser treats an unqualified money amount as a budget.
                # A verified installment/income role must not inherit that guess.
                parsed["budget_vnd"] = None
            parsed["planner_private"] = bool(set(confirmed) & {
                "purchase_budget", "monthly_income", "down_payment",
                "monthly_payment_limit", "daily_distance_km"})
        if (decision["message_type"] == "question" and not decision["intents"]
                and not self.current_vehicles and not parsed["explicit_vehicles"]
                and not re.search(r"\b(?:xe|pin|gia|sac|phanh|bao hanh|thue|mua|goi y|"
                                  r"toc do|quang duong|dong co)\b", q)
                and all(parsed.get(name) is None for name in
                        ("budget_vnd", "monthly_income_vnd", "daily_km"))):
            return self._simple("Mình chỉ hỗ trợ thông tin và tư vấn xe trong "
                                "catalog P-148. Bạn muốn hỏi về mẫu xe nào?",
                                "out_of_scope", decision)
        if (self.recommendation_active
                and decision["intents"] == ["price"]
                and parsed["budget_vnd"] is not None and not parsed["explicit_vehicles"]
                and not re.search(r"\bgia\b|bao nhieu tien|\b(?:xe|con)\s+nay\b", q)):
            # A standalone budget after a recommendation updates the shopping
            # profile, even if an older factual turn left a current vehicle.
            decision["intents"] = []
            decision["message_type"] = "profile"
        profile_update = (decision["message_type"] == "profile" and not decision["intents"]
                          and any((parsed["student"], parsed["university_student"],
                                   parsed["delivery_rider"],
                                   parsed["age_years"] is not None,
                                   parsed["budget_vnd"] is not None,
                                   parsed["monthly_income_vnd"] is not None,
                                   parsed.get("down_payment_vnd") is not None,
                                   parsed.get("monthly_payment_limit_vnd") is not None,
                                   parsed["daily_km"] is not None)))
        if profile_update and self.recommendation_active:
            decision["intents"] = ["recommendation"]
            decision["contextual_route"] = "profile_followup_recommendation"
        # Model labels are proposals. Exclude intents with no corresponding
        # typed slot when a more specific intent is already present.
        if ("recommendation" in decision["intents"] and "price" in decision["intents"]
                and not parsed["explicit_vehicles"] and not re.search(r"\bgia\b", q)):
            decision["intents"] = [i for i in decision["intents"] if i != "price"]
        if ("charging" in decision["intents"] and "spec" in decision["intents"]
                and not parsed["attribute"]):
            decision["intents"] = [i for i in decision["intents"] if i != "spec"]
        if ("price" in decision["intents"] and "overview" in decision["intents"]
                and parsed["explicit_vehicles"] and re.search(r"\bgia\b", q)):
            decision["intents"] = [i for i in decision["intents"] if i != "overview"]
        decision["multi_intent"] = len(decision["intents"]) > 1
        parsed.update({name: decision[name] for name in
                       ("message_type", "intents", "multi_intent", "needs_clarification",
                        "faq_candidate", "confidence", "usage") if name in decision})

        if parsed["unresolved_vehicle"]:
            self.current_vehicles = []
            self.current_vehicle = None
        elif parsed["explicit_vehicles"]:
            self.current_vehicles = parsed["explicit_vehicles"]
            self.current_vehicle = (self.current_vehicles[0]
                                    if len(self.current_vehicles) == 1 else None)
        if parsed["student"]:
            self.profile["student"] = True
        if parsed["university_student"]:
            self.profile["university_student"] = True
        if parsed["delivery_rider"]:
            self.profile["delivery_rider"] = True
        if parsed["age_years"] is not None:
            self.profile["age_years"] = parsed["age_years"]
        if parsed["budget_vnd"] is not None:
            amount, op, error = purchase_ceiling({**parsed, "session_budget_vnd": self.profile["budget_vnd"]},
                                                ceiling_conditions(message, parsed))
            if error is None:
                self.profile["budget_vnd"] = amount
                self.profile["budget_operator"] = op
        if parsed["monthly_income_vnd"] is not None:
            self.profile["monthly_income_vnd"] = parsed["monthly_income_vnd"]
        if parsed.get("down_payment_vnd") is not None:
            self.profile["down_payment_vnd"] = parsed["down_payment_vnd"]
        if parsed.get("monthly_payment_limit_vnd") is not None:
            self.profile["monthly_payment_limit_vnd"] = parsed["monthly_payment_limit_vnd"]
        if parsed["daily_km"] is not None:
            self.profile["daily_km"] = parsed["daily_km"]
        if parsed["too_expensive"]:
            self.price_sensitive = True
        if parsed["intents"] and "recommendation" not in parsed["intents"]:
            self.recommendation_active = False

        kind = parsed["message_type"]
        if kind == "greeting":
            if not re.fullmatch(r"\s*(xin chao|chao|hello|hi)[!?.\s]*", q):
                return self._simple("Mình chỉ hỗ trợ thông tin và tư vấn xe trong "
                                    "catalog P-148. Bạn muốn hỏi về mẫu xe nào?",
                                    "out_of_scope", decision)
            return self._simple("Xin chào! Bạn muốn hỏi thông tin xe hay muốn mình gợi ý xe?",
                                "greeting", decision)
        if kind == "profile" and not parsed["intents"]:
            details = []
            if parsed["student"]:
                details.append("bạn là học sinh")
            if parsed["university_student"]:
                details.append("bạn là sinh viên")
            if parsed["delivery_rider"]:
                details.append("bạn làm công việc giao hàng")
            if parsed["age_years"] is not None:
                details.append(f"bạn {parsed['age_years']} tuổi")
            if parsed["budget_vnd"] is not None:
                details.append(f"ngân sách tối đa {parsed['budget_vnd']:,.0f} VNĐ")
            if parsed["monthly_income_vnd"] is not None:
                details.append(f"thu nhập {parsed['monthly_income_vnd']:,.0f} VNĐ/tháng")
            if parsed.get("down_payment_vnd") is not None:
                details.append(f"tiền trả trước {parsed['down_payment_vnd']:,.0f} VNĐ")
            if parsed.get("monthly_payment_limit_vnd") is not None:
                details.append(f"mức góp tối đa {parsed['monthly_payment_limit_vnd']:,.0f} VNĐ/tháng")
            if parsed["daily_km"] is not None:
                details.append(f"quãng đường {parsed['daily_km']:g} km/ngày")
            if not details:
                return self._simple("Mình chưa ghi nhận được thông tin hồ sơ cụ thể. "
                                    "Bạn có thể cho biết ngân sách hoặc quãng đường đi mỗi ngày?",
                                    "profile_needs_detail", decision)
            next_question = (" Bạn muốn mua trả thẳng hay trả góp?"
                             if parsed["monthly_income_vnd"] is not None else
                             " Bạn muốn xem xe nào, hay cần mình gợi ý vài lựa chọn?")
            return self._simple("Mình đã ghi nhận trong phiên: " + ", ".join(details) + "."
                                + next_question,
                                "session_only", decision)
        if kind == "feedback" and not self.last_recommendations:
            return self._simple("Bạn cho biết khoảng ngân sách hoặc điểm chưa phù hợp nhé; "
                                "mình sẽ lọc lại theo catalog.", "feedback_needs_context", decision)
        if (kind == "purchase" and not parsed["explicit_vehicles"]
                and parsed["budget_vnd"] is None
                and re.search(r"\bmuon\s+mua\s+xe\b", q)):
            self.recommendation_active = True
            lead = ("Mình đã ghi nhận bạn là học sinh. " if self.profile["student"] else
                    "Mình đã ghi nhận bạn là sinh viên. " if self.profile["university_student"]
                    else "")
            return self._simple(lead + "Bạn dự kiến ngân sách mua xe bao nhiêu và muốn "
                                "trả thẳng hay trả góp? Mình sẽ lọc xe khi có mức tiền phù hợp.",
                                "needs_info", decision)
        if kind == "purchase" and re.search(r"mua xe nay|mua con nay|chot xe|dat coc",
                                             parsed["normalized_message"]):
            if len(self.current_vehicles) != 1:
                return self._simple("Bạn muốn chọn mẫu xe nào?", "purchase_needs_vehicle", decision)
            name = self.data.by_id[self.current_vehicles[0]]["name"]
            return self._simple(f"Bạn đang chọn {name}. Đây chỉ là CLI thử logic; "
                                "chưa tạo đơn mua hay yêu cầu đặt cọc. Nếu muốn, hãy xác nhận "
                                "mẫu xe và liên hệ với quy trình bán hàng thật.",
                                "purchase_handoff_dry_run", decision)

        intents = list(dict.fromkeys(parsed["intents"]))
        if kind in {"purchase", "feedback"} and "recommendation" not in intents:
            intents.append("recommendation")
        if not intents:
            intents = ["other"]
        if parsed["ambiguous_vehicle"] and any(
                i in {"price", "range", "charging", "spec", "feature", "policy", "comparison", "variants"} for i in intents):
            return self._simple("Bạn đang hỏi mẫu xe nào trong các xe vừa nhắc tới?",
                                "needs_vehicle", decision)

        previous_recommendations = list(self.last_recommendations)
        all_items, units, warnings, spans = [], [], [], []
        for position, intent in enumerate(intents[:4]):
            start = len(all_items)
            items, unit, warn = self._one(intent, message, parsed)
            all_items.extend(items)
            units.append(unit)
            spans.append((start, len(all_items), unit))
            if (intent == "variants" and unit["status"] == "grounded"
                    and len(parsed["vehicles"]) == 1):
                family = self.data.name_prefix_models(parsed["vehicles"][0])
                self.current_vehicles = [vehicle["vehicle_id"] for vehicle in family]
                self.current_vehicle = (self.current_vehicles[0]
                                        if len(self.current_vehicles) == 1 else None)
            if warn:
                warnings.append(warn)
        if kind == "feedback" and previous_recommendations == self.last_recommendations:
            all_items = [{"text": "Mình chưa tìm được lựa chọn rẻ hơn trong catalog theo thông tin hiện có. "
                                  "Bạn cho mức giá tối đa hoặc điểm chưa phù hợp để lọc lại nhé.",
                          "sources": []}]
        if len(intents) > 4:
            warnings.append("Chỉ xử lý 4 ý hỏi đầu; hãy gửi phần còn lại ở lượt sau.")
        all_items, writer_state = self._compose_label_parts(message, all_items, units, spans, kind,
                                                          previous_recommendations, warnings)
        answer, citations = render(all_items)
        return {"answer": answer, "citations": citations,
                "route": "multi" if len(units) > 1 else units[0]["route"],
                "units": units, "decision": decision, "warnings": warnings,
                "writer": writer_state,
                "mode": self.mode, "source_fingerprint": self.data.fingerprint[:12]}

    def _compose_label_parts(self, message, items, units, spans, kind, previous, warnings):
        return items, {'called': False, 'applied': False}

    def _price(self, vehicle: dict, parsed: dict) -> tuple[list[dict], list[dict], str]:
        name = vehicle["name"]

        location = parsed.get("location")
        price_type = parsed.get("price_type")
        amount = parsed.get("quoted_amount_vnd")
        if parsed.get("ask_battery_inclusion") and amount is not None:
            choices = [self.data.price(vehicle, variant, location,
                                       parsed.get("price_context") or "catalog_purchase")
                       for variant in ("purchase_with_battery", "vehicle_without_battery")]
            matches = [fact for fact in choices if fact and fact["number"] == amount]
            if len(matches) != 1:
                return ([{"text": f"{name}: chưa có dữ liệu đã xác minh khớp giá "
                           f"{amount:,.0f} VNĐ được hỏi.", "sources": []}], [], "no_evidence")
            fact = matches[0]
        else:
            fact = self.data.price(vehicle, price_type if price_type != "unspecified"
                                   else "purchase_with_battery", location,
                                   parsed.get("price_context") or "catalog_purchase")
        if not fact:
            qualifier = "giá chưa gồm pin" if price_type == "vehicle_without_battery" else "giá mua"
            context_label = {"on_road": " lăn bánh", "installment": " trả góp",
                             "promotion": " ưu đãi"}.get(parsed.get("price_context"), "")
            qualifier += context_label
            place = f" tại {location}" if location else ""
            return ([{"text": f"{name}: chưa có dữ liệu đã xác minh về {qualifier}{place}.",
                      "sources": []}], [], "no_evidence")
        items = [{"text": fact["text"], "sources": fact["sources"]}]
        budget = parsed.get("budget_vnd")
        if budget is not None:
            verdict = "trong" if fact["number"] <= budget else "vượt"
            items.append({"text": f"Giá này {verdict} ngân sách {budget:,.0f} VNĐ bạn vừa nêu.",
                          "sources": fact["sources"]})
        return items, [fact], "grounded"

    def _range(self, vehicle: dict, parsed: dict) -> tuple[list[dict], list[dict], str]:
        count = parsed.get("battery_count")
        fact = self.data.range(vehicle, count)
        if fact:
            return [{"text": fact["text"], "sources": fact["sources"]}], [fact], "grounded"
        qualifier = f" cấu hình {count} pin" if count is not None else ""
        return ([{"text": f"{vehicle['name']}: chưa có dữ liệu đã xác minh về tầm hoạt động{qualifier}.",
                  "sources": []}], [], "no_evidence")

    def _charging(self, vehicle: dict, parsed: dict) -> tuple[list[dict], list[dict], str]:
        charge_type = parsed.get("charge_type") or "unspecified"
        ask_support = bool(re.search(r"\b(?:ho tro|co the|co)\b", parsed["normalized_message"]))
        fact = self.data.charging(vehicle, charge_type, ask_support=ask_support,
                                  method=parsed.get("charge_method"))
        limit = parsed.get("duration_limit_hours")
        if fact and limit is not None and charge_type != "fast":
            # A bounded time question can be answered only from a verified duration.
            actual = vehicle.get("charging", {}).get("standard_charge_hours", {}).get("value")
            if isinstance(actual, (int, float)):
                verdict = "dưới" if actual < limit else "không dưới"
                text = f"{fact['text']}; {verdict} {limit:g} giờ."
                return [{"text": text, "sources": fact["sources"]}], [fact], "grounded"
        if fact:
            return [{"text": fact["text"], "sources": fact["sources"]}], [fact], "grounded"
        label = "sạc nhanh" if charge_type == "fast" else "sạc tiêu chuẩn"
        if parsed.get("charge_method"):
            label += f" {parsed['charge_method']}"
        return ([{"text": f"{vehicle['name']}: chưa có dữ liệu đã xác minh về {label} "
                           "cho điều kiện bạn hỏi.", "sources": []}], [], "no_evidence")

    def _recommend(self, parsed=None) -> tuple[list[dict], str]:
        self.recommendation_active = True
        ceiling = self.profile["budget_vnd"]
        if type(ceiling) is not int or ceiling <= 0:
            return ([{"text": "Bạn cho biết ngân sách mua xe tối đa lớn hơn 0 nhé?",
                      "sources": []}], "needs_info")
        parsed = parsed or {}
        picks = self.data.budget_prices(ceiling, self.profile.get("budget_operator", "<="),
                                       parsed.get("location"), battery_count=parsed.get("battery_count"))
        self.last_recommendations = [pick["vehicle_id"] for pick in picks]
        if not picks:
            return ([{"text": f"Không tìm thấy xe có giá mua gồm pin đã xác minh trong ngân sách {ceiling:,.0f} VNĐ.",
                      "sources": []}], "no_evidence")
        items = [{"text": "Lựa chọn theo giá mua gồm pin; chưa đánh giá phù hợp quãng đường hoặc nhu cầu khác.",
                  "sources": []}]
        items.extend({"text": pick["price"]["text"], "sources": pick["price"]["sources"]} for pick in picks)
        return items, "grounded"

    def _overview(self, vehicle_ids: list[str]) -> tuple[list[dict], list[dict], str]:
        if not vehicle_ids:
            return ([{"text": "Bạn muốn xem thông tin mẫu xe nào?", "sources": []}],
                    [], "needs_info")
        items, facts = [], []
        for vehicle_id in vehicle_ids:
            vehicle = self.data.by_id[vehicle_id]
            selected = [self.data.price(vehicle), self.data.range(vehicle),
                        self.data.charging(vehicle, "standard"),
                        self.data.attribute_fact(vehicle, "max_speed_kmh")]
            verified = [fact for fact in selected if fact]
            if not verified:
                items.append({"text": f"{vehicle['name']}: chưa có thông tin tổng quan đủ chứng cứ trong Data v4.",
                              "sources": []})
            for fact in verified:
                facts.append(fact)
                items.append({"text": fact["text"], "sources": fact["sources"]})
        status = ("grounded" if facts and all(item["sources"] for item in items)
                  else "partial" if facts else "no_evidence")
        return items, facts, status

    def _variants(self, vehicle_ids: list[str]) -> tuple[list[dict], list[dict], str]:
        if len(vehicle_ids) != 1:
            return ([{"text": "Bạn muốn xem các mẫu thuộc tên xe nào?", "sources": []}],
                    [], "needs_info")
        base = self.data.by_id[vehicle_ids[0]]
        models = self.data.name_prefix_models(base["vehicle_id"])
        if not models:
            return ([{"text": "Data v4 chưa có mẫu xe đang hoạt động mang tên này.",
                      "sources": []}], [], "no_evidence")
        items = [{"text": f"Các mẫu đang hoạt động mang tên {base['name']} trong Data v4:",
                  "sources": []}]
        facts = []
        for model in models:
            source_id = (model.get("source_summary") or {}).get("primary_product_source_id")
            sources = ([self.data.cite(source_id)] if source_id in self.data.sources else [])
            if not sources:
                price = self.data.price(model)
                sources = price["sources"] if price else []
            items.append({"text": f"- {model['name']}", "sources": sources})
            if sources:
                facts.append({"id": f"{model['vehicle_id']}:catalog_name",
                              "vehicle_id": model["vehicle_id"], "sources": sources})
        items.append({"text": "Bạn muốn xem thông tin hoặc so sánh mẫu nào?",
                      "sources": []})
        status = ("grounded" if len(facts) == len(models) else
                  "partial" if facts else "no_evidence")
        return items, facts, status

    def _comparison(self, vehicle_ids: list[str]) -> tuple[list[dict], list[dict], str]:
        if len(vehicle_ids) != 2:
            return ([{"text": "Bạn muốn so sánh hai mẫu xe nào?", "sources": []}],
                    [], "needs_info")
        left, right = (self.data.by_id[vehicle_id] for vehicle_id in vehicle_ids)
        left_count = value(left.get("battery_system", {}).get("commercial_default_count"))
        right_count = value(right.get("battery_system", {}).get("commercial_default_count"))

        def verified_pair(getter):
            first, second = getter(left), getter(right)
            if not first or not second:
                return None
            first_fact, first_number = first
            second_fact, second_number = second
            if (not first_fact or not second_fact
                    or not all(fact.get("sources") for fact in (first_fact, second_fact))
                    or not all(isinstance(number, (int, float)) and not isinstance(number, bool)
                               for number in (first_number, second_number))):
                return None
            return first_fact, first_number, second_fact, second_number

        criteria = [
            ("giá mua gồm pin", "VNĐ", lambda vehicle: (
                (fact, fact["number"]) if (fact := self.data.price(vehicle)) else None), None),
            ("tầm hoạt động công bố", "km", lambda vehicle: (
                (fact, fact["number"]) if (fact := self.data.range(vehicle)) else None),
             f"cấu hình {left_count:g} pin; không cam kết quãng đường thực tế"
             if isinstance(left_count, (int, float)) and left_count == right_count else False),
            ("thời gian sạc tiêu chuẩn công bố", "giờ", lambda vehicle: (
                self.data.charging(vehicle, "standard"),
                value(vehicle.get("charging", {}).get("standard_charge_hours"))),
             "điều kiện sạc theo Data v4"),
            ("tốc độ tối đa", "km/h", lambda vehicle: (
                self.data.attribute_fact(vehicle, "max_speed_kmh"),
                value(vehicle.get("performance", {}).get("max_speed_kmh"))), None),
        ]
        rows = []
        facts = []
        for label, unit, getter, condition in criteria:
            if condition is False:
                continue  # Do not compare ranges from different battery configurations.
            pair = verified_pair(getter)
            if pair is None:
                continue
            first_fact, first_number, second_fact, second_number = pair
            same = first_number == second_number
            fmt = (lambda amount: f"{amount:,.0f}" if unit == "VNĐ" else f"{amount:g}")
            qualifier = f" ({condition})" if condition else ""
            if same:
                text = (f"Giống nhau về {label}{qualifier}: {left['name']} và "
                        f"{right['name']} đều {fmt(first_number)} {unit}.")
            else:
                text = (f"Khác nhau về {label}{qualifier}: {left['name']} "
                        f"{fmt(first_number)} {unit}; {right['name']} "
                        f"{fmt(second_number)} {unit}.")
            rows.append((not same, {"text": text,
                                    "sources": first_fact["sources"] + second_fact["sources"]}))
            facts.extend((first_fact, second_fact))
        rows.sort(key=lambda row: not row[0])  # Differences first; keep catalog field order.
        items = [item for _, item in rows]
        if not items:
            items = [{"text": "Data v4 chưa có cặp thông số đủ nguồn và cùng điều kiện "
                              "để so sánh hai xe này.", "sources": []}]
        return items, facts, "grounded" if facts else "no_evidence"

    def _one(self, intent: str, message: str, parsed: dict):
        from logic import canonical, key_for
        vehicle_ids = parsed.get("vehicles", [])
        names = [self.data.by_id[v]["name"] for v in vehicle_ids if v in self.data.by_id]
        question = canonical(intent, " và ".join(names) if names else None, message, parsed)
        key = key_for(intent, parsed, message)
        parameterized = intent == "recommendation" or (
            intent == "price" and parsed.get("budget_vnd") is not None)
        facts: list[dict] = []
        items: list[dict] = []
        status = "grounded"
        if intent in {"price", "range", "charging"} and not vehicle_ids:
            prompt = ("Mình chưa tìm thấy mẫu xe bạn nêu trong catalog P-148. "
                      "Bạn muốn hỏi mẫu xe nào?" if parsed.get("unresolved_vehicle")
                      else "Bạn đang hỏi mẫu xe nào?")
            items = [{"text": prompt, "sources": []}]
            status = "needs_info"
        elif intent in {"price", "range", "charging"}:
            statuses = []
            for vehicle_id in vehicle_ids:
                vehicle = self.data.by_id[vehicle_id]
                if intent == "price":
                    part, part_facts, part_status = self._price(vehicle, parsed)
                elif intent == "range":
                    part, part_facts, part_status = self._range(vehicle, parsed)
                else:
                    part, part_facts, part_status = self._charging(vehicle, parsed)
                items.extend(part)
                facts.extend(part_facts)
                statuses.append(part_status)
            status = ("grounded" if all(s == "grounded" for s in statuses) else
                      "partial" if any(s == "grounded" for s in statuses) else "no_evidence")
            if (intent == "price" and len(facts) == len(vehicle_ids) and len(facts) >= 2
                    and re.search(r"re hon|dat hon|xe nao", parsed["normalized_message"])):
                ranked = sorted(facts, key=lambda fact: fact["number"])
                cheapest, dearest = ranked[0], ranked[-1]
                if cheapest["number"] == dearest["number"]:
                    conclusion = "Các xe có cùng mức giá đã xác minh."
                else:
                    low = self.data.by_id[cheapest["vehicle_id"]]["name"]
                    high = self.data.by_id[dearest["vehicle_id"]]["name"]
                    conclusion = f"{low} rẻ hơn {high} theo giá đã nêu."
                items.append({"text": conclusion,
                              "sources": [source for fact in facts for source in fact["sources"]]})
        elif intent == "spec" and not vehicle_ids:
            prompt = ("Mình chưa tìm thấy mẫu xe bạn nêu trong catalog P-148. "
                      "Bạn muốn hỏi mẫu xe nào?" if parsed.get("unresolved_vehicle")
                      else "Bạn đang hỏi mẫu xe nào?")
            items = [{"text": prompt, "sources": []}]
            status = "needs_info"
        elif intent == "spec" and not parsed.get("attribute"):
            items = [{"text": "Bạn muốn hỏi thông số cụ thể nào (ví dụ tốc độ tối đa "
                              "hoặc dung tích cốp)?", "sources": []}]
            status = "needs_info"
        elif intent == "spec":
            for vehicle_id in vehicle_ids:
                vehicle = self.data.by_id[vehicle_id]
                fact = self.data.attribute_fact(vehicle, parsed.get("attribute"))
                if fact:
                    facts.append(fact)
                    items.append({"text": fact["text"], "sources": fact["sources"]})
                else:
                    items.append({"text": f"{vehicle['name']}: chưa có dữ liệu đã xác minh về thông số này.",
                                  "sources": []})
            status = ("grounded" if len(facts) == len(vehicle_ids) else
                      "partial" if facts else "no_evidence")
        elif intent == "policy" and parsed.get("policy_topic"):
            if not vehicle_ids:
                items = [{"text": "Bạn đang hỏi mẫu xe nào?", "sources": []}]
                status = "needs_info"
            else:
                for vehicle_id in vehicle_ids:
                    vehicle = self.data.by_id[vehicle_id]
                    fact = self.data.policy_fact(parsed["policy_topic"], vehicle,
                                                 parsed.get("battery_count"))
                    if fact:
                        facts.append(fact)
                        items.append({"text": fact["text"], "sources": fact["sources"]})
                    else:
                        items.append({"text": f"{vehicle['name']}: chưa có dữ liệu đã xác minh về "
                                              "chính sách bạn hỏi.", "sources": []})
                status = ("grounded" if len(facts) == len(vehicle_ids) else
                          "partial" if facts else "no_evidence")
        elif intent == "feature" and parsed.get("feature") and vehicle_ids:
            for vehicle_id in vehicle_ids:
                vehicle = self.data.by_id[vehicle_id]
                fact = self.data.feature_fact(vehicle, parsed["feature"])
                if fact:
                    facts.append(fact)
                    items.append({"text": fact["text"], "sources": fact["sources"]})
                else:
                    items.append({"text": f"{vehicle['name']}: chưa có chứng cứ đủ rõ để "
                                          "khẳng định tính năng này có/không.", "sources": []})
            status = ("grounded" if len(facts) == len(vehicle_ids) else
                      "partial" if facts else "no_evidence")
        elif intent == "recommendation":
            self.recommendation_active = True
            amount, op, error = purchase_ceiling({**parsed, "session_budget_vnd": self.profile["budget_vnd"],
                "session_budget_operator": self.profile.get("budget_operator", "<=")},
                ceiling_conditions(message, parsed))
            if error:
                items, status = [{"text": error, "sources": []}], "needs_info"
            else:
                self.profile["budget_vnd"], self.profile["budget_operator"] = amount, op
                items, status = self._recommend(parsed)
        elif intent == "overview":
            items, facts, status = self._overview(vehicle_ids)
        elif intent == "comparison":
            items, facts, status = self._comparison(vehicle_ids)
        elif intent == "variants":
            items, facts, status = self._variants(vehicle_ids)
        else:
            vehicle_id = vehicle_ids[0] if len(vehicle_ids) == 1 else None
            related = self.data.related(parsed["normalized_message"], vehicle_id, limit=integer("P148_RAG_RELATED_LIMIT", 2, 0, 10))
            if intent == "safety":
                label = "Data v4 chưa có chứng cứ trực tiếp để xác nhận xe 'chống cháy'."
            elif intent == "feature":
                label = "Data v4 chưa có chứng cứ đủ rõ để khẳng định tính năng này có/không."
            else:
                label = "Data v4 chưa có chứng cứ đủ rõ để kết luận câu hỏi này."
            items = [{"text": label, "sources": []}]
            for row in related:
                items.append({"text": "Đoạn dữ liệu liên quan (chưa phải đáp án trực tiếp): "
                                      + row["text"], "sources": row["sources"]})
            status = "partial" if related else "no_evidence"

        # New FAQ writes require the public QueryFrame + validated writer path.
        # Legacy/offline answers remain usable but do not create schema1 rows.
        return items, {"intent": intent, "route": "needs_info" if intent == "recommendation" and status == "needs_info"
                       else "computed" if parameterized else "source_lookup",
                       "canonical_question": question, "status": status, "faq_key": key[:12]}, None
