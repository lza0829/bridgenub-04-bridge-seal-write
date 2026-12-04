from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("数据目录", str(tmp_path))
    from app import seed
    import app.db as dbmod

    dbmod.数据目录 = Path(tmp_path)
    dbmod.库路径 = Path(tmp_path) / "桥纽.db"
    seed.初始化库()
    from app.main import app

    return TestClient(app)


@pytest.fixture()
def 开桥挂口(client):
    """清台 → 成对 → 域甲建一座开桥；挂缆口与封印口已拆开。"""
    client.post("/演示清台")
    client.post("/演示成对")
    桥号 = client.post("/演示建桥", json={"域号": "域甲"}).json()["桥号"]
    return client, 桥号


def 错码(r) -> str:
    return r.json()["detail"]["错码"]
