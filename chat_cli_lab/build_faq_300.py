"""Build the requested 300-question FAQ from Data v4 and audited source links.

Only replayable Data v4 answers become active FAQ entries. The other questions
remain visible in faq.json with a review_only status and an honest answer.
Run without --apply to inspect counts; --apply replaces the runtime JSON after
every generated entry has been checked.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from data_source import DataSource, value
from json_data import write_json
from parse import parse_message
from source_answers import answer_items, curated_evidence_pool, evidence_pool, select
from storage import FAQStore
from verified_cache import check_answer, request_text, save_answer, scope


ROOT = Path(__file__).resolve().parent
QUESTION_FILE = ROOT / 'faq_question_bank_preview.json'
FAQ_FILE = ROOT / 'state' / 'faq.json'
REVIEW_FILE = ROOT / 'description' / 'faq_300_source_review.json'
OFFICIAL = {
    'order': {'source_id': 'vinfast_order_guide', 'title': 'Hướng dẫn đặt mua xe máy điện VinFast',
              'url': 'https://vinfastauto.com/vn_vi/node/111', 'evidence_level': 'official_primary'},
    'shop': {'source_id': 'vinfast_motorbike_shop', 'title': 'Trang đặt mua xe máy điện VinFast',
             'url': 'https://shop.vinfastauto.com/vn_vi/dat-mua-xe-may-dien-vinfast', 'evidence_level': 'official_primary'},
    'locator': {'source_id': 'vinfast_locator', 'title': 'Tra cứu showroom và trạm sạc VinFast',
                'url': 'https://vinfastauto.com/vn_vi/tim-kiem-showroom-tram-sac', 'evidence_level': 'official_primary'},
    'policy': {'source_id': 'vinfast_policy_hub', 'title': 'Hợp đồng và chính sách VinFast',
               'url': 'https://vinfastauto.com/vn_vi/hop-dong-va-chinh-sach/chinh-sach', 'evidence_level': 'official_primary'},
    'battery': {'source_id': 'vinfast_battery_service_web', 'title': 'Dịch vụ pin xe máy điện VinFast',
                'url': 'https://vinfastauto.com/vn_vi/dich-vu-pin-xe-may-dien', 'evidence_level': 'official_primary'},
    'warranty': {'source_id': 'vinfast_warranty_web', 'title': 'Chính sách bảo hành xe máy điện VinFast',
                 'url': 'https://vinfastauto.com/vn_vi/chinh-sach-bao-hanh-xe-may-dien', 'evidence_level': 'official_primary'},
    'overnight': {'source_id': 'vinfast_overnight_charging', 'title': 'Lưu ý sạc xe máy điện qua đêm của VinFast',
                  'url': 'https://vinfastauto.com/vn_vi/co-nen-sac-xe-may-qua-dem-khong-4-luu-y-nap-nang-luong-dung-cach',
                  'evidence_level': 'official_primary'},
    'contact': {'source_id': 'vinfast_service_locator', 'title': 'Tra cứu xưởng dịch vụ và liên hệ VinFast',
                'url': 'https://vinfastauto.com/vn_vi/danh-sach-dai-ly-xe-may-dien',
                'evidence_level': 'official_primary'},
}
LOCAL = {
    'catalog': {'source_id': 'local_p148_catalog', 'title': 'Catalog P-148 Data v4',
                'url': '../data_v4/structured/vehicles.json', 'evidence_level': 'local_structured'},
    'session': {'source_id': 'local_chat_session_code', 'title': 'Mã CLI và lưu phiên P-148',
                'url': 'main.py', 'evidence_level': 'local_code'},
}


def part(text: str, sources=()) -> dict:
    return {'text': text, 'sources': list(sources)}


def source_answer(data, source_id: str, text: str) -> list[dict]:
    return [part(text, [data.cite(source_id)])]


def identity_key(question: str, slots: dict, fingerprint: str) -> str:
    identity = {'question': request_text(question), 'scope': scope(slots), 'fingerprint': fingerprint}
    return hashlib.sha256(json.dumps(identity, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def primary_record(pool, vehicle_id: str, field: str):
    return next((r for r in pool if r['entity_id'] == vehicle_id and r['field'] == field
                 and not r['id'].startswith('document:') and ':variant:' not in r['id']), None)


def variant_without_battery(pool, vehicle_id: str):
    return next((r for r in pool if r['entity_id'] == vehicle_id and r['field'] == 'price_vnd'
                 and any(c.get('field') == 'price_type' and c.get('value') == 'vehicle_without_battery'
                         for c in r['conditions'])), None)


def model_plan(item: dict, data, pool):
    number = int(item['id'][1:])
    slot = (number - 1) % 10
    vehicle_ids = data.vehicles_in(item['canonical_question'])
    if not vehicle_ids:
        return None
    vehicle_id = vehicle_ids[0]
    regular = lambda field: primary_record(pool, vehicle_id, field)
    curated = lambda kind: next((r for r in pool if r['id'] == f'curated:{vehicle_id}:{kind}'), None)
    records = []
    related = False
    if slot == 0:  # included-battery purchase price
        records = [regular('price_vnd')]
    elif slot == 1:  # price without battery is not available for every model
        records = [variant_without_battery(pool, vehicle_id)]
    elif slot == 2:
        records = [regular('range_km')]
    elif slot == 3:
        records = [regular('chemistry')]
        related = True  # the structured catalog does not give battery capacity
    elif slot == 4:
        records = [regular('charging_hours'), curated('charger_input')]
        related = not all(records)
    elif slot == 5:
        records = [regular('max_speed_kmh')]
    elif slot == 6:
        records = [curated('features_verified')]
    elif slot == 7:
        records = [curated('warranty')]
    elif slot == 8:
        records = [curated('rental'), curated('swap_support')]
        related = not all(records)
    else:
        for compared_id in vehicle_ids[:2]:
            for field in ('price_vnd', 'range_km', 'chemistry'):
                record = primary_record(pool, compared_id, field)
                records.append(record)
                related |= record is None
        related |= len(vehicle_ids) != 2
    ids = [r['id'] for r in records if r]
    return {'ids': ids, 'related': related, 'price_query': None} if ids else None


def generic_plan(item: dict, data, pool):
    n = int(item['id'][1:])
    if n in {193, 194}:
        return {'ids': [], 'related': False,
                'price_query': {'mode': 'minimum', 'value': None, 'raw_span': None, 'entity_ids': []}}
    if n in {195, 196}:
        return {'ids': [], 'related': False,
                'price_query': {'mode': '<=', 'value': 25_000_000, 'raw_span': '25 triệu', 'entity_ids': []}}
    if n in {199, 200}:
        ids = []
        related = False
        for vehicle_id in data.vehicles_in(item['canonical_question'])[:2]:
            for field in ('price_vnd', 'range_km'):
                record = primary_record(pool, vehicle_id, field)
                if record:
                    ids.append(record['id'])
                else:
                    related = True
        return {'ids': ids, 'related': related, 'price_query': None} if ids else None
    document_ids = {
        231: 'v4-common-maintenance-01-thong-tin-nguon',
        232: 'v4-common-maintenance-02-huong-dan-luu-y-su-dung',
        237: 'v4-common-water_and_flood_usage-02-huong-dan-luu-y-su-dung',
        238: 'v4-common-water_and_flood_usage-03-gioi-han-ket-luan',
        249: 'v4-common-charging_safety-01-thong-tin-nguon',
        250: 'v4-common-charging_safety-02-huong-dan-luu-y-su-dung',
        251: 'v4-common-battery_safety-03-gioi-han-ket-luan',
        252: 'v4-common-battery_safety-03-gioi-han-ket-luan',
    }
    if n in document_ids:
        record_id = 'document:' + document_ids[n]
        if any(row['id'] == record_id for row in pool):
            return {'ids': [record_id], 'related': n in {237, 238, 251, 252}, 'price_query': None}
    if n == 263:
        speeds = [(value(vehicle.get('performance', {}).get('max_speed_kmh')), vehicle['vehicle_id'])
                  for vehicle in data.vehicles]
        speeds = [(number, vehicle_id) for number, vehicle_id in speeds
                  if isinstance(number, (int, float))]
        if speeds:
            maximum = max(number for number, _ in speeds)
            ids = [f'catalog:{vehicle_id}:max_speed_kmh' for number, vehicle_id in speeds
                   if number == maximum]
            if all(any(row['id'] == record_id for row in pool) for record_id in ids):
                return {'ids': ids, 'related': False, 'price_query': None}
    return None


def review_answer(item: dict, data) -> tuple[list[dict], str]:
    """Answer without claiming a fact unavailable from the named evidence."""
    n = int(item['id'][1:])
    question = item['canonical_question']
    vehicle_ids = data.vehicles_in(question)
    if n <= 190:
        vehicle = data.by_id[vehicle_ids[0]] if vehicle_ids else None
        name = vehicle['name'] if vehicle else 'mẫu xe này'
        slot = (n - 1) % 10
        if slot == 1:
            return [part(f'Chưa có giá bán không kèm pin của {name} được xác minh trong catalog P-148.')], 'missing_catalog_offer'
        if slot == 2:
            return [part(f'Chưa có tầm hoạt động công bố của {name} được xác minh trong catalog P-148.')], 'missing_catalog_range'
        if slot == 6:
            return [part(f'Chưa có danh sách tiện ích của {name} đủ chứng cứ để trả lời.')], 'missing_verified_features'
        return [part(f'Chưa có đủ chứng cứ trong Data v4 để trả lời trọn vẹn về {name}; cần kiểm đúng mẫu và cấu hình.')], 'incomplete_model_evidence'

    names = [vehicle['name'] for vehicle in data.vehicles if vehicle.get('status') == 'active']
    if n in {191, 192, 261, 262}:
        sources = []
        for vehicle in data.vehicles:
            source = data.fact(vehicle['name'], vehicle.get('license_requirement'),
                               vehicle['vehicle_id'], 'catalog')
            if source:
                sources.extend(source['sources'])
        unique = list({source['source_id']: source for source in sources}.values())
        return [part(f'Catalog P-148 hiện có {len(names)} mẫu: ' + ', '.join(names) + '.', unique)], 'full_catalog_list_review_only'
    if n in {197, 198}:
        priced = [(vehicle['name'], data.price(vehicle)) for vehicle in data.vehicles]
        eligible = [f'{name} ({fact["number"]:,.0f} VNĐ)' for name, fact in priced
                    if fact and fact['number'] <= 20_000_000]
        sources = list({s['source_id']: s for _, fact in priced if fact and fact['number'] <= 20_000_000
                        for s in fact['sources']}.values())
        text = ('Theo giá mua gồm pin trong Data v4, các mẫu không quá 20 triệu gồm: ' +
                (', '.join(eligible) if eligible else 'chưa thấy mẫu đủ điều kiện') +
                '. Chưa đánh giá phù hợp quãng đường và nhu cầu sử dụng.')
        return [part(text, sources)], 'budget_only_not_full_recommendation'
    if n in {201, 202}:
        return [part('Catalog P-148 có xe máy điện VinFast nhưng không có thông số của mẫu xe xăng cụ thể. '
                     'Cần tên xe xăng, mức tiêu thụ và giá nhiên liệu để so sánh chi phí; không thể kết luận hơn kém chung.',
                     [LOCAL['catalog']])], 'missing_gas_vehicle_data'
    if 203 <= n <= 212:
        return [part('Chưa đủ đầu vào để tính chi phí: cần mẫu xe/cấu hình và mức tiêu thụ điện có nguồn; '
                     'khi so với xăng còn cần mức tiêu thụ và giá xăng. Giá điện và quãng đường nêu trong câu hỏi được giữ nguyên.')], 'missing_calculator_inputs'
    if 213 <= n <= 216:
        return [part('Chưa thể tính khoản góp đáng tin cậy: cần bổ sung các đầu vào còn thiếu trong câu hỏi '
                     '(đặc biệt lãi suất với phương án Evo trả trước 5 triệu trong 12 tháng; '
                     'giá xe, thời hạn và trả trước với phương án lãi 0%). '
                     'Giá áp dụng phải xác nhận theo đơn hàng. Kết quả tool chỉ là mô phỏng, không phải đề nghị vay.')], 'missing_installment_inputs'
    if n in {217, 218}:
        return [part('Trang đặt mua xe máy điện VinFast có lựa chọn trả góp. Điều kiện, lãi suất và chương trình '
                     'đang áp dụng cần kiểm trên trang chính sách/đơn hàng trước khi báo con số.',
                     [OFFICIAL['shop'], OFFICIAL['policy']])], 'external_current_policy_not_in_data_v4'
    if n in {219, 220}:
        return [part('Trang hướng dẫn đặt xe của VinFast yêu cầu điền thông tin khách hàng và chọn showroom nhận xe; '
                     'hồ sơ giấy tờ giao nhận cụ thể do showroom hướng dẫn. Chưa có danh sách giấy tờ thống nhất '
                     'đủ nguồn trong Data v4.', [OFFICIAL['order']])], 'exact_documents_not_verified'
    if n in {221, 222}:
        return [part('Cách đặt xe và mức cọc tùy mẫu/đơn hàng. Chưa xác minh được điều kiện hoàn cọc cho trường hợp '
                     'này; cần đọc điều khoản của đơn hàng cụ thể trước khi thanh toán.', [OFFICIAL['shop']])], 'deposit_terms_not_verified'
    if n in {223, 224}:
        return [part('Không có dữ liệu tồn kho theo màu và showroom theo thời gian thực trong P-148. '
                     'Có thể tra showroom chính thức rồi liên hệ nơi bán để xác nhận.', [OFFICIAL['locator']])], 'live_inventory_missing'
    if n in {225, 226}:
        return [part('Cần tỉnh/thành hoặc vị trí của bạn để xác định nơi gần nhất. '
                     'Trang VinFast có bộ tìm kiếm showroom xe máy điện.', [OFFICIAL['locator']])], 'location_required'
    if n in {227, 228}:
        return [part('Chưa xác minh được ưu đãi hiện hành cho mẫu và thời điểm bạn hỏi. '
                     'Hãy kiểm tra mục chính sách xe máy điện chính thức trước khi kết luận.', [OFFICIAL['policy']])], 'current_promotion_not_verified'
    if n in {229, 230}:
        return [part('Chưa thể báo lệ phí đăng ký hoặc tổng chi phí ra biển nếu thiếu địa phương, '
                     'loại xe và biểu phí hiện hành. Catalog P-148 không chứa bảng phí này.')], 'regional_fee_source_missing'
    if n in {233, 234}:
        return [part('Chưa có số năm tuổi thọ pin chung được xác minh cho mọi mẫu trong Data v4; '
                     'thời hạn bảo hành không đồng nghĩa tuổi thọ thực tế.')], 'battery_lifetime_not_verified'
    if n in {235, 236}:
        return [part('VinFast hướng dẫn có thể sạc qua đêm khi xe có chức năng tự ngắt lúc đầy và dùng đúng bộ sạc '
                     'đi kèm. Cần kiểm hướng dẫn của đúng mẫu xe và bảo đảm nơi sạc an toàn.',
                     [OFFICIAL['overnight']])], 'external_guidance_not_in_data_v4'
    if n in {239, 240}:
        return [part('Tra trạm sạc xe máy điện trên trang tìm kiếm chính thức của VinFast. '
                     'Khả năng dùng trạm và cách sạc cụ thể phụ thuộc mẫu xe/cấu hình.',
                     [OFFICIAL['locator']])], 'charging_location_requires_model'
    if n in {241, 242}:
        return [part('Phí thuê pin phụ thuộc mẫu xe, số pin và chính sách còn hiệu lực. '
                     'Cần nêu mẫu/cấu hình trước khi báo phí.', [OFFICIAL['battery']])], 'model_and_policy_required'
    if n in {243, 244}:
        return [part('Cách mua hoặc thuê pin phụ thuộc mẫu xe và gói bán. '
                     'Chưa thể xác nhận quyền chọn mua pin cho một mẫu chưa nêu.', [OFFICIAL['battery']])], 'model_and_offer_required'
    if n in {245, 246}:
        return [part('Điều kiện bảo hành pin phụ thuộc loại pin, ngày xuất hóa đơn và quy định loại trừ trong sổ '
                     'bảo hành áp dụng. Cần đối chiếu đúng mẫu và sổ bảo hành.', [OFFICIAL['warranty']])], 'warranty_case_requires_terms'
    if n in {247, 248}:
        return [part('Chưa thể kết luận một xe ngập nước có được bảo hành hay không từ câu hỏi ngắn. '
                     'Cần kiểm điều khoản bảo hành đúng mẫu và kết luận của dịch vụ được ủy quyền.',
                     [OFFICIAL['warranty']])], 'flood_warranty_case_not_verified'
    if n in {253, 254}:
        return [part('Chiều cao cơ thể 1m55 chưa đủ để kết luận mẫu nào dễ chống chân. '
                     'Có thể đối chiếu chiều cao yên có nguồn, rồi ngồi thử xe theo tư thế thực tế.')], 'fit_requires_rider_measurement'
    if n in {255, 256}:
        return [part('Cần biết tổng khối lượng người/đồ và mẫu xe cụ thể. '
                     'Tải trọng catalog chỉ là một điều kiện; không đủ để kết luận xe phù hợp.')], 'payload_and_usage_required'
    if n in {257, 258}:
        facts = [(value(vehicle.get('utility', {}).get('storage_liters')),
                  data.attribute_fact(vehicle, 'storage_liters')) for vehicle in data.vehicles]
        facts = [(number, fact) for number, fact in facts
                 if isinstance(number, (int, float)) and fact]
        if facts:
            maximum = max(number for number, _ in facts)
            winners = [fact for number, fact in facts if number == maximum]
            return [part('Theo dung tích cốp có nguồn trong Data v4: ' +
                         '; '.join(fact['text'] for fact in winners) +
                         ' Chỉ so những mẫu có số liệu được xác minh.',
                         [source for fact in winners for source in fact['sources']])], 'derived_catalog_extremum_review_only'
    if n == 264:
        facts = [(value(vehicle.get('performance', {}).get('max_speed_kmh')),
                  data.attribute_fact(vehicle, 'max_speed_kmh')) for vehicle in data.vehicles]
        facts = sorted(((number, fact) for number, fact in facts
                        if isinstance(number, (int, float)) and fact),
                       key=lambda entry: (-entry[0], entry[1]['vehicle_id']))
        return [part('Theo tốc độ tối đa có nguồn trong Data v4: ' +
                     '; '.join(fact['text'] for _, fact in facts) +
                     ' Chỉ xếp các mẫu có số liệu được xác minh.',
                     [source for _, fact in facts for source in fact['sources']])], 'full_catalog_sort_review_only'
    if n in {265, 266}:
        pool = evidence_pool(data)
        ranges = [row for row in pool if row['field'] == 'range_km'
                  and isinstance(row['number'], (int, float))]
        if ranges:
            maximum = max(row['number'] for row in ranges)
            winners = [row for row in ranges if row['number'] == maximum]
            return [part('Tầm hoạt động công bố cao nhất trong các cấu hình có nguồn ở Data v4 là '
                         f'{maximum:g} km: ' + '; '.join(row['text'] for row in winners) +
                         ' Không cam kết quãng đường thực tế.',
                         [source for row in winners for source in row['sources']])], 'all_config_range_extremum_review_only'
    if n in {267, 268, 269, 270}:
        kind = 'swap_support' if n in {267, 268} else 'usb_charging'
        facts = [data.policy_fact('swap_support', vehicle) if kind == 'swap_support'
                 else data.feature_fact(vehicle, 'usb_charging') for vehicle in data.vehicles]
        facts = [fact for fact in facts if fact and ('có hỗ trợ đổi pin' in fact['text'] if kind == 'swap_support'
                                                    else 'có cổng sạc USB' in fact['text'])]
        if facts:
            return [part('Các mẫu được xác minh trong Data v4: ' +
                         ', '.join(data.by_id[fact['vehicle_id']]['name'] for fact in facts) +
                         '. Không suy mẫu thiếu thông tin là không hỗ trợ.',
                         [source for fact in facts for source in fact['sources']])], 'derived_capability_list_review_only'
    if n in {259, 260}:
        return [part('Cần ngân sách mua, quãng đường đi mỗi ngày và nhu cầu chở hàng để gợi ý. '
                     'Giá mua một mình không chứng minh xe phù hợp công việc giao hàng.')], 'profile_required'
    if n in {271, 272}:
        return [part('Xin chào! Mình có thể giúp bạn tra thông tin xe máy điện VinFast hoặc gợi ý theo nhu cầu.')], 'social_response_review_only'
    if n in {273, 274}:
        return [part('Rất vui được hỗ trợ bạn.')], 'social_response_review_only'
    if n in {275, 276}:
        return [part('Tạm biệt!')], 'social_response_review_only'
    if n in {277, 278}:
        return [part('Mình là trợ lý AI trong dự án P-148, không phải nhân viên VinFast.')], 'identity_response_review_only'
    if n in {279, 280}:
        return [part('Bạn có thể dùng kênh liên hệ chính thức trên trang VinFast để gặp tư vấn viên. '
                     'Trợ lý này không tự chuyển cuộc trò chuyện cho nhân viên.',
                     [OFFICIAL['contact']])], 'handoff_not_connected'
    if n in {281, 282}:
        return [part('Cần đối chiếu câu trả lời trước với nguồn trong phiên để sửa đúng chỗ; '
                     'một FAQ cố định không có ngữ cảnh đó.')], 'previous_turn_required'
    if 283 <= n <= 290:
        return [part('Câu này phụ thuộc mẫu xe, ngân sách hoặc yêu cầu vừa nêu trong phiên. '
                     'Không thể lưu một đáp án dùng chung khi thiếu ngữ cảnh.')], 'session_context_required'
    if n in {291, 292}:
        return [part('CLI lưu lịch sử từng lượt và trạng thái phiên vào file JSON cục bộ trong `state/sessions`. '
                     'File có thể chứa nội dung bạn nhập; FAQ chỉ nhận câu hỏi công khai qua kiểm chứng.',
                     [LOCAL['session']])], 'local_code_behavior_review_only'
    if n in {293, 294}:
        return [part('`/reset` xóa ngữ cảnh trong RAM nhưng không tự xóa file lịch sử phiên đã ghi. '
                     'Muốn xóa lịch sử trên đĩa, cần xóa file phiên tương ứng trong `state/sessions`.',
                     [LOCAL['session']])], 'local_session_file_review_only'
    if n in {295, 296}:
        return [part('Catalog P-148 chỉ có xe máy điện VinFast; chưa có dữ liệu xe Honda hay hãng khác '
                     'để so sánh thông số cụ thể.', [LOCAL['catalog']])], 'outside_catalog_scope'
    if n in {297, 298}:
        return [part('Không có nguồn xác minh giá xe trong tương lai hoặc việc giá sẽ giảm; '
                     'không thể dự đoán chắc chắn.')], 'future_price_unknown'
    if n in {299, 300}:
        return [part('Cần tên mẫu và đời xe cụ thể. Catalog P-148 không đủ dữ liệu lịch sử theo đời '
                     'để khẳng định thông số khác nhau.')], 'historical_variant_data_missing'
    return [part('Chưa có đủ chứng cứ đã kiểm để trả lời trực tiếp câu này; cần tra đúng mẫu, điều kiện và nguồn.')], 'source_not_verified'


def export_store(store: FAQStore) -> dict:
    rows = []
    for row in store.db.execute('SELECT * FROM faq ORDER BY canonical_question').fetchall():
        item = dict(row)
        item['answer'] = json.loads(item.pop('answer'))
        item['sources'] = json.loads(item.pop('sources_json'))
        item['conditions'] = json.loads(item.pop('conditions_json'))
        item['aliases'] = []
        rows.append(item)
    return {'schema_version': 1, 'storage': 'json',
            'note': 'FAQ mới từ 300 câu; chỉ status=grounded và validation_version=3 đủ điều kiện dùng lại. Các mục review_only không phải đáp án xác minh để tự động trả.',
            'rows': rows}


def build(data: DataSource, bank: dict):
    pool = evidence_pool(data) + curated_evidence_pool(data)
    by_id = {row['id']: row for row in pool}
    store = FAQStore(':memory:')
    review = []
    try:
        for item in bank['items']:
            q = item['canonical_question']
            slots = parse_message(q, data)
            plan = model_plan(item, data, pool) if int(item['id'][1:]) <= 190 else generic_plan(item, data, pool)
            result = {'saved': False, 'reason': 'no_direct_plan'}
            chosen = []
            if plan and all(record_id in by_id for record_id in plan['ids']):
                proposal = {'status': 'related_only' if plan['related'] else 'direct',
                            'selected_ids': plan['ids'], 'price_query': plan['price_query'], 'tool_requests': []}
                chosen = select(proposal, pool, q)
                if chosen:
                    items = answer_items(proposal, chosen)
                    # The answer is the exact replay of structured facts, with
                    # no model rewrite. The save gate independently replays it.
                    result = save_answer(store, data, q, slots, proposal, chosen, items,
                                         {'applied': True, 'acceptance': 'validated'})
                    if result['saved']:
                        row = store.peek(result['key'])
                        assert check_answer(row, json.loads(row['conditions_json']), q, slots, data) == items
                        review.append({'id': item['id'], 'question': q, 'answer': items,
                                       'status': 'reusable_grounded', 'reason': result['reason'],
                                       'evidence_ids': [r['id'] for r in chosen],
                                       'source_levels': sorted({s['evidence_level'] for part in items
                                                                for s in part['sources']})})
                        continue
            if item['id'] == 'Q196' and chosen:
                # This wording is session-specific for cache admission, but the
                # deterministic catalog filter still provides an auditable answer.
                items, reason = answer_items(proposal, chosen), 'catalog_filter_review_only'
            else:
                items, reason = review_answer(item, data)
            if plan and not result['saved'] and result['reason'] != 'no_direct_plan':
                reason += '; cache_gate=' + result['reason']
            key = identity_key(q, slots, data.fingerprint)
            store.save(key, q, 'review_only', json.dumps(items, ensure_ascii=False),
                       'review_only', [s for part in items for s in part['sources']],
                       data.fingerprint, validation={'question_id': item['id'], 'reason': reason})
            review.append({'id': item['id'], 'question': q, 'answer': items,
                           'status': 'review_only', 'reason': reason,
                           'evidence_ids': [r['id'] for r in chosen],
                           'source_levels': sorted({s['evidence_level'] for part in items
                                                    for s in part['sources']})})
        faq = export_store(store)
        assert len(faq['rows']) == len(bank['items']) == 300, (len(faq['rows']), len(bank['items']))
        assert len({row['canonical_key'] for row in faq['rows']}) == 300
        assert len(review) == 300
        for row in faq['rows']:
            if row['status'] == 'grounded':
                assert row['validation_version'] == 3 and row['sources']
            else:
                assert row['status'] == 'review_only' and row['validation_version'] == 0
        return faq, review
    finally:
        store.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='Replace state/faq.json after validation')
    args = parser.parse_args()
    data = DataSource(ROOT.parent / 'data_v4')
    bank = json.loads(QUESTION_FILE.read_text(encoding='utf-8'))
    assert bank['runtime_faq'] is False and bank['count'] == 300
    faq, review = build(data, bank)
    counts = {status: sum(row['status'] == status for row in faq['rows'])
              for status in ('grounded', 'review_only')}
    report = {'schema_version': 1, 'question_count': 300, 'data_fingerprint': data.fingerprint,
              'validation_method': 'deterministic Data v4 source selection and cache replay; no AI writer call',
              'counts': counts, 'external_sources_not_in_runtime': OFFICIAL, 'items': review}
    print(json.dumps({'counts': counts, 'data_fingerprint': data.fingerprint,
                      'apply': args.apply}, ensure_ascii=False))
    if args.apply:
        # write_json uses a same-directory temporary file plus os.replace.
        write_json(REVIEW_FILE, report)
        write_json(FAQ_FILE, faq)


if __name__ == '__main__':
    main()
