import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";
import Table from "../Table.jsx";

// 封印徽：桥盘台与挂缆闸同源跳变，只读台侧印证，不本地加减。
export function 封印徽({ 态 }) {
  const 已封 = 态 === "已封";
  return (
    <span className={已封 ? "徽 徽封" : "徽 徽开"}>
      {已封 ? "🔒 已封" : "🔓 未封"}
    </span>
  );
}

export default function 封印票() {
  const [桥, set桥] = useState([]);
  const [票, set票] = useState([]);
  const [半袋, set半袋] = useState([]);
  const [桥号, set桥号] = useState("");
  const [帧号, set帧号] = useState("");
  const [手填, set手填] = useState("");
  const [袋键, set袋键] = useState("");
  const [错, set错] = useState("");
  const [示, set示] = useState("");

  const 刷新 = async () => {
    set错("");
    try {
      const [b, t, h] = await Promise.all([
        取("/桥盘台"),
        取("/封印票"),
        取("/封印半写袋"),
      ]);
      set桥(b);
      set票(t);
      set半袋(h);
    } catch (e) {
      set错(String(e.message || e));
    }
  };
  useEffect(() => { 刷新(); }, []);

  const 跑 = async (fn, 好话) => {
    set错(""); set示("");
    try {
      const r = await fn();
      set示(好话 || JSON.stringify(r));
      await 刷新();
    } catch (e) {
      set错(String(e.message || e));
    }
  };

  return (
    <div className="卡">
      <h2>封印票 · 桥盘台侧当家</h2>
      <p>
        封印口与挂缆口拆开；桥封号由台侧签发（前缀「桥封」），运营手填一律拒。
        动画帧号单列留痕，不冒充桥封。
      </p>

      <h3>贴票 / 揭封</h3>
      <div className="钮行">
        <select value={桥号} onChange={(e) => set桥号(e.target.value)}>
          <option value="">回翻最新未封开桥</option>
          {桥.map((b) => (
            <option key={b.桥号} value={b.桥号}>
              {b.桥号}（{b.所属域}·{b.桥态 ?? b.态}·{b.封印态}）
            </option>
          ))}
        </select>
        <input
          placeholder="动画帧号（留痕，非桥封号）"
          value={帧号}
          onChange={(e) => set帧号(e.target.value)}
        />
        <input
          placeholder="桥封号手填=拒（运营禁填）"
          value={手填}
          onChange={(e) => set手填(e.target.value)}
        />
      </div>
      <div className="钮行">
        <button
          className="主"
          onClick={() =>
            跑(
              () => 发("/封印拆桥", { 桥号, 帧号, 桥封号: 手填 }),
              "封印成功，票与桥态同笔落库",
            )
          }
        >
          封印拆桥
        </button>
        <button
          className="次主"
          onClick={() =>
            跑(
              () => 发("/揭封印", { 桥号 }),
              "解封拨杆已拨：证与态同清",
            )
          }
        >
          揭封印拨杆
        </button>
        <button onClick={刷新}>刷新</button>
      </div>

      <h3>半截封印（禁假绿）</h3>
      <div className="钮行">
        <input
          placeholder="半写袋键（与正常袋分键）"
          value={袋键}
          onChange={(e) => set袋键(e.target.value)}
        />
        <button
          onClick={() =>
            跑(
              () => 发("/封印半写", { 袋键, 桥号, 帧号 }),
              "半截封印只挂袋：桥盘与挂闸仍未封",
            )
          }
        >
          封印半写
        </button>
      </div>

      <h3>料袋入（分目录分键）</h3>
      <div className="钮行">
        <button onClick={() => 跑(() => 发("/封印料袋", { 料种: "ok" }), "bridge_seal_ok 已入")}>
          ok 料袋
        </button>
        <button onClick={() => 跑(() => 发("/封印料袋", { 料种: "torn" }), "bridge_seal_torn 整拒，桥封印空")}>
          torn 错码袋
        </button>
        <button onClick={() => 跑(() => 发("/封印料袋", { 料种: "half" }), "半写袋已挂起")}>
          half 半写袋
        </button>
      </div>

      {示 && <p className="过">{示}</p>}
      {错 && <p className="错">{错}</p>}

      <h3>半写袋（挂起可点验）</h3>
      <div className="钮行">
        {半袋.map((x) => (
          <button
            key={x.袋键}
            className="次主"
            onClick={() =>
              跑(
                () => 发("/收口半写袋", { 袋键: x.袋键 }),
                `半写袋 ${x.袋键} 已弃收口`,
              )
            }
          >
            收口 {x.袋键}
          </button>
        ))}
      </div>
      <Table rows={半袋} />

      <h3 style={{ marginTop: 18 }}>桥盘封印徽（与挂缆闸同源）</h3>
      <Table
        rows={桥}
        cols={["桥号", "所属域", "桥态", "封印态", "桥封号", "建时"]}
      />

      <h3 style={{ marginTop: 18 }}>封印票（桥封号与桥号同屏对拍）</h3>
      <Table
        rows={票}
        cols={["桥封号", "桥号", "所属域", "桥态", "票态", "帧号", "封印时", "揭封时"]}
      />
    </div>
  );
}
