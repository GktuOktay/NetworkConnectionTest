def test_bulk_metrics_missing_api_key(client, sample_metric):
    res = client.post("/api/metrics/bulk", json=[sample_metric])
    assert res.status_code == 401


def test_bulk_metrics_invalid_api_key(client, sample_metric):
    res = client.post(
        "/api/metrics/bulk",
        json=[sample_metric],
        headers={"Authorization": "Bearer wrong-key"},
    )
    assert res.status_code == 403


def test_bulk_metrics_accepts_bearer_and_raw_key(client, sample_metric):
    ok_bearer = client.post(
        "/api/metrics/bulk",
        json=[sample_metric],
        headers={"Authorization": "Bearer dev-api-key"},
    )
    assert ok_bearer.status_code == 200

    # Different timestamp/target to avoid unique conflict
    sample_metric["target"] = "1.1.1.1"
    ok_raw = client.post(
        "/api/metrics/bulk",
        json=[sample_metric],
        headers={"Authorization": "dev-api-key"},
    )
    assert ok_raw.status_code == 200


def test_public_get_status_no_auth(client):
    res = client.get("/api/system/status")
    assert res.status_code == 200
