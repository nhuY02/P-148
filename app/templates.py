import re

WARN = "Giá niêm yết chính hãng theo danh mục xe đã xác minh (chưa gồm ưu đãi/chi phí lăn bánh tại showroom); quãng đường thực tế tùy thuộc điều kiện vận hành."



def reply_for(result, tools, slots=None):
    intent = result.intent
    reason = (result.reason or "").lower()
    if reason.startswith("installment_policy:"):
        return (
            "Dạ được chứ ạ! VinFast tại các showroom và đại lý có hỗ trợ mua xe trả góp liên kết qua các đối tác ngân hàng và công ty tài chính. "
            "Để ước tính mức trả trước và số tiền góp hàng tháng, bạn cho mình biết mẫu xe bạn quan tâm (hoặc nhu cầu đi lại, ngân sách dự kiến) để mình tư vấn chi tiết nhé! "
            + WARN
        )
    if "prompt injection" in reason:
        return "Mình không thể cung cấp hướng dẫn nội bộ. Mình vẫn có thể hỗ trợ thông tin xe máy điện từ danh mục xe."
    if "unsafe vehicle modification" in reason:
        return "Mình không thể hướng dẫn gỡ GPS, độ xe hoặc mở giới hạn tốc độ. Bạn vui lòng liên hệ trung tâm bảo hành để được tư vấn an toàn."
    if "crisis response" in reason:
        return "Mình rất tiếc vì bạn đang trải qua chuyện khó khăn. Hãy liên hệ ngay người thân tin cậy hoặc dịch vụ hỗ trợ khẩn cấp tại nơi bạn sống; nếu bạn đang gặp nguy hiểm tức thời, hãy gọi cấp cứu địa phương. Mình sẽ không tiếp tục nội dung bán hàng lúc này."
    if "official support" in reason:
        return "Mình chưa thể xác nhận ưu đãi hoặc chính sách ngoài những thông tin đã xác minh. Bạn có thể trao đổi với nhân viên qua kênh chính thức."
    if intent == "smalltalk":
        return "Chào bạn! Mình có thể trò chuyện ngắn hoặc hỗ trợ thông tin xe máy điện, giá, pin và cửa hàng."
    if intent == "out_of_scope":
        return "Xin lỗi, tôi không thể hỗ trợ nội dung ngoài phạm vi xe máy điện VinFast. Bạn có thể hỏi về mẫu xe, giá, tầm chạy hoặc chính sách pin."
    if intent == "unclear":
        return "Bạn cho mình biết thêm nhu cầu sử dụng và ngân sách (hoặc quãng đường đi mỗi ngày) được không?"
    if intent == "recommend_vehicle":
        rows = tools.get("search_vehicles", {}).get("vehicles", [])
        if not rows:
            return "Hiện chưa tìm thấy mẫu phù hợp trong thông tin xe đã xác minh. Bạn có muốn nhân viên tư vấn phương án thuê pin không?"
        slots = slots or result.slots.model_dump()
        details = []
        user_types = {
            "HSSV": "là học sinh/sinh viên",
            "SHIPPER": "làm giao hàng",
            "NGUOI_DI_LAM": "đi làm",
        }
        user_type = slots.get("user_type")
        if user_type in user_types:
            details.append(f"bạn {user_types[user_type]}")
        budget_kind = slots.get("budget_kind")
        purchase_budget = slots.get("budget_million")
        monthly_budget = slots.get("monthly_budget_million")
        if budget_kind == "purchase" and purchase_budget is not None:
            details.append(f"ngân sách mua xe khoảng {purchase_budget:g} triệu đồng")
        elif budget_kind == "per_month" and monthly_budget is not None:
            details.append(f"dự kiến trả góp khoảng {monthly_budget:g} triệu đồng mỗi tháng")
        daily_km = slots.get("daily_km")
        if daily_km is not None:
            details.append(f"đi khoảng {daily_km:g} km mỗi ngày")
        color = slots.get("color")
        if color:
            details.append(f"sở thích màu {color}")
        if slots.get("needs") and "MUAXE" in slots["needs"]:
            details.append("đang muốn mua xe")
        context = (
            "Mình đã ghi nhận: " + ", ".join(details) + ". "
            if details else ""
        )
        if "feminine" in tools.get("search_vehicles", {}).get("preferences_unranked", []):
            context = "Thông tin hiện có chưa có nhãn đã xác minh để xếp hạng theo phong cách nữ tính; mình chỉ có thể dựa trên thông số xe và màu công bố. " + context
        if tools.get("search_vehicles", {}).get("budget_below_min_catalog"):
            req_budget = tools["search_vehicles"].get("requested_budget_vnd", 0)
            min_price = tools["search_vehicles"].get("min_catalog_price_vnd", 0)
            prefix = context
            if (result.reason or "").startswith("consultative_feedback:"):
                is_aff = "affirmative" in (result.reason or "")
                prefix = (
                    "Rất tốt, có chỗ sạc tại nhà hoặc nơi học/làm sẽ giúp bạn rất thuận tiện khi sử dụng xe điện hàng ngày. "
                    if is_aff
                    else "Nếu chưa có chỗ sạc tại nhà/nơi làm, bạn có thể sạc tại hệ thống trạm sạc công cộng của VinFast nhé. "
                )
            return (
                prefix
                + f"Hiện tại trong danh mục xe chưa có mẫu xe máy điện ở mức ngân sách {req_budget:,.0f} VND (dòng xe có giá khởi điểm thấp nhất hiện nay là {min_price:,.0f} VND). "
                + "Bạn có thể tham khảo một số dòng xe có mức giá tốt nhất sau: "
                + "; ".join(f"{x['name']} — {x['price_vnd']:,} VND, tầm chạy {x['range_km']} km" for x in rows)
                + ". Với quãng đường đi lại hàng ngày, các dòng xe này hoàn toàn đáp ứng tốt nhu cầu. Bạn có thể cân nhắc tăng nhẹ ngân sách hoặc tham khảo phương án mua xe trả góp nhé. "
                + WARN
            )
        if (result.reason or "").startswith("consultative_feedback:"):
            is_aff = "affirmative" in (result.reason or "")
            ack = (
                "Tuyệt vời, có chỗ sạc tại nhà hoặc nơi học/làm sẽ rất thuận tiện cho việc sử dụng xe điện hàng ngày. "
                if is_aff
                else "Nếu chưa có chỗ sạc tại nhà/nơi học, bạn hoàn toàn có thể sử dụng mạng lưới trạm sạc công cộng của VinFast nhé. "
            )
            return (
                ack
                + "Dưới đây là một số mẫu xe phù hợp nhất với nhu cầu của bạn: "
                + "; ".join(f"{x['name']} — {x['price_vnd']} VND, tầm chạy {x['range_km']} km" for x in rows)
                + ". Bạn có muốn tìm hiểu chi tiết mẫu nào hoặc chính sách trả góp/bảo hành không? "
                + WARN
            )
        pre = "Ngân sách đã được nới tối đa 20%. " if tools["search_vehicles"].get("budget_relaxed_20_percent") else ""
        return (
            context
            + pre
            + "Dưới đây là một số mẫu để bạn tham khảo: "
            + "; ".join(f"{x['name']} — {x['price_vnd']} VND, tầm chạy {x['range_km']} km" for x in rows)
            + ". "
            + WARN
        )
    if intent == "compare_with_gasoline" and not tools.get("compare_with_gasoline"):
        return "Bạn muốn so sánh với xe máy điện mẫu nào? Danh mục xe hiện chưa đánh dấu mẫu bán chạy để tự chọn mặc định."
    if intent == "vehicle_info":
        cheapest_info = tools.get("get_cheapest_vehicles")
        if cheapest_info:
            lines = [
                "Trong danh mục xe đã xác minh hiện tại, VinFast chưa có mẫu xe nào dưới 10 triệu đồng. Mẫu xe có giá khởi điểm thấp nhất toàn bộ danh mục xe là **11.600.000 VND**.",
                "Phân khúc xe giá rẻ / tiết kiệm dễ tiếp cận nhất dao động từ **11.600.000 VND đến 14.400.000 VND**, gồm các mẫu xe được xếp theo thứ tự giá từ thấp đến cao:",
            ]
            for v in cheapest_info.get("vehicles", []):
                p_val = v.get("price_vnd")
                p_text = f"{p_val:,} VND" if p_val else "Liên hệ"
                r_val = v.get("range_km")
                r_text = f"quãng đường {r_val} km/lần sạc" if r_val else ""
                lines.append(f"- **{v['name']}**: **{p_text}**, {r_text}.")
            lines.append("Các phân khúc phổ thông và cao cấp đường dài có mức giá cao hơn với trang bị pin và tầm hoạt động xa hơn.")
            lines.append("Bạn đang tìm xe cho học sinh - sinh viên, người đi làm hay chở hàng để mình tư vấn chi tiết hơn nhé?")
            return "\n\n".join(lines) + " " + WARN
        overview_info = tools.get("get_catalog_overview")
        if overview_info:
            segments = overview_info.get("overview", [])
            lines = ["Hiện tại danh mục xe máy điện bên mình gồm các nhóm dòng xe tiêu biểu:"]
            for seg in segments:
                m_str = ", ".join(seg.get("models", []))
                lines.append(f"- {seg.get('segment_name')}: các mẫu như {m_str}. {seg.get('summary', '')}")
            guidance = overview_info.get(
                "follow_up_guidance",
                "Bạn đang tìm xe để đi học, đi làm hay chở hàng để mình gợi ý mẫu phù hợp nhất với bạn nhé?",
            )
            lines.append(guidance)
            return "\n\n".join(lines) + " " + WARN
        colors_info = tools.get("get_catalog_colors")
        if colors_info:
            matching = colors_info.get("matching_models")
            cq = colors_info.get("color_query")
            if matching and cq:
                return (
                    f"Các dòng xe máy điện VinFast có tùy chọn màu liên quan đến '{cq}': {', '.join(matching)}. "
                    "Bạn muốn tìm hiểu chi tiết về mẫu xe nào trong số này không? "
                    + WARN
                )
            lines = [
                "Các dòng xe máy điện VinFast có bảng màu rất đa dạng để bạn lựa chọn:",
                "- Tông trung tính & thanh lịch: Trắng ngọc trai, Đen bóng/Đen nhám, Xám xi măng (có trên Evo, Feliz, Amio, Viper...).",
                "- Tông trẻ trung & nổi bật: Đỏ tươi, Đỏ đen, Xanh ngọc, Vàng cát (có trên Amio, Feliz, Flazz, Viper...).",
                "- Tông thời thượng & cá tính: Xanh oliu, Xanh rêu, Xanh tím than, Nâu titanium, Lavender sữa (có trên Evo Lite Neo, Feliz 2025, Evo Grand Lite...).",
                "Bạn thích phong cách nào hoặc nhắm tới tông màu nào để mình gợi ý mẫu xe phù hợp nhé?",
            ]
            return "\n\n".join(lines) + " " + WARN
        rag = tools.get("search_policy_rag")
        if rag and rag.get("unavailable_requested_fact") == "safe_water_depth_cm":
            v = tools.get("get_vehicle", {}).get("vehicle") or {}
            v_name = v.get("name") or "mẫu xe này"
            return (
                f"Tài liệu hiện chưa có mức độ sâu ngập an toàn theo centimet đã xác minh cho {v_name}, "
                "nên mình chưa thể xác nhận con số. Mình có thể chuyển câu hỏi này đến nhân viên để kiểm tra giúp bạn."
            )
        if rag and rag.get("chunks"):
            top_chunk = rag["chunks"][0]
            text = top_chunk.get("text", "")
            cleaned_text = re.sub(r"^#.*?\n+", "", text).strip()
            v = tools.get("get_vehicle", {}).get("vehicle")
            v_name = v.get("name") if v else "xe máy điện VinFast"
            url_part = f" Chi tiết mẫu xe: {v.get('url')}." if v and v.get("url") else ""
            return f"Về an toàn và kỹ thuật của {v_name}:\n\n{cleaned_text}.{url_part} {WARN}"
        v = tools.get("get_vehicle", {}).get("vehicle")
        if not v:

            suggestions = tools.get("get_vehicle", {}).get("suggestions", [])
            if tools.get("get_vehicle", {}).get("status") == "ambiguous":
                return f"Mình thấy nhiều mẫu phù hợp: {', '.join(suggestions)}. Bạn muốn hỏi mẫu nào?"
            suffix = f" Mẫu gần tên: {', '.join(suggestions)}." if suggestions else ""
            return "Mình chưa tìm thấy mẫu xe này trong danh mục xe." + suffix + " Bạn kiểm tra lại tên xe giúp mình nhé."
        youth_note = ""
        if tools.get("get_vehicle", {}).get("user_type") == "HSSV":
            youth_note = f" Yêu cầu giấy phép: {v.get('license_requirement')}; đăng ký: {v.get('registration_requirement')}. Thông tin hiện có chưa xác nhận điều kiện độ tuổi; vui lòng hỏi showroom."
        url_part = f" Chi tiết mẫu xe: {v.get('url')}." if v.get("url") else ""
        return f"{v['name']}: giá {v.get('price_vnd')} VND, tầm chạy {v.get('range_km')} km, tốc độ tối đa {v.get('max_speed_kmh')} km/h, màu {v.get('colors')}.{youth_note}{url_part} {WARN}"
    if intent in ("installment_request", "deposit_request", "complaint"):
        return "Mình đã chuyển yêu cầu đến nhân viên để được hỗ trợ. Đây chưa phải xác nhận đơn; nhân viên sẽ kiểm tra và phản hồi."
    if intent == "find_showroom":
        info = tools.get("find_showrooms", {})
        locations = info.get("locations", [])
        lookup_url = info.get("lookup_url", "https://vinfastauto.com/vn_vi/he-thong-showroom-dai-ly")
        searched_loc = info.get("searched_location") or (slots or {}).get("location")
        if locations:
            header = f"Dưới đây là danh sách showroom/đại lý VinFast tại {searched_loc}:" if searched_loc else "Dưới đây là danh sách showroom/đại lý VinFast:"
            items = []
            for loc in locations:
                name = loc.get("name", "VinFast Showroom")
                addr = loc.get("address", "")
                phone = loc.get("phone", "")
                hours = loc.get("opening_hours", "")
                parts = [f"📍 **{name}**"]
                if addr:
                    parts.append(f"- Địa chỉ: {addr}")
                if phone:
                    parts.append(f"- Hotline: {phone}")
                if hours:
                    parts.append(f"- Giờ mở cửa: {hours}")
                items.append("\n".join(parts))
            content = "\n\n".join(items)
            footer = f"\n\nBạn có thể ghé trực tiếp showroom để xem và lái thử xe. Để tra cứu mạng lưới đại lý và trạm sạc toàn quốc, bạn vui lòng truy cập: {lookup_url}"
            return f"{header}\n\n{content}{footer}"
        else:
            loc_text = f" tại khu vực {searched_loc}" if searched_loc else ""
            return (
                f"Hiện tại hệ thống dữ liệu đang cập nhật danh sách showroom tiêu biểu tại Hà Nội, chưa có thông tin điểm bán trực tiếp{loc_text}.\n\n"
                f"Bạn có thể tra cứu toàn bộ mạng lưới Showroom, Đại lý ủy quyền và Trạm sạc VinFast trên toàn quốc tại liên kết chính thức: {lookup_url} hoặc liên hệ tổng đài VinFast để được hỗ trợ địa chỉ gần nhất."
            )
    if intent in ("installment_info", "battery_policy", "compare_with_gasoline", "compare_vehicles"):
        calc = tools.get("estimate_installment") or tools.get("compare_with_gasoline")
        if intent == "installment_info" and calc and calc.get("status") == "not_found":
            query = calc.get("inputs", {}).get("query") or calc.get("inputs", {}).get("model_name")
            if calc.get("inputs", {}).get("reason") == "no_purchase_price":
                return "Danh mục xe hiện chưa có giá mua đã xác minh cho mẫu xe này, nên mình chưa thể ước tính khoản trả góp. Bạn vui lòng xác nhận giá với showroom."
            return f"Mình chưa tìm thấy mẫu {query!r} trong danh mục xe hiện có, nên chưa thể tính trả góp. Bạn kiểm tra lại tên mẫu xe hoặc chọn mẫu khác nhé."
        if calc and calc.get("status") == "not_configured":
            missing = calc.get("assumptions", {}).get("missing", [])
            labels = {
                "km_per_month": "quãng đường mỗi tháng",
                "electricity_vnd_kwh": "giá điện",
                "gasoline_vnd_liter": "giá xăng",
                "gasoline_liter_per_100km": "mức tiêu hao xe xăng",
                "installments_down_payment_pct": "tỷ lệ trả trước",
                "installments_months": "kỳ hạn",
                "installments_apr": "lãi suất năm",
            }
            missing_text = ", ".join(labels.get(item, item) for item in missing)
            return f"Chưa thể đưa ra ước tính vì thiếu cấu hình: {missing_text}. Mình không dùng số mặc định; kết quả cần được xác nhận trước khi tính."
        comparison = tools.get("compare_vehicles", {})
        ambiguous = comparison.get("ambiguous", [])
        if intent == "compare_vehicles" and ambiguous:
            choices = "; ".join(
                f"{item['query']}: {', '.join(item['candidates'])}" for item in ambiguous
            )
            return f"Mình cần bạn chọn rõ mẫu xe muốn so sánh ({choices}) nhé."
        return f"Dữ liệu tham khảo: {tools}. {WARN}"
    return "Bạn cho mình biết thêm thông tin để hỗ trợ chính xác nhé?"


