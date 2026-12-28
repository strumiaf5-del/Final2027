"""Tests del flujo de auth: login, /auth/me, logout."""
def test_login_success(client):
    """Login con admin de test → 200 + access_token."""
    resp = client.post(
        "/auth/login",
        json={"email": "test-admin@lgmdm.test", "password": "TestAdmin1234"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert len(data["access_token"]) > 50
    assert data.get("token_type") in ("bearer", "Bearer")


def test_login_wrong_password(client):
    """Login con password incorrecta → 401."""
    resp = client.post(
        "/auth/login",
        json={"email": "test-admin@lgmdm.test", "password": "wrong-password"},
    )
    assert resp.status_code == 401


def test_login_unknown_email(client):
    """Login con email inexistente → 401."""
    resp = client.post(
        "/auth/login",
        json={"email": "nobody@nowhere.test", "password": "TestAdmin1234"},
    )
    assert resp.status_code == 401


def test_auth_me(client, auth_headers):
    """GET /auth/me con token válido → 200 + datos del user."""
    resp = client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "test-admin@lgmdm.test"
    assert data["role"] == "admin"
    assert data["status"] == "approved"


def test_auth_me_no_token(clean_client):
    """GET /auth/me sin token → 401."""
    resp = clean_client.get("/auth/me")
    assert resp.status_code == 401


def test_auth_me_invalid_token(clean_client):
    """GET /auth/me con token inválido → 401."""
    resp = clean_client.get("/auth/me", headers={"Authorization": "Bearer fake-token-12345"})
    assert resp.status_code == 401


def test_corrupt_users_db_fails_loud(tmp_path, monkeypatch):
    """FIX M1: una DB de usuarios corrupta aborta con 500 al leerla — nunca
    devuelve {"users": {}} en silencio (un _save posterior borraría la base)."""
    import pytest
    from fastapi import HTTPException

    import auth

    bad = tmp_path / "users_db.json"
    bad.write_text("{esto no es json valido", encoding="utf-8")
    monkeypatch.setattr(auth, "USERS_DB_PATH", str(bad))
    with pytest.raises(HTTPException) as excinfo:
        auth._load_db()
    assert excinfo.value.status_code == 500
    # Y el archivo real sigue intacto (no fue pisado por un {} vacío).
    assert bad.read_text(encoding="utf-8") == "{esto no es json valido"


def test_existing_admin_gets_configured_password_once(tmp_path, monkeypatch):
    import json

    import auth

    db_path = tmp_path / "users_db.json"
    legacy_admin = {
        "id": "legacy-admin",
        "email": auth.ADMIN_EMAIL,
        "password_hash": auth._hash_password("old-generated-password"),
        "role": "admin",
        "status": "approved",
        "name": "Admin",
    }
    db_path.write_text(json.dumps({"users": {"legacy-admin": legacy_admin}}), encoding="utf-8")
    monkeypatch.setattr(auth, "USERS_DB_PATH", str(db_path))
    monkeypatch.setattr(auth, "AUTH_DISABLED", False)
    monkeypatch.setattr(auth, "ADMIN_PASSWORD", "configured-admin-password")

    auth.bootstrap_admin()

    stored = auth._load_db()
    password_hash = stored["users"]["legacy-admin"]["password_hash"]
    assert auth._verify_password("configured-admin-password", password_hash)
    assert stored[auth._ADMIN_PASSWORD_BOOTSTRAP_KEY] is True

    monkeypatch.setattr(auth, "ADMIN_PASSWORD", "changed-environment-password")
    auth.bootstrap_admin()
    stored = auth._load_db()
    assert auth._verify_password("configured-admin-password", stored["users"]["legacy-admin"]["password_hash"])


def test_auth_configuration_defaults_and_requires_admin_password(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    backend_dir = Path(__file__).resolve().parents[1]

    def import_auth(auth_disabled, admin_password):
        env = os.environ.copy()
        for key in ("AUTH_DISABLED", "ADMIN_PASSWORD", "JWT_SECRET", "USERS_DB_PATH"):
            env.pop(key, None)
        env["JWT_SECRET"] = "test-only-secret-not-for-production"
        env["USERS_DB_PATH"] = str(tmp_path / "users_db.json")
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHON_DOTENV_DISABLED"] = "1"
        if auth_disabled is not None:
            env["AUTH_DISABLED"] = auth_disabled
        if admin_password is not None:
            env["ADMIN_PASSWORD"] = admin_password
        return subprocess.run(
            [sys.executable, "-c", "import auth; print(auth.AUTH_DISABLED)"],
            cwd=backend_dir,
            env=env,
            capture_output=True,
            check=False,
            text=True,
        )

    default_auth = import_auth(None, "configured-admin-password")
    assert default_auth.returncode == 0, default_auth.stderr
    assert default_auth.stdout.strip() == "False"

    missing_admin_password = import_auth("0", None)
    assert missing_admin_password.returncode != 0
    assert "ADMIN_PASSWORD debe configurarse" in missing_admin_password.stderr

    explicit_dev_bypass = import_auth("1", None)
    assert explicit_dev_bypass.returncode == 0, explicit_dev_bypass.stderr
    assert explicit_dev_bypass.stdout.strip() == "True"
