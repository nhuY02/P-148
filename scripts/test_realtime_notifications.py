"""Automated verification test for real-time notifications via WebSocket."""

import asyncio
import json
import os
import sys
from uuid import uuid4

import httpx

API_BASE = "http://localhost:8000/api/v1"
WS_URL = "ws://localhost:8000/api/v1/notifications/ws"

STAFF_EMAIL = os.getenv("STAFF_EMAIL", "").strip()
STAFF_PASS = os.getenv("STAFF_PASSWORD", "")


async def main():
    print("=== Testing Realtime Notifications Flow ===")
    if not STAFF_EMAIL or not STAFF_PASS:
        raise SystemExit("Set STAFF_EMAIL and STAFF_PASSWORD in the environment before running this check.")

    async with httpx.AsyncClient(timeout=10.0) as client:
        # 1. Register a test customer
        test_email = f"cust{uuid4().hex[:8]}@gmail.com"
        test_pass = "CustomerPass123!@"
        test_name = "Nguyễn Văn Test"

        print(f"1. Registering customer: {test_email}")
        reg_res = await client.post(
            f"{API_BASE}/auth/register",
            json={"email": test_email, "password": test_pass, "full_name": test_name},
        )
        assert reg_res.status_code == 200, f"Register failed: {reg_res.text}"
        customer_user = reg_res.json()
        customer_id = customer_user["id"]
        print(f"   Registered successfully with id: {customer_id}")

        # 2. Login customer to get token
        login_res = await client.post(
            f"{API_BASE}/auth/login",
            json={"email": test_email, "password": test_pass},
        )
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        customer_token = login_res.json()["access_token"]
        print("   Customer logged in, obtained token")

        # 3. Create a lead as customer
        lead_res = await client.post(
            f"{API_BASE}/leads",
            headers={"Authorization": f"Bearer {customer_token}"},
            json={
                "kind": "purchase_advice",
                "vehicle_id": "vinfast-amio-s2",
                "customer_name": test_name,
                "customer_phone": "0912345678",
                "amount_vnd": 18000000,
            },
        )
        assert lead_res.status_code == 200, f"Create lead failed: {lead_res.text}"
        lead = lead_res.json()
        lead_id = lead["lead_id"]
        print(f"2. Created lead {lead_id} with status: {lead['status']}")

        # 4. Login staff
        staff_login = await client.post(
            f"{API_BASE}/auth/staff/login",
            json={"email": STAFF_EMAIL, "password": STAFF_PASS},
        )
        assert staff_login.status_code == 200, f"Staff login failed: {staff_login.text}"
        staff_token = staff_login.json()["access_token"]
        print("3. Staff logged in successfully")

        # 5. Connect customer via WebSocket and listen for notification
        print("4. Connecting customer to WebSocket notifications...")
        import websockets

        received_notifications = []

        async with websockets.connect(WS_URL) as ws:
            await ws.send(json.dumps({"type": "authenticate", "token": customer_token}))
            # Wait for connected event
            connected_msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
            connected_data = json.loads(connected_msg)
            print(f"   WebSocket connected event received: {connected_data}")
            assert connected_data.get("type") == "connected"

            # 6. Staff approves the lead
            print(f"5. Staff approving lead {lead_id}...")
            review_res = await client.patch(
                f"{API_BASE}/leads/{lead_id}/status",
                headers={"Authorization": f"Bearer {staff_token}"},
                json={"status": "approved", "review_note": "Hồ sơ đủ điều kiện, đã duyệt."},
            )
            assert review_res.status_code == 200, f"Staff review failed: {review_res.text}"
            print("   Lead approved by staff in backend")

            # 7. Customer WebSocket receives real-time notification
            print("6. Waiting for realtime push on customer WebSocket...")
            notif_msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
            notif_data = json.loads(notif_msg)
            print(f"   RECEIVED REAL-TIME NOTIFICATION: {json.dumps(notif_data, ensure_ascii=False, indent=2)}")

            assert notif_data.get("type") == "notification"
            notif_body = notif_data["data"]
            assert "duyệt" in notif_body["title"]
            assert notif_body["user_id"] == customer_id
            assert notif_body["lead_id"] == lead_id
            assert notif_data["unread_count"] >= 1
            print("   Real-time verification PASSED!")

        # 8. Check REST endpoint GET /notifications
        print("7. Verifying GET /notifications REST endpoint...")
        get_res = await client.get(
            f"{API_BASE}/notifications",
            headers={"Authorization": f"Bearer {customer_token}"},
        )
        assert get_res.status_code == 200
        notifs_list = get_res.json()
        assert notifs_list["unread_count"] >= 1
        assert len(notifs_list["items"]) >= 1
        notif_item_id = notifs_list["items"][0]["id"]
        print(f"   Found {len(notifs_list['items'])} notifications in database")

        # 9. Mark read
        print(f"8. Marking notification {notif_item_id} as read...")
        read_res = await client.patch(
            f"{API_BASE}/notifications/{notif_item_id}/read",
            headers={"Authorization": f"Bearer {customer_token}"},
        )
        assert read_res.status_code == 200
        print(f"   Marked read, unread count now: {read_res.json()['unread_count']}")

    print("\nALL REAL-TIME NOTIFICATION TESTS PASSED SUCCESSFULLY! 🚀")


if __name__ == "__main__":
    asyncio.run(main())
