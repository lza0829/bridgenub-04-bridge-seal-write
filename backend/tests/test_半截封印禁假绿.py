"""半截封印禁假绿：半写只挂袋不发票不翻态，拉起后桥盘/挂闸仍是未封印。"""
from tests.conftest import 错码


def test_半写袋挂起桥盘仍未封可点验(开桥挂口):
    client, 桥号 = 开桥挂口
    r = client.post(
        "/封印半写", json={"袋键": "half-t1", "桥号": 桥号, "帧号": "frame-7"}
    )
    assert r.status_code == 200
    assert r.json()["收口"] == "挂起"
    桥 = [x for x in client.get("/桥盘台").json() if x["桥号"] == 桥号][0]
    assert 桥["封印态"] == "未封"
    assert 桥["桥封号"] == ""
    assert client.get("/封印票", params={"桥号": 桥号}).json() == []
    # 挂闸依旧绿：禁假封印绿
    挂 = client.post("/挂缆入桥", json={"桥号": 桥号})
    assert 挂.status_code == 200
    assert 挂.json()["封印证"]["封印态"] == "未封"
    # 半写袋可点验
    袋 = client.get("/封印半写袋").json()
    assert [x for x in 袋 if x["袋键"] == "half-t1" and x["桥号"] == 桥号]


def test_半写袋未收口禁贴新票(开桥挂口):
    client, 桥号 = 开桥挂口
    client.post("/封印半写", json={"袋键": "half-t2", "桥号": 桥号})
    r = client.post("/封印拆桥", json={"桥号": 桥号})
    assert r.status_code == 400
    assert 错码(r) == "半写袋挂起"
    桥 = [x for x in client.get("/桥盘台").json() if x["桥号"] == 桥号][0]
    assert 桥["封印态"] == "未封"


def test_收口弃袋后可正式封印(开桥挂口):
    client, 桥号 = 开桥挂口
    client.post("/封印半写", json={"袋键": "half-t3", "桥号": 桥号})
    assert client.post("/收口半写袋", json={"袋键": "half-t3"}).status_code == 200
    r = client.post("/封印拆桥", json={"桥号": 桥号})
    assert r.status_code == 200
    assert r.json()["封印证"]["封印态"] == "已封"
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "通过"


def test_半写袋与正常封印袋分键(开桥挂口):
    client, 桥号 = 开桥挂口
    client.post("/封印半写", json={"袋键": "half-t4", "桥号": 桥号})
    # 正常袋走封印票表，半写袋走封印半写袋，互不串键
    client.post("/收口半写袋", json={"袋键": "half-t4"})
    client.post("/封印拆桥", json={"桥号": 桥号})
    assert len(client.get("/封印半写袋").json()) == 0
    票 = client.get("/封印票", params={"桥号": 桥号}).json()
    assert len(票) == 1 and 票[0]["票态"] == "贴"
    # 半写袋键不得出现在桥封号里
    assert 票[0]["桥封号"] != "half-t4"
    assert 票[0]["桥封号"].startswith("桥封")


def test_动画帧号入库不许冒充桥封(开桥挂口):
    client, 桥号 = 开桥挂口
    r = client.post(
        "/封印拆桥", json={"桥号": 桥号, "帧号": "frame-冒充-001"}
    )
    assert r.status_code == 200
    印证 = r.json()["封印证"]
    assert 印证["桥封号"] != "frame-冒充-001"
    assert 印证["桥封号"].startswith("桥封")
    票 = client.get("/封印票", params={"桥号": 桥号}).json()[0]
    assert 票["帧号"] == "frame-冒充-001"
    assert 票["桥封号"] != 票["帧号"]
    核 = client.get("/桥纽核").json()
    assert not any("帧号冒充" in x for x in 核["问题"])
