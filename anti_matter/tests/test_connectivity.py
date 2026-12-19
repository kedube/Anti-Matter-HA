"""The Ethernet (#2) and Z-Wave LR connectivity ticks. They round-trip through
create, partial update, export and import, and vaults saved before they existed load with
both unticked."""

from __future__ import annotations

from pathlib import Path

EXPORT_205 = (Path(__file__).parent / "fixtures" / "export-2.0.5.json").read_text(encoding="utf-8")
MATTER_QR = "MT:Y.K9042C00KA0648G00"


def test_create_and_partial_update_keep_new_ticks(client):
    resp = client.post("/api/codes", json={"name": "Shade", "qr_payload": MATTER_QR, "conn_ethernet": True})
    assert resp.status_code == 201
    code = resp.json()
    assert code["conn_ethernet"] is True
    assert code["conn_zwave_lr"] is False
    assert code["conn_matter"] is False  # Ethernet is not Thread

    code = client.put(f"/api/codes/{code['id']}", json={"conn_zwave_lr": True}).json()
    assert code["conn_zwave_lr"] is True
    assert code["conn_ethernet"] is True  # untouched by an update that does not name it

    code = client.put(f"/api/codes/{code['id']}", json={"conn_ethernet": False}).json()
    assert code["conn_ethernet"] is False
    assert code["conn_zwave_lr"] is True


def test_export_then_replace_import_keeps_new_ticks(client):
    client.post("/api/codes", json={"name": "Shade", "qr_payload": MATTER_QR, "conn_ethernet": True, "conn_zwave_lr": True})
    exported = client.get("/api/export").text
    client.post("/api/codes", json={"name": "Other", "manual_code": "12345", "code_type": "other", "custom_standard": "X"})
    assert client.post("/api/import", json={"data": exported}).status_code == 200
    codes = {c["name"]: c for c in client.get("/api/vault").json()["codes"]}
    assert set(codes) == {"Shade"}
    assert codes["Shade"]["conn_ethernet"] is True
    assert codes["Shade"]["conn_zwave_lr"] is True


def test_older_export_loads_with_new_ticks_off(client):
    assert client.post("/api/import", json={"data": EXPORT_205}).status_code == 200
    codes = client.get("/api/vault").json()["codes"]
    assert codes
    assert all(c["conn_ethernet"] is False and c["conn_zwave_lr"] is False for c in codes)
