"""揭封印再挂：拨杆一拨证与态同清；揭后挂缆允许，旧票揭底不发绿。"""
from tests.conftest import 错码


def test_解封拨杆证态同清(开桥挂口):
    client, 桥号 = 开桥挂口
    封 = client.post("/封印拆桥", json={"桥号": 桥号}).json()
    票号 = 封["封印证"]["桥封号"]
    r = client.post("/揭封印", json={"桥号": 桥号})
    assert r.status_code == 200
    印证 = r.json()["封印证"]
    assert 印证["封印态"] == "未封"
    assert 印证["桥封号"] == ""

    票 = client.get("/封印票", params={"桥号": 桥号}).json()
    assert len(票) == 1
    assert 票[0]["票态"] == "揭"
    assert 票[0]["桥封号"] == 票号
    assert 票[0]["揭封时"]
    桥 = [x for x in client.get("/桥盘台").json() if x["桥号"] == 桥号][0]
    assert 桥["封印态"] == "未封"
    assert 桥["桥封号"] == ""


def test_揭封印后再挂允许新水位(开桥挂口):
    client, 桥号 = 开桥挂口
    client.post("/封印拆桥", json={"桥号": 桥号})
    client.post("/揭封印", json={"桥号": 桥号})
    r = client.post("/挂缆入桥", json={"桥号": 桥号})
    assert r.status_code == 200
    assert r.json()["封印证"]["封印态"] == "未封"
    # 旧票是揭态，不能再当绿证
    assert 错码(client.post("/挂缆入桥", json={"桥号": 桥号})) == "口已挂缆"


def test_再封发新票旧票留揭(开桥挂口):
    client, 桥号 = 开桥挂口
    第一 = client.post("/封印拆桥", json={"桥号": 桥号}).json()
    client.post("/揭封印", json={"桥号": 桥号})
    第二 = client.post("/封印拆桥", json={"桥号": 桥号}).json()
    assert 第二["封印证"]["桥封号"] != 第一["封印证"]["桥封号"]
    assert 第二["封印证"]["桥封号"].startswith("桥封")
    票 = client.get("/封印票", params={"桥号": 桥号}).json()
    assert sorted(t["票态"] for t in 票) == ["揭", "贴"]


def test_未封桥揭封红(开桥挂口):
    client, 桥号 = 开桥挂口
    r = client.post("/揭封印", json={"桥号": 桥号})
    assert r.status_code == 400
    assert 错码(r) == "桥未封印"


def test_核证封印有无与错码同屏(开桥挂口):
    client, 桥号 = 开桥挂口
    client.post("/封印拆桥", json={"桥号": 桥号})
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "通过"
    client.post("/揭封印", json={"桥号": 桥号})
    核2 = client.get("/桥纽核").json()
    项 = [x for x in 核2["封印项"] if x["桥号"] == 桥号][0]
    assert 项["封印态"] == "未封"
    assert 项["桥封号"] == ""
