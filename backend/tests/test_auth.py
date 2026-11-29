"""Auth endpoint tests: login, /auth/me."""
from conftest import auth_headers


def test_login_success_returns_token_and_user(client, users):
    resp = client.post(
        "/auth/login",
        json={"email": users["manager"]["email"], "password": users["manager"]["password"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "token" in body and body["token"]
    assert "user" in body
    assert body["user"]["email"] == users["manager"]["email"]


def test_login_wrong_password_401(client, users):
    resp = client.post(
        "/auth/login",
        json={"email": users["manager"]["email"], "password": "wrong-password"},
    )
    assert resp.status_code == 401


def test_me_with_token(client, manager_token, users):
    resp = client.get("/auth/me", headers=auth_headers(manager_token))
    assert resp.status_code == 200
    assert resp.json()["email"] == users["manager"]["email"]


def test_me_without_token_401(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_logout_revokes_token(client, manager_token):
    # Verify token works initially
    resp = client.get("/auth/me", headers=auth_headers(manager_token))
    assert resp.status_code == 200

    # Call logout
    logout_res = client.post("/auth/logout", headers=auth_headers(manager_token))
    assert logout_res.status_code == 200

    # Token should now be rejected as revoked
    post_logout_res = client.get("/auth/me", headers=auth_headers(manager_token))
    assert post_logout_res.status_code == 401
    assert "Invalid or expired token" in post_logout_res.json()["detail"]


def test_login_rate_limiting_locks_out_after_repeated_failures(client, users):
    bad_email = "brute_force_target@precedent.test"
    for _ in range(10):
        res = client.post("/auth/login", json={"email": bad_email, "password": "wrong"})
        assert res.status_code == 401

    # 11th attempt should trigger 429 Too Many Requests
    blocked_res = client.post("/auth/login", json={"email": bad_email, "password": "wrong"})
    assert blocked_res.status_code == 429
    assert "Too many failed login attempts" in blocked_res.json()["detail"]

