"""Session 3 tests: health, ask without documents, reservations, errors."""


def test_health_ok_with_mock_provider(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "provider": "mock"}


def test_ask_without_documents_says_not_found(client):
    response = client.post(
        "/ask", json={"question": "What are the library opening hours?"}
    )
    assert response.status_code == 200
    body = response.json()
    assert "could not find" in body["answer"].lower()
    assert body["citations"] == []


def test_ask_validation_error_has_unified_shape(client):
    response = client.post("/ask", json={"question": "hi"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"]
    assert body["error"]["details"]["errors"]


def test_create_and_get_reservation(client):
    created = client.post(
        "/reservations",
        json={
            "book_title": "Clean Code",
            "student_name": "Doha",
            "student_id": "20240123",
        },
    )
    assert created.status_code == 201
    reservation = created.json()
    assert reservation["reservation_id"].startswith("RES-")
    assert reservation["status"] == "reserved"
    assert reservation["book_title"] == "Clean Code"

    fetched = client.get(f"/reservations/{reservation['reservation_id']}")
    assert fetched.status_code == 200
    assert fetched.json() == reservation


def test_reserve_unknown_book_is_404_unified(client):
    response = client.post(
        "/reservations",
        json={
            "book_title": "A Book That Does Not Exist",
            "student_name": "Doha",
            "student_id": "20240123",
        },
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_get_missing_reservation_is_404_unified(client):
    response = client.get("/reservations/RES-NOPE1234")
    assert response.status_code == 404
    body = response.json()
    assert set(body.keys()) == {"error"}
    assert body["error"]["code"] == "not_found"
    assert body["error"]["details"]["reservation_id"] == "RES-NOPE1234"


def test_reservation_validation_error_shape(client):
    response = client.post(
        "/reservations",
        json={"book_title": "Clean Code", "student_name": "D", "student_id": "x!"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_unknown_path_is_404_unified(client):
    response = client.get("/no-such-endpoint")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
