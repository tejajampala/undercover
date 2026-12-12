def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_every_operation_has_an_id_and_summary(client):
    for path in client.get("/openapi.json").json()["paths"].values():
        for operation in path.values():
            assert operation["operationId"]
            assert operation["description"]
            assert "\n" not in operation["description"]
