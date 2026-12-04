def test_demo_portal_is_served_at_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Vastra Demo Hub" in response.text
    assert "/legacy/test-ui/" in response.text
    assert 'id="legacy-demo-link"' in response.text
    assert 'legacyUrl.port = "8000"' in response.text
    assert 'new URL("/test-ui/", window.location.href)' in response.text
    assert 'href="/router-v2/docs"' in response.text
    assert 'routerApiUrl.port = "8300"' in response.text


def test_browser_workbench_is_served(client):
    response = client.get("/ui/")
    assert response.status_code == 200
    assert "Vastra API Workbench" in response.text
    assert "Run read-only smoke checks" in response.text
