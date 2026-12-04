"""封印挂缆对撞：同窗并发，只许一笔成功，败者失败闭。

用法：python3 scripts/封印挂缆对撞.py [轮数]
不依赖网络服务，直接在临时 sqlite 库上开两条线程对撞：
- 封印线程 BEGIN IMMEDIATE 抢桥盘台写锁；
- 挂缆线程同抢，抢锁失败即整笔回滚（失败闭）；
- 即便两线程先后拿到锁，争代闸也保证先挂者登代、封印失败闭。
"""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))


def 新库(目录: Path) -> sqlite3.Connection:
    os.environ["数据目录"] = str(目录)
    import app.db as dbmod

    dbmod.数据目录 = 目录
    dbmod.库路径 = 目录 / "桥纽.db"
    from app import seed

    seed.初始化库()
    c = dbmod.连接()
    return c


def 备一座开桥(c: sqlite3.Connection) -> str:
    from app.modules import 桥纽栈

    桥纽栈.演示清台(c)
    桥纽栈.演示成对(c)
    return 桥纽栈.演示建桥(c, "域甲")["桥号"]


def 跑一轮(目录: Path, 桥号: str) -> dict:
    import app.db as dbmod
    from app.modules import 桥纽栈, 拆桥封印写

    果 = {"封印": None, "挂缆": None}
    障 = []

    def 封印程():
        cc = dbmod.连接()
        try:
            拆桥封印写.封印拆桥(cc, 桥号)
            果["封印"] = "成"
        except 桥纽栈.桥纽异常 as e:
            果["封印"] = f"败:{e.错码}"
        except sqlite3.OperationalError as e:
            果["封印"] = f"败闭:{e}"
        finally:
            cc.close()

    def 挂缆程():
        cc = dbmod.连接()
        try:
            桥纽栈.挂缆入桥(cc, 桥号)
            果["挂缆"] = "成"
        except 桥纽栈.桥纽异常 as e:
            果["挂缆"] = f"败:{e.错码}"
        except sqlite3.OperationalError as e:
            果["挂缆"] = f"败闭:{e}"
        finally:
            cc.close()

    t1 = threading.Thread(target=封印程)
    t2 = threading.Thread(target=挂缆程)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    成功数 = sum(1 for v in 果.values() if v == "成")
    if 成功数 != 1:
        障.append(f"应恰好一笔成功，实得{成功数}：{果}")

    c = dbmod.连接()
    try:
        桥 = c.execute(
            "SELECT 封印态, 桥封号 FROM 桥盘台 WHERE 桥号=?", (桥号,)
        ).fetchone()
        活票 = c.execute(
            "SELECT COUNT(*) FROM 封印票 WHERE 桥号=? AND 票态='贴'", (桥号,)
        ).fetchone()[0]
        新缆 = c.execute(
            "SELECT COUNT(*) FROM 挂缆单 WHERE 桥号=? AND 态!='卸'", (桥号,)
        ).fetchone()[0]
        if 果["封印"] == "成":
            if 桥["封印态"] != "已封" or not 桥["桥封号"] or 活票 != 1:
                障.append("封印成功但票态不齐")
            if 新缆 != 0:
                障.append("封印成功却挂进缆")
        else:
            if 桥["封印态"] != "未封" or 桥["桥封号"] != "" or 活票 != 0:
                障.append("封印失败却留下假封印绿")
        if 果["挂缆"] == "成" and 新缆 != 1:
            障.append("挂缆成功但缆单缺行")
        if 果["挂缆"] != "成" and 新缆 != 0:
            障.append("挂缆失败却有半缆")
    finally:
        c.close()
    return {"果": 果, "障": 障}


def main() -> int:
    轮数 = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    with tempfile.TemporaryDirectory(prefix="桥封对撞_") as d:
        目录 = Path(d)
        c = 新库(目录)
        桥号 = 备一座开桥(c)
        c.close()
        总障 = []
        统计 = {}
        for i in range(轮数):
            r = 跑一轮(目录, 桥号)
            键 = tuple(sorted(r["果"].items()))
            统计[键] = 统计.get(键, 0) + 1
            for z in r["障"]:
                总障.append(f"第{i + 1}轮 {z} {r['果']}")
            # 每轮后复位：封了就揭，缆挂了就卸，袋收口
            cc = dbmod_连接复位(目录, 桥号)
            cc.close()
        print(f"对撞轮数：{轮数}")
        for k, n in 统计.items():
            print(f"  {dict(k)} × {n}")
        if 总障:
            print("对撞不通过：")
            for z in 总障:
                print(" -", z)
            return 1
        print("通过：同窗只许一笔成功，败者失败闭，无假封印绿/半缆。")
        return 0


def dbmod_连接复位(目录: Path, 桥号: str) -> sqlite3.Connection:
    import app.db as dbmod
    from app.modules import 桥纽栈, 拆桥封印写

    c = dbmod.连接()
    if 拆桥封印写.查活票(c, 桥号):
        拆桥封印写.揭封印(c, 桥号)
    c.execute("UPDATE 挂缆单 SET 态='卸' WHERE 桥号=?", (桥号,))
    c.execute(
        "UPDATE 封印半写袋 SET 收口='已弃' WHERE 桥号=?", (桥号,)
    )
    c.commit()
    return c


if __name__ == "__main__":
    raise SystemExit(main())
