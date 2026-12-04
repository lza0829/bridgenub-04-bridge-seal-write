"""桥清单封印 —— 封印只读清单（桥盘台封印徽的读数来源）。

不持写权：封印票/封印态的唯一写家是「拆桥封印写」。
本模块只把桥盘台与活票对拍成清单，供桥盘台页与挂缆闸同源渲染。
"""
from __future__ import annotations

from app.modules import 拆桥封印写


def 清单(c) -> list[dict]:
    rows = c.execute(
        "SELECT 桥号, 名, 所属域, 态 AS 桥态, 建时, 封印态, 桥封号, 争代 "
        "FROM 桥盘台 ORDER BY 建时 DESC, rowid DESC"
    ).fetchall()
    出 = []
    for r in rows:
        票 = 拆桥封印写.查活票(c, r["桥号"])
        出.append(
            {
                "桥号": r["桥号"],
                "名": r["名"],
                "所属域": r["所属域"],
                "桥态": r["桥态"],
                "建时": r["建时"],
                "封印态": r["封印态"],
                "桥封号": r["桥封号"],
                "票态": 票["票态"] if 票 else "",
                "封印时": 票["封印时"] if 票 else "",
                "帧号": 票["帧号"] if 票 else "",
            }
        )
    return 出
