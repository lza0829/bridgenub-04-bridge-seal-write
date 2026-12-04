import React, { useEffect, useState } from "react";
import { 取, 发 } from "../api.js";
import Table from "../Table.jsx";
import { 封印徽 } from "./封印票.jsx";

export default function 桥盘台() {
  const [rows, setRows] = useState([]);
  const [缆, set缆] = useState([]);
  const [错, set错] = useState("");
  // 桥盘台、挂缆单同批刷新：封印徽跟挂缆闸同源跳变。
  const 刷新 = async () => {
    set错("");
    try {
      const [b, g] = await Promise.all([取("/桥盘台"), 取("/挂缆单")]);
      setRows(b);
      set缆(g);
    } catch (e) {
      set错(String(e.message || e));
    }
  };
  useEffect(() => { 刷新(); }, []);
  return (
    <div className="卡">
      <h2>桥盘台</h2>
      <p>在指定网域建桥；封印后不可再挂缆。封印态以台侧为权威，挂闸只读。</p>
      <div className="钮行">
        <button className="主" onClick={async () => { try { await 发("/演示建桥", { 域号: "域甲" }); await 刷新(); } catch (e) { set错(String(e.message || e)); } }}>演示建桥</button>
        <button onClick={刷新}>刷新（桥盘台/挂缆单同批）</button>
      </div>
      {错 && <p className="错">{错}</p>}
      <div className="表壳">
        <table>
          <thead>
            <tr>
              <th>封印徽</th><th>桥号</th><th>名</th><th>所属域</th><th>桥态</th>
              <th>封印态</th><th>桥封号</th><th>建时</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.桥号}>
                <td><封印徽 态={r.封印态} /></td>
                <td>{r.桥号}</td>
                <td>{r.名}</td>
                <td>{r.所属域}</td>
                <td>{r.桥态 ?? r.态}</td>
                <td>{r.封印态}</td>
                <td>{r.桥封号 || "—"}</td>
                <td>{r.建时}</td>
              </tr>
            ))}
            {!rows.length && (
              <tr><td colSpan={8} className="空">暂无行</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <h3 style={{ marginTop: 18 }}>挂缆单（同批，闸读同一封印态）</h3>
      <Table rows={缆} cols={["缆号", "口名", "桥号", "态", "封印态", "桥封号"]} />
    </div>
  );
}
