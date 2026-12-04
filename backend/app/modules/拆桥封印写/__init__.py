"""拆桥封印写 —— 桥盘台侧封印权威（唯一落点）。

权威落点：桥盘台侧当家。
- 封印票、桥盘台.封印态/桥封号 只允许本模块写入；
- 挂缆闸（桥纽栈.挂缆入桥）只读本模块给出的印证，本身不持封印态；
- 动画帧号入单列，绝不能充当桥封号；桥封号一律台侧签发，前缀「桥封」；
- 半截封印只落半写袋，不碰票、不翻桥态，拉起后仍可点验。
"""
from __future__ import annotations

import json
import sqlite3

from app.db import 预置目录
from app.modules.桥纽栈 import 桥纽异常, 新号, 现在

桥封前缀 = "桥封"
票贴 = "贴"
票揭 = "揭"
未封 = "未封"
已封 = "已封"

料袋目录 = {
    "ok": "bridge_seal_ok",
    "torn": "bridge_seal_torn",
    "half": "bridge_seal_half",
}


def 初始化封印表(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 封印票 (
  桥封号 TEXT PRIMARY KEY,
  桥号 TEXT NOT NULL,
  所属域 TEXT NOT NULL,
  桥态 TEXT NOT NULL,
  封印时 TEXT NOT NULL,
  帧号 TEXT NOT NULL DEFAULT '',
  票态 TEXT NOT NULL DEFAULT '贴',
  揭封时 TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS 票_一桥一票
  ON 封印票(桥号) WHERE 票态='贴';
CREATE TABLE IF NOT EXISTS 封印半写袋 (
  袋键 TEXT PRIMARY KEY,
  桥号 TEXT NOT NULL,
  所属域 TEXT NOT NULL,
  桥态 TEXT NOT NULL,
  封印时 TEXT NOT NULL,
  帧号 TEXT NOT NULL DEFAULT '',
  入袋时 TEXT NOT NULL,
  收口 TEXT NOT NULL DEFAULT '挂起'
);
"""
    )
    _加列(c, "桥盘台", "封印态", f"TEXT NOT NULL DEFAULT '{未封}'")
    _加列(c, "桥盘台", "桥封号", "TEXT NOT NULL DEFAULT ''")
    _加列(c, "桥盘台", "争代", "INTEGER NOT NULL DEFAULT 0")


def _加列(c, 表: str, 列: str, 声明: str) -> None:
    try:
        c.execute(f"ALTER TABLE {表} ADD COLUMN {列} {声明}")
    except sqlite3.OperationalError:
        pass  # 旧库已具该列


def _取桥(c, 桥号: str):
    if not 桥号:
        桥 = c.execute(
            "SELECT * FROM 桥盘台 ORDER BY 建时 DESC, rowid DESC LIMIT 1"
        ).fetchone()
    else:
        桥 = c.execute("SELECT * FROM 桥盘台 WHERE 桥号=?", (桥号,)).fetchone()
    if not 桥:
        raise 桥纽异常("桥号落空，无此桥盘", "桥不存在")
    return 桥


def 查活票(c, 桥号: str):
    """本桥当前贴着的票；邻桥的票永远不会从这里返回。"""
    return c.execute(
        "SELECT * FROM 封印票 WHERE 桥号=? AND 票态=?",
        (桥号, 票贴),
    ).fetchone()


def 桥封印证(c, 桥号: str) -> dict:
    """挂缆闸与桥盘台封印徽的同源读数。"""
    桥 = c.execute(
        "SELECT 桥号, 所属域, 态, 封印态, 桥封号 FROM 桥盘台 WHERE 桥号=?",
        (桥号,),
    ).fetchone()
    if not 桥:
        raise 桥纽异常("桥号落空，无此桥盘", "桥不存在")
    票 = 查活票(c, 桥号)
    return {
        "桥号": 桥["桥号"],
        "所属域": 桥["所属域"],
        "桥态": 桥["态"],
        "封印态": 桥["封印态"],
        "桥封号": 桥["桥封号"],
        "封印时": 票["封印时"] if 票 else "",
    }


def 封印拆桥(c, 桥号: str = "", 帧号: str = "", 手填票号: str = "") -> dict:
    """台侧签发封印票；票与桥态同笔落库，败者失败闭。"""
    if 手填票号:
        raise 桥纽异常("桥封号由台侧签发，运营禁止手填", "桥封号禁手填")
    桥 = _取桥(c, 桥号)
    起代 = 桥["争代"]
    c.isolation_level = None
    try:
        c.execute("BEGIN IMMEDIATE")
        桥 = c.execute(
            "SELECT * FROM 桥盘台 WHERE 桥号=?", (桥["桥号"],)
        ).fetchone()
        if 桥["封印态"] == 已封:
            raise 桥纽异常("桥已封印，不可重贴票", "桥已封印")
        if c.execute(
            "SELECT 1 FROM 封印半写袋 WHERE 桥号=? AND 收口='挂起'",
            (桥["桥号"],),
        ).fetchone():
            raise 桥纽异常("半截封印袋未收口，禁贴新票", "半写袋挂起")
        if 桥["争代"] != 起代:
            raise 桥纽异常(
                "封印与挂缆同窗，挂缆先登，封印失败闭", "封印挂缆对撞"
            )
        ts = 现在()
        票号 = 新号(桥封前缀)
        c.execute(
            """
            INSERT INTO 封印票(桥封号, 桥号, 所属域, 桥态, 封印时, 帧号, 票态, 揭封时)
            VALUES(?,?,?,?,?,?,?,?)
            """,
            (票号, 桥["桥号"], 桥["所属域"], 桥["态"], ts, 帧号 or "", 票贴, ""),
        )
        c.execute(
            "UPDATE 桥盘台 SET 封印态=?, 桥封号=? WHERE 桥号=?",
            (已封, 票号, 桥["桥号"]),
        )
        c.commit()
    except BaseException:
        c.rollback()
        raise
    return {"ok": True, "封印证": 桥封印证(c, 桥["桥号"])}


def 揭封印(c, 桥号: str = "") -> dict:
    """解封拨杆：证（活票）与态同笔清，旧票留揭底。"""
    桥 = _取桥(c, 桥号)
    c.isolation_level = None
    try:
        c.execute("BEGIN IMMEDIATE")
        票 = 查活票(c, 桥["桥号"])
        if not 票:
            raise 桥纽异常("桥本未封印，无封可揭", "桥未封印")
        ts = 现在()
        c.execute(
            "UPDATE 封印票 SET 票态=?, 揭封时=? WHERE 桥封号=?",
            (票揭, ts, 票["桥封号"]),
        )
        c.execute(
            "UPDATE 桥盘台 SET 封印态=?, 桥封号='' WHERE 桥号=?",
            (未封, 桥["桥号"]),
        )
        c.commit()
    except BaseException:
        c.rollback()
        raise
    return {"ok": True, "旧桥封号": 票["桥封号"], "揭封时": ts,
            "封印证": 桥封印证(c, 桥["桥号"])}


def 封印半写(c, 袋键: str, 桥号: str = "", 帧号: str = "") -> dict:
    """半截封印：只进半写袋挂起，不发票、不翻桥态（禁假封印绿）。"""
    if not 袋键:
        raise 桥纽异常("半写袋缺袋键", "袋键缺")
    if c.execute(
        "SELECT 1 FROM 封印半写袋 WHERE 袋键=?", (袋键,)
    ).fetchone():
        raise 桥纽异常("半写袋键重复", "袋键重复")
    桥 = _取桥(c, 桥号)
    ts = 现在()
    c.execute(
        """
        INSERT INTO 封印半写袋(袋键, 桥号, 所属域, 桥态, 封印时, 帧号, 入袋时, 收口)
        VALUES(?,?,?,?,?,?,?,'挂起')
        """,
        (袋键, 桥["桥号"], 桥["所属域"], 桥["态"], ts, 帧号 or "", ts),
    )
    c.commit()
    return {"ok": True, "袋键": 袋键, "桥号": 桥["桥号"], "收口": "挂起"}


def 收口半写袋(c, 袋键: str) -> dict:
    行 = c.execute(
        "SELECT * FROM 封印半写袋 WHERE 袋键=?", (袋键,)
    ).fetchone()
    if not 行:
        raise 桥纽异常("半写袋不存在", "袋不存在")
    c.execute(
        "UPDATE 封印半写袋 SET 收口='已弃' WHERE 袋键=?", (袋键,)
    )
    c.commit()
    return {"ok": True, "袋键": 袋键, "收口": "已弃"}


def 列半写袋(c, 只看挂起: bool = True):
    sql = "SELECT * FROM 封印半写袋"
    if 只看挂起:
        sql += " WHERE 收口='挂起'"
    return [dict(r) for r in c.execute(sql + " ORDER BY 入袋时").fetchall()]


def 列票(c, 桥号: str = ""):
    if 桥号:
        rows = c.execute(
            "SELECT * FROM 封印票 WHERE 桥号=? ORDER BY 封印时 DESC", (桥号,)
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT * FROM 封印票 ORDER BY 封印时 DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def _回翻未封开桥(c):
    """料袋空桥号：按桥号回翻最新一座未封印开桥（样张按桥号回翻）。"""
    桥 = c.execute(
        "SELECT * FROM 桥盘台 WHERE 态='开' AND 封印态=? "
        "ORDER BY 建时 DESC, rowid DESC LIMIT 1",
        (未封,),
    ).fetchone()
    if not 桥:
        raise 桥纽异常("无未封印开桥可回翻", "无未封开桥")
    return 桥


def 料袋入(c, 料种: str, 袋: dict) -> dict:
    """按料种分键处理：ok 贴票 / half 只挂半写 / torn 整拒且桥封印空。

    单袋失败不拖垮同批其余袋：一律回 ok=False+错码 的回包。
    """
    if 料种 not in 料袋目录:
        return {"ok": False, "料种": 料种, "错码": "料种非法",
                "说明": "未知料袋种", "桥号": ""}
    try:
        桥号 = str(袋.get("桥号", "") or "")
        if not 桥号:
            桥号 = _回翻未封开桥(c)["桥号"]
        if 料种 == "half":
            回 = 封印半写(c, str(袋.get("袋键", "") or ""), 桥号,
                          str(袋.get("帧号", "") or ""))
            return {"ok": True, "料种": "half", **回}
        if 料种 == "torn":
            封印拆桥(c, 桥号, str(袋.get("帧号", "") or ""),
                     str(袋.get("桥封号", "") or ""))
            raise 桥纽异常("错码袋竟封印成功，台侧拒认", "错码袋误封")
        回 = 封印拆桥(
            c, 桥号, str(袋.get("帧号", "") or ""),
            str(袋.get("桥封号", "") or ""))
        return {"ok": True, "料种": "ok", "封印证": 回["封印证"]}
    except 桥纽异常 as e:
        return {"ok": False, "料种": 料种, "错码": e.错码,
                "说明": str(e), "桥号": str(袋.get("桥号", "") or "")}


def 读料袋文件(料种: str):
    目录 = 预置目录 / 料袋目录[料种]
    if not 目录.exists():
        return []
    出 = []
    for p in sorted(目录.glob("*.json")):
        with p.open(encoding="utf-8") as f:
            出.append((p.name, json.load(f)))
    return 出


def 料袋全入(c, 料种: str) -> list:
    return [
        {"文件": 名, **料袋入(c, 料种, 袋)}
        for 名, 袋 in 读料袋文件(料种)
    ]


def 核封印(c):
    """桥纽核回：桥号、封印有无、桥态逐项对拍，错码同屏。"""
    项 = []
    问题 = []
    for 桥 in c.execute("SELECT * FROM 桥盘台 ORDER BY 建时").fetchall():
        票 = 查活票(c, 桥["桥号"])
        行 = {
            "桥号": 桥["桥号"],
            "所属域": 桥["所属域"],
            "桥态": 桥["态"],
            "封印态": 桥["封印态"],
            "桥封号": 桥["桥封号"],
            "票态": 票["票态"] if 票 else "",
        }
        项.append(行)
        if 桥["封印态"] == 已封 and not 票:
            问题.append(f"[封印有态无票] 桥{桥['桥号']} 封印态已封却无活票")
        if 票 and 桥["封印态"] != 已封:
            问题.append(f"[封印有票无态] 桥{桥['桥号']} 票{票['桥封号']}在贴却未封")
        if 票:
            if 票["桥号"] != 桥["桥号"]:
                问题.append(f"[票桥不符] 票{票['桥封号']}挂在异桥上")
            if 票["所属域"] != 桥["所属域"]:
                问题.append(f"[票域不符] 票{票['桥封号']}域不回拍")
            if 票["桥态"] != 桥["态"]:
                问题.append(f"[票态漂移] 票{票['桥封号']}桥态{票['桥态']}≠{桥['态']}")
        if 桥["桥封号"] and not 桥["桥封号"].startswith(桥封前缀):
            问题.append(f"[桥封号伪] 桥{桥['桥号']}号{桥['桥封号']}无前缀{桥封前缀}")
        if 票 and 票["帧号"] and 票["桥封号"] == 票["帧号"]:
            问题.append(f"[帧号冒充桥封] 票{票['桥封号']}与动画帧号同号")
    for 袋 in c.execute(
        "SELECT * FROM 封印半写袋 WHERE 收口='挂起'"
    ).fetchall():
        if not c.execute(
            "SELECT 1 FROM 桥盘台 WHERE 桥号=?", (袋["桥号"],)
        ).fetchone():
            问题.append(f"[半写袋桥落空] 袋{袋['袋键']}")
    return 项, 问题


def 封印计数(c) -> dict:
    return {
        "封印数": c.execute(
            "SELECT COUNT(*) FROM 封印票 WHERE 票态=?", (票贴,)
        ).fetchone()[0],
        "揭封数": c.execute(
            "SELECT COUNT(*) FROM 封印票 WHERE 票态=?", (票揭,)
        ).fetchone()[0],
        "半写袋": c.execute(
            "SELECT COUNT(*) FROM 封印半写袋 WHERE 收口='挂起'"
        ).fetchone()[0],
    }
