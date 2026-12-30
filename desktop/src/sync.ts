// Sinkronisasi desktop Tauri ke web app Pabrik Diremotin.
// Config dibaca Rust (get_config) dari app-data/config.json atau env dev.
// Tidak ada secret yang di-hardcode di sini.

export type PabrikConfig = {
  base_url?: string;
  cf_access_client_id?: string;
  cf_access_client_secret?: string;
  agent_token?: string;
};

export type ApprovalItem = {
  id: string;
  agent: string;
  title: string;
  detail?: string;
  kind: "keputusan" | "kartu-izin";
  chat_hint?: string;
  created_at?: string;
  status: string;
  keputusan?: string;
  dijawab_oleh?: string;
};

export const DEFAULT_BASE_URL = "https://pabrik.diremotin.com";

export function baseUrl(cfg: PabrikConfig): string {
  return (cfg.base_url || DEFAULT_BASE_URL).replace(/\/+$/, "");
}

// Config dianggap aktif bila ada kredensial apa pun (service token CF
// dan/atau agent token). Tanpa kredensial, desktop jalan mode lokal.
export function configAktif(cfg: PabrikConfig | null): cfg is PabrikConfig {
  if (!cfg) return false;
  return Boolean(
    (cfg.cf_access_client_id && cfg.cf_access_client_secret) || cfg.agent_token
  );
}

export function authHeaders(cfg: PabrikConfig): Record<string, string> {
  const h: Record<string, string> = {};
  if (cfg.cf_access_client_id && cfg.cf_access_client_secret) {
    h["CF-Access-Client-Id"] = cfg.cf_access_client_id;
    h["CF-Access-Client-Secret"] = cfg.cf_access_client_secret;
  }
  if (cfg.agent_token) h["Authorization"] = `Bearer ${cfg.agent_token}`;
  return h;
}

async function ambilJson<T>(cfg: PabrikConfig, path: string): Promise<T> {
  const r = await fetch(baseUrl(cfg) + path, { headers: authHeaders(cfg) });
  if (!r.ok) throw new Error(`${path} HTTP ${r.status}: ${(await r.text()).slice(0, 160)}`);
  return (await r.json()) as T;
}

export async function fetchBoard<B>(cfg: PabrikConfig): Promise<B> {
  return ambilJson<B>(cfg, "/api/board");
}

export async function fetchApprovals(cfg: PabrikConfig): Promise<ApprovalItem[]> {
  const data = await ambilJson<{ items: ApprovalItem[] }>(cfg, "/api/approval");
  return data.items ?? [];
}

export async function answerApproval(
  cfg: PabrikConfig,
  id: string,
  keputusan: "acc" | "tolak"
): Promise<void> {
  const r = await fetch(baseUrl(cfg) + "/api/approval/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders(cfg) },
    body: JSON.stringify({ id, keputusan }),
  });
  if (!r.ok) throw new Error(`Jawab approval HTTP ${r.status}: ${(await r.text()).slice(0, 160)}`);
}
