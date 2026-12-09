from getpass import getpass

from fastapi.testclient import TestClient

from app.config import settings

from app.main import app


ORIGIN = "http://127.0.0.1:5173"


def require_status(response, expected):

    assert response.status_code == expected, (
        f"{response.request.method} "
        f"{response.request.url.path}: "
        f"expected {expected}, "
        f"received {response.status_code}"
    )


def main():

    if settings.APP_DB_HOST not in {
        "127.0.0.1",
        "localhost",
        "::1"
    }:

        raise RuntimeError(
            "Run this smoke test against the local database."
        )

    if ORIGIN not in settings.AUTH_ALLOWED_ORIGINS:

        raise RuntimeError(
            "Local origin is not configured."
        )

    if settings.AUTH_COOKIE_SECURE:

        raise RuntimeError(
            "Local HTTP smoke testing requires "
            "AUTH_COOKIE_SECURE=false."
        )

    email = input("Verified admin email: ").strip()

    password = getpass("Account password: ")

    entry_id = None

    with TestClient(
        app,
        base_url=ORIGIN,
        headers={"Origin": ORIGIN}
    ) as client:

        try:

            response = client.get("/health")

            require_status(response, 200)

            print("PASS: Application health")

            response = client.get("/api/v1/auth/me")

            require_status(response, 401)

            print("PASS: Unauthenticated access blocked")

            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": email,
                    "password": password
                }
            )

            require_status(response, 200)

            print("PASS: Verified account login")

            response = client.get("/api/v1/auth/me")

            require_status(response, 200)

            print("PASS: Session authentication")

            response = client.get("/api/v1/admin/access")

            require_status(response, 200)

            assert response.json()["is_admin"] is True

            print("PASS: Administrator authorization")

            response = client.get("/api/v1/admin/summary")

            require_status(response, 200)

            print("PASS: Platform statistics")

            response = client.get("/api/v1/admin/users")

            require_status(response, 200)

            print("PASS: User directory")

            response = client.get("/api/v1/admin/audit")

            require_status(response, 200)

            print("PASS: Security audit log")

            response = client.get("/api/v1/history")

            require_status(response, 200)

            history = response.json()["entries"]

            if sum(not item["saved"] for item in history) >= 50:

                raise RuntimeError(
                    "History is full. Remove one unsaved "
                    "result before running the smoke test."
                )

            if sum(item["saved"] for item in history) >= 20:

                raise RuntimeError(
                    "Saved library is full. Unsave one "
                    "result before running the smoke test."
                )

            response = client.post(
                "/api/v1/query",
                json={"question": "Count customers"}
            )

            require_status(response, 200)

            result = response.json()

            entry_id = result.get("id")

            assert entry_id is not None, (
                "Query history was not persisted."
            )

            rows = result["result"]["rows"]

            assert len(rows) == 1

            first_row = rows[0]

            values = (
                first_row.values()
                if isinstance(first_row, dict)
                else first_row
            )

            assert any(
                str(value) == "5000"
                for value in values
            )

            print("PASS: Real AI query returned 5000 customers")

            response = client.get(
                f"/api/v1/history/{entry_id}"
            )

            require_status(response, 200)

            assert response.json()["id"] == entry_id

            print("PASS: Query history persistence")

            response = client.patch(
                f"/api/v1/history/{entry_id}/saved",
                json={"saved": True}
            )

            require_status(response, 200)

            assert response.json()["saved"] is True

            print("PASS: Saved result")

            response = client.post("/api/v1/auth/logout")

            require_status(response, 204)

            response = client.get("/api/v1/auth/me")

            require_status(response, 401)

            print("PASS: Logout and session revocation")

            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": email,
                    "password": password
                }
            )

            require_status(response, 200)

            response = client.get(
                f"/api/v1/history/{entry_id}"
            )

            require_status(response, 200)

            assert response.json()["saved"] is True

            print("PASS: Saved result survives logout and login")

            print("ALL RELEASE SMOKE CHECKS PASSED")

        finally:

            if entry_id:

                response = client.delete(
                    f"/api/v1/history/{entry_id}"
                )

                if response.status_code == 204:

                    print("Temporary query result removed")

                else:

                    print(
                        "Temporary query cleanup incomplete."
                    )

            client.post("/api/v1/auth/logout")

            del password


if __name__ == "__main__":

    main()
