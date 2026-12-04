"""桥清单封印：桥盘台封印徽只读清单，与挂缆闸同源。"""


def test_清单回封印徽同源(开桥挂口):
    client, 桥号 = 开桥挂口
    行0 = [x for x in client.get("/桥盘台").json() if x["桥号"] == 桥号][0]
    assert 行0["封印态"] == "未封"
    assert 行0["桥封号"] == ""
    assert 行0["票态"] == ""

    client.post("/封印拆桥", json={"桥号": 桥号, "帧号": "f-1"})
    行1 = [x for x in client.get("/桥盘台").json() if x["桥号"] == 桥号][0]
    assert 行1["封印态"] == "已封"
    assert 行1["桥封号"].startswith("桥封")
    assert 行1["票态"] == "贴"
    assert 行1["帧号"] == "f-1"
    assert 行1["桥封号"] != "f-1"
    # 挂缆闸读同一桥盘台列：封印后挂缆红，且落不进缆单
    from tests.conftest import 错码
    r = client.post("/挂缆入桥", json={"桥号": 桥号})
    assert r.status_code == 400 and 错码(r) == "封印桥禁挂"
    缆 = client.get("/挂缆单").json()
    assert [x for x in 缆 if x["桥号"] == 桥号] == []


def test_空桩实装状态(client):
    行 = {x["名"]: x for x in client.get("/空桩").json()}
    assert 行["拆桥封印写"]["态"] == "实"
    assert 行["桥清单封印"]["态"] == "实"
    # 其余仍为空桩
    assert 行["忙点拆缆拒"]["态"] == "空"
