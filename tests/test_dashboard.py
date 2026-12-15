from datetime import date

from app.models import Tenant


def test_summary_requires_login(client):
    response = client.get("/dashboard/summary")
    assert response.status_code == 401


def test_new_landlord_sees_all_zeros(client, auth_headers):
    response = client.get("/dashboard/summary", headers=auth_headers)
    assert response.status_code == 200

    data = response.json()
    assert data["properties_total"] == 0
    assert data["units_total"] == 0
    assert data["rent_expected"] == 0
    assert data["rent_collected"] == 0
    assert data["unpaid_tenants"] == 0
    assert data["not_paid"] == []


def test_summary_counts_landlord_data(client, auth_headers, db_session):
    # One property with three units
    prop = client.post("/properties/", json={"name": "Sunrise Apartments", "location": "Kasarani, Nairobi"},
                       headers=auth_headers).json()
    unit_a1 = client.post("/units/", json={"unit_number": "A1", "monthly_rent": 15000, "property_id": prop["id"]},
                          headers=auth_headers).json()
    unit_a2 = client.post("/units/", json={"unit_number": "A2", "monthly_rent": 10000, "property_id": prop["id"]},
                          headers=auth_headers).json()
    client.post("/units/", json={"unit_number": "A3", "monthly_rent": 12000, "property_id": prop["id"]},
                headers=auth_headers)   # A3 stays vacant

    # Two tenants (added straight to the test database, since the tenants endpoints are not merged yet)
    peter = Tenant(full_name="Peter Kamau", phone="0712345678", id_number="111",
                   move_in_date=date(2025, 1, 1), unit_id=unit_a1["id"])
    grace = Tenant(full_name="Grace Wanjiru", phone="0733562019", id_number="222",
                   move_in_date=date(2025, 1, 1), unit_id=unit_a2["id"])
    db_session.add_all([peter, grace])
    db_session.commit()

    # Peter pays in full, Grace pays only part
    # (M-Pesa with a code: Cash/Bank payments currently fail, see the note for Naima)
    month = date.today().strftime("%Y-%m")
    client.post("/payments/", json={"amount": 15000, "date_paid": str(date.today()), "method": "M-Pesa", "mpesa_code": "SLK4H7TQ2P",
                                    "month_paid_for": month, "tenant_id": peter.id}, headers=auth_headers)
    client.post("/payments/", json={"amount": 4000, "date_paid": str(date.today()), "method": "M-Pesa", "mpesa_code": "SLJ9B2RX7K",
                                    "month_paid_for": month, "tenant_id": grace.id}, headers=auth_headers)

    data = client.get("/dashboard/summary", headers=auth_headers).json()

    assert data["properties_total"] == 1
    assert data["units_total"] == 3
    assert data["units_occupied"] == 2
    assert data["units_vacant"] == 1
    assert data["rent_expected"] == 25000
    assert data["rent_collected"] == 19000
    assert data["unpaid_tenants"] == 1
    assert data["amount_owed"] == 6000
    assert data["not_paid"][0]["tenant_name"] == "Grace Wanjiru"
    assert data["not_paid"][0]["unit"] == "Sunrise Apartments · A2"


def test_other_landlords_data_is_not_counted(client, auth_headers):
    # Another landlord adds a property
    other = client.post("/auth/register", json={"full_name": "Other Landlord", "email": "other@example.com",
                                                "password": "password123"}).json()
    other_headers = {"Authorization": f"Bearer {other['access_token']}"}
    client.post("/properties/", json={"name": "Ruaka Court", "location": "Ruaka"}, headers=other_headers)

    # Our landlord still sees nothing
    data = client.get("/dashboard/summary", headers=auth_headers).json()
    assert data["properties_total"] == 0
