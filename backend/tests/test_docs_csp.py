import re

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.mark.parametrize("path", ["/api/docs", "/docs"])
def test_swagger_docs_allow_trusted_resources_with_script_nonce(path: str) -> None:
    response = client.get(path)

    assert response.status_code == 200
    policy = response.headers["content-security-policy"]
    script_policy = next(
        directive for directive in policy.split("; ") if directive.startswith("script-src ")
    )
    nonce_match = re.search(r"'nonce-([^']+)'", script_policy)

    assert nonce_match is not None
    nonce = nonce_match.group(1)
    assert "'unsafe-inline'" not in script_policy
    assert "https://cdn.jsdelivr.net" in script_policy
    assert (
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net" in policy
    )
    assert "img-src 'self' data: https://fastapi.tiangolo.com" in policy
    assert "connect-src 'self'" in policy
    assert f'<script nonce="{nonce}">' in response.text
    assert "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css" in response.text
    assert "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js" in response.text
    assert "https://fastapi.tiangolo.com/img/favicon.png" in response.text


def test_openapi_schema_has_documentation_csp() -> None:
    response = client.get("/api/openapi.json")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert "content-security-policy" in response.headers


def test_swagger_oauth_redirect_uses_nonce_csp() -> None:
    response = client.get("/api/docs/oauth2-redirect")

    assert response.status_code == 200
    policy = response.headers["content-security-policy"]
    nonce_match = re.search(r"'nonce-([^']+)'", policy)

    assert nonce_match is not None
    assert f'nonce="{nonce_match.group(1)}"' in response.text


def test_normal_api_routes_do_not_receive_documentation_csp() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert "content-security-policy" not in response.headers
