"""封印后禁挂：封印成功须核回桥号/所属域/封印时，桥态进封印，没证还挂绿算错。"""
from tests.conftest import 错码


def test_封印成功核回桥号域时桥态(开桥挂口):
    client, 桥号 = 开桥挂口
    r = client.post("/封印拆桥", json={"桥号": 桥号, "帧号": "frame-1"})
    assert r.status_code == 200
    印证 = r.json()["封印证"]
    assert 印证["桥号"] == 桥号
    assert 印证["所属域"] == "域甲"
    assert 印证["封印态"] == "已封"
    assert 印证["桥态"] == "开"  # 桥态进封印票
    assert 印证["桥封号"].startswith("桥封")
    assert 印证["封印时"]

    # 票可按桥号回翻，且只有一张活票
    票 = client.get("/封印票", params={"桥号": 桥号}).json()
    活 = [t for t in 票 if t["票态"] == "贴"]
    assert len(活) == 1
    assert 活[0]["桥号"] == 桥号
    assert 活[0]["所属域"] == "域甲"
    assert 活[0]["桥态"] == "开"
    assert 活[0]["帧号"] == "frame-1"
    assert 活[0]["桥封号"] != "frame-1"  # 动画帧号不许落库冒充桥封


def test_封印后挂缆红(开桥挂口):
    client, 桥号 = 开桥挂口
    assert client.post("/封印拆桥", json={"桥号": 桥号}).status_code == 200
    r = client.post("/挂缆入桥", json={"桥号": 桥号})
    assert r.status_code == 400
    assert 错码(r) == "封印桥禁挂"
    缆 = client.get("/挂缆单").json()
    assert all(x["桥号"] != 桥号 or x["态"] == "卸" for x in 缆)


def test_挂缆回包必带封印证(开桥挂口):
    client, 桥号 = 开桥挂口
    r = client.post("/挂缆入桥", json={"桥号": 桥号})
    assert r.status_code == 200
    印证 = r.json()["封印证"]
    assert 印证["桥号"] == 桥号
    assert 印证["封印态"] == "未封"
    assert "所属域" in 印证 and "桥态" in 印证


def test_邻桥封印票贴不过来(开桥挂口):
    client, 桥号 = 开桥挂口
    邻桥 = client.post("/演示建桥", json={"域号": "域甲"}).json()["桥号"]
    client.post("/封印拆桥", json={"桥号": 邻桥})
    # 邻桥的票对本桥无效：本桥仍可挂缆（闸只读本桥印证）
    r = client.post("/挂缆入桥", json={"桥号": 桥号})
    assert r.status_code == 200
    assert r.json()["封印证"]["封印态"] == "未封"
    # 邻桥自身仍红
    assert 错码(client.post("/挂缆入桥", json={"桥号": 邻桥})) == "封印桥禁挂"


def test_桥封号禁手填(开桥挂口):
    client, 桥号 = 开桥挂口
    r = client.post(
        "/封印拆桥", json={"桥号": 桥号, "桥封号": "手填-票-001"}
    )
    assert r.status_code == 400
    assert 错码(r) == "桥封号禁手填"
    桥 = [x for x in client.get("/桥盘台").json() if x["桥号"] == 桥号][0]
    assert 桥["封印态"] == "未封"
    assert 桥["桥封号"] == ""


def test_桥纽核回封印有无与桥号桥态(开桥挂口):
    client, 桥号 = 开桥挂口
    client.post("/封印拆桥", json={"桥号": 桥号})
    核 = client.get("/桥纽核").json()
    assert 核["核对位"] == "通过"
    项 = [x for x in 核["封印项"] if x["桥号"] == 桥号][0]
    assert 项["封印态"] == "已封"
    assert 项["桥封号"].startswith("桥封")
    assert 项["桥态"] == "开"