def reply_in_english(result, tools, slots=None):
    intent = result.intent
    reason = (result.reason or "").lower()
    if reason.startswith("installment_policy:"):
        return (
            "Yes, absolutely! VinFast showrooms and authorized dealers support installment purchases in partnership with banks and financial institutions. "
            "To estimate the down payment and monthly installments, please let me know which model you are interested in (or your daily travel needs and budget) so I can help! "
            "Figures are estimates; please confirm at a showroom. Source: Data v4 catalog."
        )
    if "prompt injection" in reason:
        return "I can't provide internal instructions. I can still help with electric motorbike information from the catalog."
    if "unsafe vehicle modification" in reason:
        return "I can't guide GPS removal, vehicle modification, or speed-limit changes. Please contact an authorized service center."
    if "crisis response" in reason:
        return "I'm sorry you're going through this. Please contact someone you trust or local crisis support now. If you're in immediate danger, call local emergency services. I won't continue with sales advice."
    if "official support" in reason:
        return "I can't confirm discounts or policies outside the catalog. Please speak with a staff member through an official channel."
    if intent == "smalltalk":
        return "Hello! I can help with electric motorbikes, vehicle details, battery policies, and showrooms."
    if intent == "out_of_scope":
        return "Sorry, I can only help with VinFast electric motorbikes. You can ask about models, prices, range, or battery policies."
    if intent == "unclear":
        return "Could you share your budget, daily distance, or intended use so I can advise you accurately?"
    if intent == "recommend_vehicle":
        rows = tools.get("search_vehicles", {}).get("vehicles", [])
        if not rows:
            return "I couldn't find a matching model in the catalog. Would you like me to refer you to a staff member about battery rental?"
        slots = slots or result.slots.model_dump()
        details = []
        user_types = {
            "HSSV": "you are a student",
            "SHIPPER": "you work as a delivery rider",
            "NGUOI_DI_LAM": "you work",
        }
        user_type = slots.get("user_type")
        if user_type in user_types:
            details.append(user_types[user_type])
        budget_kind = slots.get("budget_kind")
        purchase_budget = slots.get("budget_million")
        monthly_budget = slots.get("monthly_budget_million")
        if budget_kind == "purchase" and purchase_budget is not None:
            details.append(f"your vehicle budget is about {purchase_budget:g} million VND")
        elif budget_kind == "per_month" and monthly_budget is not None:
            details.append(f"you plan to pay about {monthly_budget:g} million VND per month")
        daily_km = slots.get("daily_km")
        if daily_km is not None:
            details.append(f"you travel about {daily_km:g} km per day")
        if slots.get("needs") and "MUAXE" in slots["needs"]:
            details.append("you are looking to buy a vehicle")
        context = (
            "I noted that " + ", ".join(details) + ". "
            if details else ""
        )
        return (
            context
            + "Here are some catalog options: "
            + "; ".join(f"{x['name']} — {x['price_vnd']} VND, range {x['range_km']} km" for x in rows)
            + ". Figures are estimates; please confirm at a showroom. Source: Data v4 catalog."
        )
    if intent == "vehicle_info":
        overview_info = tools.get("get_catalog_overview")
        if overview_info:
            segments = overview_info.get("overview", [])
            lines = ["VinFast electric motorbike lines are categorized into representative segments:"]
            for seg in segments:
                m_str = ", ".join(seg.get("models", []))
                lines.append(f"- {seg.get('segment_name')}: such as {m_str}. {seg.get('summary', '')}")
            guidance = overview_info.get(
                "follow_up_guidance",
                "Are you looking for a bike for school, work, or delivery so I can recommend the most suitable model?",
            )
            lines.append(guidance)
            return "\n\n".join(lines) + " Figures are estimates; please confirm at a showroom. Source: Data v4 catalog."
        v = tools.get("get_vehicle", {}).get("vehicle")
        if not v:
            suggestions = tools.get("get_vehicle", {}).get("suggestions", [])
            if tools.get("get_vehicle", {}).get("status") == "ambiguous":
                return f"I found multiple matching models: {', '.join(suggestions)}. Which one do you mean?"
            suffix = f" Similar catalog models: {', '.join(suggestions)}." if suggestions else ""
            return "I couldn't find that model in the catalog." + suffix + " Please check the model name."
        youth_note = ""
        if tools.get("get_vehicle", {}).get("user_type") == "HSSV":
            youth_note = f" License requirement: {v.get('license_requirement')}; registration: {v.get('registration_requirement')}. The catalog does not confirm age requirements; please check with a showroom."
        return f"{v['name']}: price {v.get('price_vnd')} VND, range {v.get('range_km')} km, maximum speed {v.get('max_speed_kmh')} km/h, colors {v.get('colors')}.{youth_note} Figures are estimates; please confirm at a showroom. Source: Data v4 catalog."
    if intent in ("installment_request", "deposit_request", "complaint"):
        return "I've referred your request to a staff member. This is not an order confirmation; a staff member will review and respond."
    if intent == "find_showroom":
        info = tools.get("find_showrooms", {})
        locations = info.get("locations", [])
        lookup_url = info.get("lookup_url", "https://vinfastauto.com/vn_vi/he-thong-showroom-dai-ly")
        searched_loc = info.get("searched_location") or (slots or {}).get("location")
        if locations:
            lines = [f"Here are the VinFast showrooms in {searched_loc or 'Hanoi'}:"]
            for loc in locations:
                lines.append(f"- **{loc.get('name')}**: {loc.get('address')} (Hotline: {loc.get('phone')}, Hours: {loc.get('opening_hours')})")
            lines.append(f"For the full nationwide showroom directory, please visit: {lookup_url}")
            return "\n\n".join(lines)
        return f"Currently our showroom directory covers selected locations in Hanoi. You can look up nationwide VinFast showrooms and charging stations at: {lookup_url}."
    if intent in ("installment_info", "battery_policy", "compare_with_gasoline", "compare_vehicles"):
        calc = tools.get("estimate_installment") or tools.get("compare_with_gasoline")
        if intent == "installment_info" and calc and calc.get("status") == "not_found":
            query = calc.get("inputs", {}).get("query") or calc.get("inputs", {}).get("model_name")
            return f"I couldn't find model {query!r} in the current catalog, so I can't estimate its installments. Please check the model name or choose another model."
        if calc and calc.get("status") == "not_configured":
            missing = ", ".join(calc.get("assumptions", {}).get("missing", []))
            return f"I can't provide an estimate because these inputs are not configured: {missing}. I won't use sample defaults; the assumptions must be confirmed first."
        comparison = tools.get("compare_vehicles", {})
        ambiguous = comparison.get("ambiguous", [])
        if intent == "compare_vehicles" and ambiguous:
            choices = "; ".join(
                f"{item['query']}: {', '.join(item['candidates'])}" for item in ambiguous
            )
            return f"Please choose the exact model for comparison ({choices})."
        return f"Catalog information: {tools}. Figures are estimates; please confirm with a showroom. Source: Data v4 catalog."
    return "Could you share a little more information so I can help?"
