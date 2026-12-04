import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";
import Table from "../Table.jsx";
import { 封印徽 } from "./封印票.jsx";

export default function 挂缆单() {
  const [rows, setRows] = useState([]);
  const [桥, set桥] = useState([]);
  const [错, set错] = useState("");
  // 桥盘台、挂缆单同批刷新
  const 刷新 = async () => {
    set错("");
    try {
      const [g, b] = await Promise.all([取("/挂缆单"), 取("/桥盘台")]);
      setRows(g);
      set桥(b);
    } catch (e) {
      set错(String(e.message || e));
    }
  };
  useEffect(() => { 刷新(); }, []);
  const 最新 = rows.find((r) => r.态 === "挂" || r.态 === "忙");
  const 可挂 = 桥.filter((b) => b.封印态 !== "已封");
  return (
    <div className="卡">
      <h2>挂缆单</h2>
      <p>挂缆闸只读台侧封印印证；回包必带封印证，缺证整拒不发绿。封印桥一律红。</p>
      <div className="钮行">
        <button className="主" onClick={async () => { try { await 发("/挂缆入桥", {}); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>挂缆入桥</button>
        <button className="次主" disabled={!最新} onClick={async () => { try { await 发("/占忙点", { 缆号: 最新.缆号 }); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>占忙点</button>
        <button disabled={!最新} onClick={async () => { try { await 发("/强拆挂缆", { 缆号: 最新.缆号 }); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>强拆</button>
        <button onClick={刷新}>刷新（挂缆单/桥盘台同批）</button>
      </div>
      {错 && <p className="错">{错}</p>}

      <h3>桥盘封印态（闸读同源，{可挂.length} 座可挂）</h3>
      <div className="表壳">
        <table>
          <thead><tr><th>封印徽</th><th>桥号</th><th>所属域</th><th>桥态</th><th>桥封号</th></tr></thead>
          <tbody>
            {桥.map((b) => (
              <tr key={b.桥号} className={b.封印态 === "已封" ? "行封" : ""}>
                <td><封印徽 态={b.封印态} /></td>
                <td>{b.桥号}</td>
                <td>{b.所属域}</td>
                <td>{b.桥态 ?? b.态}</td>
                <td>{b.桥封号 || "—"}</td>
              </tr>
            ))}
            {!桥.length && <tr><td colSpan={5} className="空">暂无行</td></tr>}
          </tbody>
        </table>
      </div>

      <h3 style={{ marginTop: 18 }}>挂缆单</h3>
      <Table rows={rows} />
    </div>
  );
}
