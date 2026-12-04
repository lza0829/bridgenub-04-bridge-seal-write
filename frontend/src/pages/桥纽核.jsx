import React, { useEffect, useState } from "react";
import { 取 } from "../api.js";
import Table from "../Table.jsx";

export default function 桥纽核() {
  const [核, set核] = useState(null);
  const [错, set错] = useState("");
  const 刷新 = async () => {
    set错("");
    try { set核(await 取("/桥纽核")); } catch (e) { set错(String(e.message || e)); }
  };
  useEffect(() => { 刷新(); }, []);
  return (
    <div className="卡">
      <h2>桥纽核</h2>
      <p>域 / 对端 / 桥 / 挂缆同票核对；并回桥号、封印有无、桥态，错码同屏可对拍。</p>
      <div className="钮行"><button className="主" onClick={刷新}>再核</button></div>
      {错 && <p className="错">{错}</p>}
      {核 && (
        <>
          <p className={核.核对位 === "通过" ? "过" : "漂"}>核对位：{核.核对位}</p>
          {核.问题?.length > 0 && (
            <ul>{核.问题.map((x, i) => <li key={i} className="漂">{x}</li>)}</ul>
          )}
          <h3>封印核（桥号 × 封印有无 × 桥态；桥封号同屏对拍）</h3>
          <Table
            rows={核.封印项 || []}
            cols={["桥号", "所属域", "桥态", "封印态", "桥封号", "票态"]}
          />
          <div className="格" style={{ marginTop: 12 }}>
            {Object.entries(核.总览 || {}).map(([k, v]) => (
              <div className="项" key={k}><span>{k}</span><b>{v}</b></div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
