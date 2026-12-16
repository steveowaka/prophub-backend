from datetime import date, timedelta
from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_tenant_flow_me_and_move_out():
    tag = uuid4().hex[:8]
    landlord_email = f"landlord_{tag}@example.com"
    tenant_email = f"grace_{tag}@example.com"

    # 1. Landlord registers, creates property, unit, and tenant with email
    landlord_res = client.post(
        "/auth/register",
        json={
            "full_name": "Landlord One",
            "email": landlord_email,
            "password": "password123",
            "role": "landlord",
        },
    )
    assert landlord_res.status_code == 201
    l_headers = {"Authorization": f"Bearer {landlord_res.json()['access_token']}"}

    prop_res = client.post(
        "/properties/",
        json={"name": "Sunrise Court", "location": "Juja"},
        headers=l_headers,
    )
    assert prop_res.status_code in (200, 201)

    unit_res = client.post(
        "/units/",
        json={
            "unit_number": "A1",
            "monthly_rent": 15000,
            "property_id": prop_res.json()["id"],
        },
        headers=l_headers,
    )
    assert unit_res.status_code in (200, 201)

    t_create = client.post(
        "/tenants/",
        json={
            "full_name": "Grace Wanjiku",
            "phone": "0712345678",
            "id_number": "12345678",
            "email": tenant_email.upper(),  # also verifies case-insensitive matching
            "unit_id": unit_res.json()["id"],
            "move_in_date": str(date.today()),
        },
        headers=l_headers,
    )
    assert t_create.status_code == 201
    assert t_create.json()["email"] == tenant_email

    # 2. Landlord cannot access tenant-only endpoint
    assert client.get("/tenant/me", headers=l_headers).status_code == 403

    # 3. Tenant signs up with matching email and role="tenant"
    tenant_auth = client.post(
        "/auth/register",
        json={
            "full_name": "Grace Wanjiku",
            "email": tenant_email,
            "password": "password123",
            "role": "tenant",
        },
    )
    assert tenant_auth.status_code == 201
    assert tenant_auth.json()["user"]["role"] == "tenant"
    t_headers = {"Authorization": f"Bearer {tenant_auth.json()['access_token']}"}

    # 4. GET /tenant/me returns unit & unpaid rent details
    me_res = client.get("/tenant/me", headers=t_headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["unit_number"] == "A1"
    assert me_data["monthly_rent"] == 15000
    assert me_data["rent_status"] != "Paid"

    # 5. Past move-out date is rejected
    yesterday = str(date.today() - timedelta(days=1))
    bad_notice = client.post(
        "/tenant/move-out",
        json={"planned_move_out": yesterday},
        headers=t_headers,
    )
    assert bad_notice.status_code == 400

    # 6. Valid move-out notice is saved and visible to the landlord
    planned = str(date.today() + timedelta(days=30))
    notice_res = client.post(
        "/tenant/move-out",
        json={"planned_move_out": planned},
        headers=t_headers,
    )
    assert notice_res.status_code == 200
    assert notice_res.json()["planned_move_out"] == planned
    assert notice_res.json()["notice_given_on"] == str(date.today())

    landlord_list = client.get("/tenants/", headers=l_headers)
    assert landlord_list.status_code == 200
    grace_row = next(t for t in landlord_list.json() if t["email"] == tenant_email)
    assert grace_row["planned_move_out"] == planned
    assert grace_row["notice_given_on"] == str(date.today())