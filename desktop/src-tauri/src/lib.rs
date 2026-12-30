use notify::{Watcher, RecursiveMode, Event, EventKind};
use serde::Serialize;
use std::fs;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use tauri::{AppHandle, Emitter, Manager};

#[derive(Clone, Serialize)]
struct Payload {
    board: serde_json::Value,
}

fn board_path(app: &AppHandle) -> PathBuf {
    let dir = app.path().app_data_dir().expect("no app data dir");
    let _ = fs::create_dir_all(&dir);
    dir.join("board-data.json")
}

fn seed_board(app: &AppHandle) {
    let p = board_path(app);
    if !p.exists() {
        let default = include_str!("../board-data.json");
        let _ = fs::write(&p, default);
    }
}

#[tauri::command]
fn get_board(app: AppHandle) -> Result<serde_json::Value, String> {
    let p = board_path(&app);
    let raw = fs::read_to_string(&p).map_err(|e| e.to_string())?;
    serde_json::from_str(&raw).map_err(|e| e.to_string())
}

#[tauri::command]
fn save_board(app: AppHandle, board: serde_json::Value) -> Result<(), String> {
    let p = board_path(&app);
    let mut tmp = p.clone();
    tmp.set_extension("json.tmp");
    fs::write(&tmp, serde_json::to_string_pretty(&board).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
    fs::rename(&tmp, &p).map_err(|e| e.to_string())
}

// Config sinkronisasi: app-data/config.json, ditimpa env saat dev
// (PABRIK_BASE_URL, CF_ACCESS_CLIENT_ID, CF_ACCESS_CLIENT_SECRET, PABRIK_AGENT_TOKEN).
// File contoh ditulis sekali sebagai config.example.json, tanpa secret.
#[tauri::command]
fn get_config(app: AppHandle) -> Result<Option<serde_json::Value>, String> {
    let dir = app.path().app_data_dir().map_err(|e| e.to_string())?;
    let _ = fs::create_dir_all(&dir);
    let contoh = dir.join("config.example.json");
    if !contoh.exists() {
        let _ = fs::write(&contoh, "{\n  \"base_url\": \"https://pabrik.diremotin.com\",\n  \"cf_access_client_id\": \"isi-client-id-service-token.access\",\n  \"cf_access_client_secret\": \"isi-secret-service-token\",\n  \"agent_token\": \"isi-token-agent-dari-server\"\n}\n");
    }
    let mut cfg = serde_json::Map::new();
    let p = dir.join("config.json");
    if p.exists() {
        let raw = fs::read_to_string(&p).map_err(|e| e.to_string())?;
        if let serde_json::Value::Object(m) = serde_json::from_str::<serde_json::Value>(&raw).map_err(|e| e.to_string())? {
            cfg = m;
        }
    }
    for (env_key, key) in [
        ("PABRIK_BASE_URL", "base_url"),
        ("CF_ACCESS_CLIENT_ID", "cf_access_client_id"),
        ("CF_ACCESS_CLIENT_SECRET", "cf_access_client_secret"),
        ("PABRIK_AGENT_TOKEN", "agent_token"),
    ] {
        if let Ok(v) = std::env::var(env_key) {
            if !v.is_empty() {
                cfg.insert(key.to_string(), serde_json::Value::String(v));
            }
        }
    }
    if cfg.is_empty() {
        Ok(None)
    } else {
        Ok(Some(serde_json::Value::Object(cfg)))
    }
}

#[tauri::command]
fn open_proof(app: AppHandle, path: String) -> Result<(), String> {
    open::that(&path).map_err(|e| e.to_string())
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .invoke_handler(tauri::generate_handler![get_board, save_board, open_proof, get_config])
        .setup(|app| {
            let handle = app.handle().clone();
            seed_board(&handle);
            let watcher_path = board_path(&handle);
            let wh = handle.clone();
            std::thread::spawn(move || {
                let (tx, rx) = std::sync::mpsc::channel::<Result<Event, notify::Error>>();
                let mut watcher = match notify::recommended_watcher(tx) { Ok(w) => w, Err(_) => return };
                if watcher.watch(&watcher_path, RecursiveMode::NonRecursive).is_err() { return; }
                let counter = Arc::new(Mutex::new(0u64));
                for ev in rx { let ev = match ev { Ok(e) => e, Err(_) => continue };
                    if matches!(ev.kind, EventKind::Modify(_) | EventKind::Create(_)) {
                        let c = counter.clone();
                        let wh = wh.clone();
                        let _ = *c.lock().unwrap();
                        std::thread::spawn(move || {
                            std::thread::sleep(std::time::Duration::from_millis(300));
                            if let Ok(raw) = fs::read_to_string(&wh.path().app_data_dir().unwrap().join("board-data.json")) {
                                if let Ok(v) = serde_json::from_str::<serde_json::Value>(&raw) {
                                    let _ = wh.emit("board-changed", Payload { board: v });
                                }
                            }
                        });
                    }
                }
            });
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
