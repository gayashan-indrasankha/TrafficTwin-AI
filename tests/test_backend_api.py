"""The API answers /health, uses one error shape and never leaks internal details."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.errors import ApiError
from backend.app.main import create_app
from backend.app.settings import REPO_ROOT, Settings

STUB_ROUTES = [
]


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.json().keys() == {"error"}
    error = response.json()["error"]
    assert error.keys() == {"code", "message", "details"}
    assert error["code"] == code
    assert error["message"]
    return error


def test_health_reports_status_and_versions(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["api_version"] == "0.1.0"
    assert body["python_version"].startswith("3.11.")


def test_unknown_job_does_not_echo_a_path(client):
    response = client.get("/api/v1/jobs/D%3A%5Cprivate%5Cclip.mp4")
    assert_error(response, 404, "job_not_found")
    assert "private" not in response.text


def test_the_analysis_route_does_not_accept_uploads(client):
    response = client.post("/api/v1/video/analyses", content=b"synthetic", headers={"Content-Type": "video/mp4"})
    assert_error(response, 400, "invalid_input")


@pytest.mark.parametrize(("method", "path"), STUB_ROUTES)
def test_unfinished_routes_say_so_and_return_no_data(client, method, path):
    error = assert_error(client.request(method, f"/api/v1{path}"), 501, "not_built_yet")
    assert error["details"]["task"].startswith("TT-")


def test_every_architecture_route_exists(client):
    documented = {
        (method.upper(), path) for path, methods in client.get("/openapi.json").json()["paths"].items() for method in methods
    }
    assert len(documented) == 27
    assert {
        ("GET", "/api/v1/networks"),
        ("GET", "/api/v1/networks/{network_id}"),
        ("POST", "/api/v1/predictions/scenario"),
        ("POST", "/api/v1/forecasts"),
        ("GET", "/api/v1/forecasts/options"),
        ("GET", "/api/v1/datasets"),
        ("GET", "/api/v1/datasets/{dataset_id}"),
        ("GET", "/api/v1/observations"),
        ("GET", "/api/v1/observations/options"),
        ("GET", "/api/v1/calibrations/{calibration_id}"),
        ("GET", "/api/v1/calibrations/{calibration_id}/evidence"),
    } <= documented
    assert {("POST", "/api/v1/simulations"), ("GET", "/api/v1/simulations/{run_id}")} <= documented
    assert all(path.startswith("/api/v1/") for _, path in documented)


def test_unknown_address_and_wrong_method_use_the_error_shape(client):
    assert_error(client.get("/api/v1/nothing-here"), 404, "not_found")
    response = client.post("/api/v1/health")
    assert_error(response, 405, "method_not_allowed")
    assert response.headers["allow"] == "GET"


def test_invalid_input_is_400_and_does_not_repeat_the_value(settings):
    app = create_app(settings)

    @app.get("/echo")
    def echo(count: int) -> int:
        return count

    with TestClient(app) as client:
        response = client.get("/echo", params={"count": "private-text"})
    error = assert_error(response, 400, "invalid_input")
    assert error["details"]["fields"][0]["field"] == "query.count"
    assert "private-text" not in response.text


def test_a_route_can_report_an_unsupported_domain(settings):
    app = create_app(settings)

    @app.get("/unsupported")
    def unsupported() -> None:
        raise ApiError(422, "unsupported_domain", "Demand is outside the tested range.", {"max_vph": 1})

    with TestClient(app) as client:
        error = assert_error(client.get("/unsupported"), 422, "unsupported_domain")
    assert error["details"] == {"max_vph": 1}


def test_unexpected_errors_do_not_leak_details(settings, caplog):
    app = create_app(settings)

    @app.get("/broken")
    def broken() -> None:
        raise RuntimeError("secret path D:/private/clip.mp4")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/broken")
    assert_error(response, 500, "internal_error")
    assert "private" not in response.text
    assert "secret path" in caplog.text  # the cause is still in the server log


def test_settings_read_the_environment_and_ignore_empty_values(monkeypatch, tmp_path):
    monkeypatch.setenv("TT_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TT_ARTIFACTS_DIR", "")
    monkeypatch.setenv("TT_DATABASE_PATH", "artifacts/other.sqlite3")
    settings = Settings(_env_file=None)
    assert settings.data_dir == tmp_path.resolve()
    assert settings.artifacts_dir == REPO_ROOT / "artifacts"
    assert settings.database_path == REPO_ROOT / "artifacts" / "other.sqlite3"


@pytest.mark.parametrize("inside", [".", "data/raw", str(REPO_ROOT / "data")])
def test_raw_data_inside_the_repository_is_refused(inside):
    with pytest.raises(ValidationError, match="outside the repository"):
        Settings(_env_file=None, data_dir=inside)
