import requests
import json
import os
import sys

BASE_URL = "http://localhost:8000"
STAFF_EMAIL = os.getenv("STAFF_EMAIL", "").strip()
STAFF_PASSWORD = os.getenv("STAFF_PASSWORD", "")
if not STAFF_EMAIL or not STAFF_PASSWORD:
    raise SystemExit("Set STAFF_EMAIL and STAFF_PASSWORD in the environment before running this check.")

print("================================================================================")
print("GIAI ĐOẠN 7: KỊCH BẢN NGHIỆM THU THỰC TẾ TRÊN BACKEND THẬT (HTTP LIVE AUDIT)")
print("================================================================================")

# 1. Đăng ký khách A
print("\n[Bước 1]: Đăng ký tài khoản khách hàng A (thử kèm role='staff')")
reg_a = requests.post(
    f"{BASE_URL}/api/v1/auth/register",
    json={
        "email": "customer_a@daidaidi.vn",
        "password": "CustomerPassword123!",
        "full_name": "Nguyễn Văn Khách A",
        "role": "staff"  # Cố tình leo quyền
    }
)
print(f"Status: {reg_a.status_code}")
user_a = reg_a.json()
print("Response:", user_a)
assert reg_a.status_code in (200, 409), f"Lỗi đăng ký A: {reg_a.text}"
if reg_a.status_code == 200:
    assert user_a["role"] == "customer", "LỖI BẢO MẬT: Khách A đã leo quyền staff thành công!"
    print("=> THÀNH CÔNG: Role client gửi bị bỏ qua, role thực tế là 'customer'.")

# 2. Đăng nhập khách A
print("\n[Bước 2]: Đăng nhập tài khoản khách hàng A")
login_a = requests.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={"email": "customer_a@daidaidi.vn", "password": "CustomerPassword123!"}
)
print(f"Status: {login_a.status_code}")
token_a = login_a.json()["access_token"]
headers_a = {"Authorization": f"Bearer {token_a}"}
print(f"Access Token A: {token_a[:35]}...")

# 3. Đăng ký & Đăng nhập khách B
print("\n[Bước 3]: Đăng ký & Đăng nhập tài khoản khách hàng B")
requests.post(
    f"{BASE_URL}/api/v1/auth/register",
    json={
        "email": "customer_b@daidaidi.vn",
        "password": "CustomerPassword123!",
        "full_name": "Trần Thị Khách B"
    }
)
login_b = requests.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={"email": "customer_b@daidaidi.vn", "password": "CustomerPassword123!"}
)
token_b = login_b.json()["access_token"]
headers_b = {"Authorization": f"Bearer {token_b}"}
print(f"Access Token B: {token_b[:35]}...")

# 4. Khách A tạo lead
print("\n[Bước 4]: Khách A gửi yêu cầu tư vấn đặt cọc xe Feliz 2025")
lead_create = requests.post(
    f"{BASE_URL}/api/v1/leads",
    headers=headers_a,
    json={
        "kind": "purchase_advice",
        "vehicle_id": "vinfast-feliz-2025",
        "customer_name": "Nguyễn Văn Khách A",
        "customer_phone": "0912345678",
        "amount_vnd": 2000000,
        "conversation_summary": "Khách cần tư vấn màu xe và chính sách pin"
    }
)
print(f"Status: {lead_create.status_code}")
lead_a_data = lead_create.json()
lead_a_id = lead_a_data["lead_id"]
print("Tạo lead thành công:", lead_a_data)

# 5. Khách B kiểm tra /api/v1/leads/mine (BOLA / IDOR Verification)
print("\n[Bước 5]: Khách B xem danh sách lead của mình (/api/v1/leads/mine)")
mine_b = requests.post if False else requests.get(f"{BASE_URL}/api/v1/leads/mine", headers=headers_b)
print(f"Status: {mine_b.status_code}")
mine_b_items = mine_b.json().get("items", [])
print(f"Số lượng lead của khách B: {len(mine_b_items)}")
a_in_b = any(item["lead_id"] == lead_a_id for item in mine_b_items)
assert not a_in_b, "LỖI BẢO MẬT BOLA: Khách B nhìn thấy lead của khách A!"
print("=> THÀNH CÔNG (BẢO VỆ DỮ LIỆU): Khách B hoàn toàn không nhìn thấy lead của khách A.")

# 6. Khách A xem /api/v1/leads/mine
print("\n[Bước 6]: Khách A xem danh sách lead của mình (/api/v1/leads/mine)")
mine_a = requests.get(f"{BASE_URL}/api/v1/leads/mine", headers=headers_a)
mine_a_items = mine_a.json().get("items", [])
print(f"Số lượng lead của khách A: {len(mine_a_items)}")
a_in_a = any(item["lead_id"] == lead_a_id for item in mine_a_items)
assert a_in_a, "Khách A không thấy lead của chính mình!"
print("=> THÀNH CÔNG: Khách A thấy đúng lead vừa tạo.")

# 7. Kiểm tra phân quyền: Khách B gọi /api/v1/leads (danh sách staff)
print("\n[Bước 7]: Khách B (quyền customer) cố tình truy cập hàng đợi nhân viên (/api/v1/leads)")
staff_queue_by_b = requests.get(f"{BASE_URL}/api/v1/leads", headers=headers_b)
print(f"Status code nhận được: {staff_queue_by_b.status_code}")
assert staff_queue_by_b.status_code == 403, f"LỖI PHÂN QUYỀN: Kỳ vọng 403 nhưng nhận {staff_queue_by_b.status_code}"
print("=> THÀNH CÔNG: Backend chặn 403 Forbidden đối với tài khoản không phải staff.")

# 8. Gọi không token
print("\n[Bước 8]: Gọi /api/v1/leads khi không có token")
staff_queue_no_token = requests.get(f"{BASE_URL}/api/v1/leads")
print(f"Status code nhận được: {staff_queue_no_token.status_code}")
assert staff_queue_no_token.status_code == 401, f"LỖI XÁC THỰC: Kỳ vọng 401 nhưng nhận {staff_queue_no_token.status_code}"
print("=> THÀNH CÔNG: Backend chặn 401 Unauthorized khi thiếu token.")

# 9. Đăng nhập Staff
print("\n[Bước 9]: Nhân viên tư vấn đăng nhập")
login_staff = requests.post(
    f"{BASE_URL}/api/v1/auth/staff/login",
    json={"email": STAFF_EMAIL, "password": STAFF_PASSWORD}
)
print(f"Status: {login_staff.status_code}")
token_staff = login_staff.json()["access_token"]
headers_staff = {"Authorization": f"Bearer {token_staff}"}
print(f"Token Staff: {token_staff[:35]}... (Role: {login_staff.json()['role']})")

# 10. Staff duyệt lead của khách A
print(f"\n[Bước 10]: Staff duyệt yêu cầu {lead_a_id} sang trạng thái 'approved'")
patch_res = requests.patch(
    f"{BASE_URL}/api/v1/leads/{lead_a_id}/status",
    headers=headers_staff,
    json={"status": "approved", "review_note": "Đã gọi điện tư vấn và hẹn khách ngày mai đến xem xe"}
)
print(f"Status: {patch_res.status_code}")
updated_lead = patch_res.json()
print("Kết quả duyệt lead:", updated_lead)
assert updated_lead["status"] == "approved"
print("=> THÀNH CÔNG: Staff duyệt lead thành công!")

print("\n================================================================================")
print("TẤT CẢ 10 BƯỚC NGHIỆM THU ĐÃ VƯỢT QUA VỚI ĐỘ CHÍNH XÁC 100%!")
print("================================================================================")
