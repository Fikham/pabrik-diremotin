import { useEffect, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import logoWhite from "./assets/logo-diremotin-white.svg";
import { PabrikConfig, ApprovalItem, configAktif, fetchBoard, fetchApprovals, answerApproval, baseUrl } from "./sync";

// Tipe data mengikuti board-data.json Jarvis
type Card = {
  id?: string;
  title: string;
  owner?: string;
  detail?: string;
  proof?: string;
  // approval fields (Moon extension, kompatibel: tak ada = default)
  approval?: "pending" | "approved" | "rejected";
  approval_from?: string;
  approval_note?: string;
  requested_by?: string;
};
type Column = { id?: string; label?: string; name?: string; note?: string; cards: Card[] };
const colLabel = (c: Column) => c.name ?? c.label ?? c.id ?? "?";
type Board = {
  title: string; updated?: string; goal?: string; memory?: string;
  crew?: { name: string; role: string }[];
  rules?: string[];
  columns: Column[];
};

// Normalisasi: kartu di kolom "Needs you" otomatis dianggap approval pending
// kalau belum punya status. Semua approval mengarah ke halaman ini (pusat).
function collectApprovals(b: Board): { card: Card; col: string; idx: number }[] {
  const out: { card: Card; col: string; idx: number }[] = [];
  b.columns.forEach((c: Column) =>
    c.cards.forEach((card, i) => {
      const isNeedsYou = colLabel(c).toLowerCase().includes("needs you");
      if (card.approval === "pending" || (isNeedsYou && !card.approval)) {
        out.push({ card: { ...card, approval: card.approval ?? "pending" }, col: colLabel(c), idx: i });
      }
    })
  );
  return out;
}

export default function App() {
  const [board, setBoard] = useState<Board | null>(null);
  const [err, setErr] = useState("");
  const [tab, setTab] = useState<"board" | "approvals">("approvals");
  const [saveMsg, setSaveMsg] = useState("");
  const [mode, setMode] = useState<"lokal" | "sinkron">("lokal");
  const [modeNote, setModeNote] = useState("mode lokal (file board-data.json)");
  const [cfg, setCfg] = useState<PabrikConfig | null>(null);
  const [apiApprovals, setApiApprovals] = useState<ApprovalItem[]>([]);

  async function load() {
    // Coba sinkron ke web app dulu bila config ada; gagal -> fallback lokal.
    try {
      const c = await invoke<PabrikConfig | null>("get_config");
      if (configAktif(c)) {
        const [b, items] = await Promise.all([fetchBoard<Board>(c), fetchApprovals(c)]);
        setCfg(c);
        setBoard({ ...b, title: b.title ?? "Pabrik Diremotin", goal: b.goal ?? "Board + approval mailbox tim AI. Needs you hanya keputusan Fikham." });
        setApiApprovals(items);
        setMode("sinkron");
        setModeNote(`sinkron ke ${baseUrl(c)}`);
        setErr("");
        return;
      }
      setModeNote("mode lokal — isi config.json di folder data app untuk sinkron ke pabrik.diremotin.com");
    } catch (e) {
      setModeNote(`mode lokal — sinkron gagal: ${String(e).slice(0, 120)}`);
    }
    try {
      const b = await invoke<Board>("get_board");
      setBoard(b);
      setMode("lokal");
      setErr("");
    } catch (e) {
      setErr(String(e));
    }
  }

  async function jawabApi(id: string, keputusan: "acc" | "tolak") {
    if (!cfg) return;
    try {
      await answerApproval(cfg, id, keputusan);
      setSaveMsg(`approval ${keputusan} tercatat di server`);
      await load();
    } catch (e) {
      setErr(String(e));
    }
  }
  useEffect(() => { load(); }, []);

  async function save(b: Board) {
    setBoard(b);
    try {
      await invoke("save_board", { board: b });
      setSaveMsg("tersimpan " + new Date().toLocaleTimeString());
      setTimeout(() => setSaveMsg(""), 2500);
    } catch (e) {
      setErr(String(e));
    }
  }

  function setApproval(b: Board, colName: string, idx: number, status: "approved" | "rejected") {
    const nb: Board = JSON.parse(JSON.stringify(b));
    const col = nb.columns.find((c) => colLabel(c) === colName);
    if (!col) return;
    const card = col.cards[idx];
    card.approval = status;
    card.approval_from = "Fikham (Approval Hub)";
    card.approval_note = new Date().toLocaleString();
    // Aturan pabrik: approved di Needs you pindah ke Merged
    if (status === "approved" && colName.toLowerCase().includes("needs you")) {
      col.cards.splice(idx, 1);
      const merged = nb.columns.find((c) => colLabel(c).toLowerCase().includes("merged"));
      if (merged) merged.cards.push(card);
    }
    save(nb);
  }

  if (err) return <div style={{ padding: 30 }}>⚠️ {err} — coba <button onClick={load}>Muat ulang</button></div>;
  if (!board) return <div style={{ padding: 30 }}>Memuat papan…</div>;

  const approvals = collectApprovals(board);
  const pending = approvals.filter((a) => a.card.approval === "pending");

  return (
    <div>
      <header>
        <img className="logo" src={logoWhite} alt="DIREMOTIN — SOLUSI CERDAS • KERJA TERARAH" />
        <h1>{board.title}</h1>
        <p>{board.goal}</p>
        <p className="updated">
          Diperbarui {board.updated ?? "—"} · {mode === "sinkron" ? "🌐" : "💾"} {modeNote} {saveMsg && `· ✅ ${saveMsg}`}
        </p>
      </header>

      <div className="tabs">
        <button className={tab === "approvals" ? "active" : ""} onClick={() => setTab("approvals")}>
          🔔 Approval Hub ({mode === "sinkron" ? apiApprovals.filter((i) => i.status === "menunggu").length : pending.length})
        </button>
        <button className={tab === "board" ? "active" : ""} onClick={() => setTab("board")}>
          📋 Board
        </button>
        <button onClick={load}>↻ Muat ulang</button>
      </div>

      {board.crew && (
        <div className="crewbar">
          {board.crew.map((c) => (
            <span className="crew" key={c.name}><b>{c.name}</b> {c.role}</span>
          ))}
        </div>
      )}

      {board.rules && (
        <div className="rules">
          <h2>Aturan pabrik</h2>
          <ul>{board.rules.map((r, i) => <li key={i}>{r}</li>)}</ul>
        </div>
      )}

      {tab === "approvals" && (
        <div className="approvals">
          <p style={{ margin: "4px 4px 0", fontSize: 13 }}>
            Semua permintaan approval dari semua agen (Muse, Jarvis, Moon, Min C, dll) masuk ke sini —
            satu halaman terpusat, nggak perlu buka chat masing-masing. Kartu di kolom “Needs you”
            otomatis muncul di sini.
          </p>
          {mode === "sinkron" && apiApprovals.filter((i) => i.status === "menunggu").length === 0 && <p style={{ padding: "8px 4px" }}>✅ Nggak ada yang nunggu ACC di server. Santai 🧋</p>}
          {mode === "sinkron" && apiApprovals.filter((i) => i.status === "menunggu").map((i) => (
            <div key={i.id} className="appr pending">
              <h3>{i.title}</h3>
              <div className="meta">Dari: {i.agent} · {i.kind} · <span className="badge">MENUNGGU ACC</span></div>
              <p className="detail">{i.detail}</p>
              {i.kind === "keputusan" ? (
                <div>
                  <button onClick={() => jawabApi(i.id, "acc")}>✅ ACC</button>
                  <button className="no" onClick={() => jawabApi(i.id, "tolak")}>❌ Tolak</button>
                </div>
              ) : (
                <p className="detail">Halaman ini cuma menunjuk — buka chat {i.agent} untuk klik kartu izinnya.</p>
              )}
            </div>
          ))}
          {mode === "lokal" && approvals.length === 0 && <p style={{ padding: "8px 4px" }}>✅ Nggak ada yang nunggu ACC. Santai 🧋</p>}
          {mode === "lokal" && approvals.map((a) => (
            <div key={`${a.col}-${a.idx}-${a.card.title}`} className={`appr ${a.card.approval}`}>
              <h3>{a.card.title}</h3>
              <div className="meta">
                Dari: {a.card.requested_by ?? a.card.owner ?? "?"} · Kolom: {a.col} ·{" "}
                <span className="badge">{a.card.approval === "pending" ? "MENUNGGU ACC" : a.card.approval === "approved" ? "DI-ACC" : "DITOLAK"}</span>
                {a.card.approval_note && <> · {a.card.approval_note}</>}
              </div>
              <p className="detail">{a.card.detail}</p>
              {a.card.approval === "pending" && (
                <div>
                  <button onClick={() => setApproval(board, a.col, a.idx, "approved")}>✅ ACC</button>
                  <button className="no" onClick={() => setApproval(board, a.col, a.idx, "rejected")}>❌ Tolak</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "board" && (
        <div className="board">
          {board.columns.map((c: Column) => (
            <div className={`col ${colLabel(c).toLowerCase().includes("needs you") ? "needs-you" : ""}`} key={colLabel(c)}>
              <h2>{colLabel(c)} <small>({c.cards.length})</small></h2>
              {c.note && <p className="note">{c.note}</p>}
              {c.cards.map((card, i) => (
                <div className="card" key={i}>
                  <h3>{card.title}</h3>
                  {card.owner && <p className="owner">{card.owner}</p>}
                  {card.detail && <p>{card.detail}</p>}
                  {card.approval && (
                    <p className="owner">🔔 {card.approval === "pending" ? "menunggu ACC" : card.approval}</p>
                  )}
                </div>
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
