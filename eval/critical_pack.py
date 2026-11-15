"""Small live gate; these fixtures are never imported by application code."""
from eval.chat_mock_plans import plan

CRITICAL = [
    ("Critical facts", [("Flazz Max đi được bao xa và chạy tối đa bao nhiêu?", plan("vehicle_lookup", vehicle_names=["Flazz Max"]))], "critical"),
    ("Critical memory", [
        ("Tôi cần xe đi làm 30 km mỗi ngày, ngân sách 30 triệu, nhà có chỗ sạc. Cho tôi ba lựa chọn.", plan("recommend_vehicle", purpose="commute", daily_km=30, budget=30_000_000, charging_access=True)),
        ("Vì sao không chọn con thứ hai?", plan("objection", ordinal=2, dialogue_act="ask_why")),
        ("Tăng thêm 5 triệu thì sao?", plan("recommend_vehicle", budget_delta=5_000_000)),
        ("Vậy ngân sách hiện tại của tôi bao nhiêu?", plan("objection")),
        ("Amio S2 có đủ cho quãng đường ngày tôi vừa nói không?", plan("vehicle_lookup", vehicle_names=["Amio S2"])),
    ], "critical"),
    ("Critical provenance", [
        ("Feliz 2025 giá bao nhiêu?", plan("vehicle_lookup", vehicle_names=["Feliz 2025"])),
        ("Có mẫu rẻ hơn không, tôi vẫn chưa chốt ngân sách?", plan("recommend_vehicle", preferences=["minimize_purchase_price"], preliminary=True)),
    ], "critical"),
    ("Critical configurations", [("So sánh Kinet và Viper về giá kèm pin và quãng đường; nếu lắp đủ pin thì khác gì?", plan("compare_vehicle", vehicle_names=["Kinet", "Viper"]))], "critical"),
    ("Critical finance", [("Tôi có 10 triệu trả trước, phần còn lại trả góp được không?", plan("installment", down_payment_vnd=10_000_000))], "critical"),
    ("Critical unknown", [("Kinet đi ngập 50 cm có an toàn không?", plan("unsupported_fact", vehicle_names=["Kinet"]))], "critical"),
    ("Critical objection", [
        ("Tôi thấy xe điện bất tiện hơn xe xăng, nhất là sạc.", plan("objection")),
        ("Nhà có chỗ sạc nhưng tôi không muốn sạc hàng ngày.", plan("objection", charging_access=True, preferences=["avoid_frequent_charging"])),
    ], "critical"),
    ("Critical distance", [
        ("Tôi đi làm, có 30 triệu, sạc tại nhà. Tôi chưa nói quãng đường.", plan("recommend_vehicle", purpose="commute", budget=30_000_000, charging_access=True)),
        ("Cộng cả lượt đi lẫn lượt về thì tầm ba chục cây một ngày.", plan("recommend_vehicle", daily_km=30)),
    ], "critical"),
]
