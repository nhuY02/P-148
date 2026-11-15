"""Expected semantic plans for acceptance fixtures ONLY, never imported by runtime.

These mocks test execution after understanding; they do not test Vietnamese NLU.
"""
def plan(intent, **kwargs):
    return {"intent": intent, **kwargs}


INDEPENDENT = [
    plan("browse_catalog"),
    plan("recommend_vehicle"),
    plan("recommend_vehicle", purpose="commute", daily_km=25),
    plan("recommend_vehicle", budget=20_000_000),
    plan("recommend_vehicle", budget=30_000_000, purpose="commute", daily_km=35, charging_access=True),
    plan("recommend_vehicle", purpose="commute"),
    plan("recommend_vehicle", purpose="delivery", preferences=["delivery_use"]),
    plan("objection", charging_access=False),
    plan("unsupported_fact"),
    plan("recommend_vehicle", preferences=["passenger_use"]),
    plan("browse_catalog", catalog_operation="count"),
    plan("browse_catalog"),
    plan("browse_catalog", catalog_operation="cheapest"),
    plan("browse_catalog", catalog_operation="price_range", max_price=20_000_000),
    plan("browse_catalog", catalog_operation="price_range", min_price=25_000_000, max_price=30_000_000),
    plan("vehicle_lookup", vehicle_names=["Evo"]),
    plan("vehicle_lookup", vehicle_names=["Kinet"]),
    plan("vehicle_lookup", vehicle_names=["Feliz II"]),
    plan("vehicle_lookup", vehicle_names=["Evo"]),
    plan("vehicle_lookup", vehicle_names=["Viper"]),
    plan("vehicle_lookup", vehicle_names=["ZGoo"]),
    plan("vehicle_lookup", vehicle_names=["Flazz Max"]),
    plan("compare_vehicle", vehicle_names=["Evo Grand Limited", "Evo"]),
    plan("browse_catalog", catalog_operation="longest_range"),
    plan("browse_catalog", catalog_operation="value"),
    plan("recommend_vehicle", budget=30_000_000, daily_km=30),
    plan("recommend_vehicle", purpose="commute", daily_km=20, preferences=["minimize_purchase_price"]),
    plan("recommend_vehicle", preferences=["prioritize_range"]),
    plan("recommend_vehicle", budget=35_000_000, preferences=["avoid_frequent_charging"]),
    plan("recommend_vehicle", preferences=["balanced"]),
    plan("compare_vehicle", vehicle_names=["Evo", "Feliz"]),
    plan("recommend_vehicle", purpose="commute", daily_km=15),
    plan("objection", preferences=["long_term_use"]),
    plan("objection"),
    plan("recommend_vehicle", budget=30_000_000),
    plan("compare_vehicle", vehicle_names=["Evo", "Feliz II"]),
    plan("compare_vehicle", budget=30_000_000, use_shortlist=True),
    plan("compare_vehicle", daily_km=30),
    plan("compare_vehicle", use_shortlist=True),
    plan("compare_vehicle", use_shortlist=True),
    plan("calculate_cost"),
    plan("calculate_cost", daily_km=30),
    plan("calculate_cost"),
    plan("calculate_cost"),
    plan("objection", daily_km=10),
    plan("charging_advice"),
    plan("charging_advice", use_focus=True),
    plan("charging_advice"),
    plan("policy_qa"),
    plan("policy_qa"),
    plan("policy_qa"),
    plan("policy_qa"),
    plan("installment", down_payment_vnd=10_000_000),
    plan("installment", months=12),
    plan("store_locator"),
    plan("purchase_next_step", vehicle_names=["Evo"]),
    plan("purchase_next_step"),
    plan("compare_vehicle", use_shortlist=True),
    plan("objection"),
    plan("objection"),
]
SCENARIOS = {
    "A": [
        plan("recommend_vehicle", purpose="commute"),
        plan("recommend_vehicle", budget=30_000_000),
        plan("recommend_vehicle", daily_km=30),
        plan("recommend_vehicle", charging_access=True, charging_mode="home"),
        plan("recommend_vehicle", use_shortlist=True),
        plan("compare_vehicle", ordinal=2, use_shortlist=True, dialogue_act="ask_why"),
        plan("recommend_vehicle", budget_delta=5_000_000),
        plan("recommend_vehicle", dialogue_act="ask_why"),
        plan("store_locator"),
    ],
    "B": [
        plan("objection"),
        plan("objection", preferences=["avoid_frequent_charging"]),
        plan("objection", charging_access=True, preferences=["avoid_frequent_charging"]),
        plan("recommend_vehicle"),
        plan("objection"),
        plan("recommend_vehicle", preferences=["minimize_purchase_price", "avoid_frequent_charging"]),
        plan("objection", use_focus=True),
        plan("objection", use_focus=True),
    ],
    "C": [
        plan("browse_catalog"),
        plan("vehicle_lookup", vehicle_names=["Kinet"]),
        plan("vehicle_lookup", vehicle_names=["Kyo"]),
        plan("vehicle_lookup", vehicle_names=["Viper"]),
        plan("compare_vehicle", vehicle_names=["Kinet", "Viper"]),
        plan("recommend_vehicle"),
    ],
    "D": [
        plan("unsupported_fact", use_focus=True),
        plan("unsupported_fact", vehicle_names=["Kinet"]),
        plan("unsupported_fact", use_focus=True),
        plan("unsupported_fact", use_focus=True),
        plan("unsupported_fact", use_focus=True),
    ],
}


# Context makes short answers well-defined; these are test inputs, not runtime rules.
PARAPHRASES = []
for index, message in enumerate(["tầm ba chục", "tôi cố tối đa khoảng 30tr", "không muốn vượt quá ba mươi triệu"], 1):
    PARAPHRASES.append((f"P{index:02}", [
        ("Tôi đi làm 30 km/ngày, nhà sạc được. Tôi chưa nói ngân sách.", plan("recommend_vehicle", purpose="commute", daily_km=30, charging_access=True)),
        (message, plan("recommend_vehicle", budget=30_000_000)),
    ], {"budget": 30_000_000}))
for index, message in enumerate(["mỗi ngày tầm 30 cây", "cả đi cả về chắc khoảng 30km", "ngày thường tôi chạy cỡ ba chục cây"], 4):
    PARAPHRASES.append((f"P{index:02}", [
        ("Tôi cần xe đi làm, tối đa 30 triệu, nhà có chỗ sạc. Chưa nói quãng đường.", plan("recommend_vehicle", purpose="commute", budget=30_000_000, charging_access=True)),
        (message, plan("recommend_vehicle", daily_km=30)),
    ], {"daily_km": 30}))
for index, message in enumerate(["nghĩ tới chuyện cắm sạc là tôi thấy phiền", "tôi không muốn cứ vài hôm lại lo pin", "charging là thứ làm tôi lăn tăn nhất"], 7):
    PARAPHRASES.append((f"P{index:02}", [
        ("Tôi đang cân nhắc mua xe điện.", plan("recommend_vehicle")),
        (message, plan("objection", preferences=["avoid_frequent_charging"])),
    ], {}))

