import sys
import time
import threading 
import requests
from datetime import datetime, timedelta,timezone
import os
import tempfile
from pathlib import Path
import subprocess
from dotenv import load_dotenv

# Charge ~/tools/watcher/.env peu importe depuis quel dossier tu lances la commande
load_dotenv(Path(__file__).resolve().parent / ".env")

INTERVAL_REPORT = 21600

def send_discord(webhook_url: str, title: str, message: str, color: int = 0x3498DB):
    # Sécurité : Discord limite la description d'un embed à 4096 caractères
    if len(message) > 4000:
        message = "...\n" + message[-4000:]

    payload : dict[str,list[dict[str,str|int]]] = {
        "embeds": [
            {
                "title": title,
                "description": message,
                "color": color,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]
    }
    try:
        resp = requests.post(webhook_url, json=payload, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"[Erreur Discord] {e}", file=sys.stderr)

def read_new_lines(log_file: Path, pos: int) -> tuple[str, int]:
    if not log_file.exists():
        return "", pos
    with log_file.open("r", encoding="utf-8") as f:
        f.seek(pos)
        content = f.read()
        return content, f.tell()

def reader_logs(
    webhook_url: str, 
    title: str, 
    log_file: Path, 
    last_activity : list[float],
    stop_event: threading.Event
):
    pos = 0
    while not stop_event.wait(2.0):
        nouvelles_lignes, pos = read_new_lines(log_file, pos)
        if nouvelles_lignes.strip():
            send_discord(webhook_url, f"📄 Logs — {title}", f"```\n{nouvelles_lignes.strip()}\n```")
            last_activity[0] = time.time()

    # Dernière passe à l'arrêt
    nouvelles_lignes, _ = read_new_lines(log_file, pos)
    if nouvelles_lignes.strip():
        send_discord(webhook_url, f"📄 Logs — {title}", f"```\n{nouvelles_lignes.strip()}\n```")

def heartbeat(
    webhook_url : str,
    title: str, 
    start_time: float, 
    last_activity : list[float], 
    stop_event: threading.Event
):
    # Attend INTERVAL_REPORT heures entre chaque message tant que stop_event n'est pas déclenché
    while not stop_event.is_set():
        temps_restant = INTERVAL_REPORT - (time.time() - last_activity[0])
        if temps_restant <= 0:
            duree = str(timedelta(seconds=int(time.time() - start_time)))
            send_discord(webhook_url, title, f"⏳ tourne toujours (temps écoulé : `{duree}`).")
            last_activity[0] = time.time()
        else:
            stop_event.wait(temps_restant)

if __name__ == "__main__":
    webhook_url = os.environ.get("DISCORD_WEBHOOK")  # Type déduit : str | None
    if not webhook_url:
        print("Erreur : DISCORD_WEBHOOK introuvable dans .env", file=sys.stderr)
        sys.exit(1)
    if len(sys.argv) < 3:
        print("Usage: watcher <Nom_Projet> <commande...>")
        sys.exit(1)
    title = sys.argv[1]
    command = sys.argv[2::]

    tmp = tempfile.NamedTemporaryFile(prefix=f"watcher_{title}_", suffix=".log", delete=False)
    log_file = Path(tmp.name)
    tmp.close()

    env = os.environ.copy()
    env["WATCHER_LOG_FILE"] = str(log_file)

    debut = time.time()

    stop_event : threading.Event = threading.Event()

    send_discord(webhook_url,title,f"🚀 démarré (`{' '.join(command)}`).")

    last_activity : list[float] = [debut]
    heartbeat_thread = threading.Thread(target=heartbeat, args=(webhook_url,title, debut, last_activity, stop_event), daemon=True)
    logs_thread = threading.Thread(target=reader_logs, args=(webhook_url, title, log_file, last_activity, stop_event), daemon=True)
    heartbeat_thread.start()
    logs_thread.start()

    try:
        process = subprocess.run(command, env=env)
        duree_totale = str(timedelta(seconds=int(time.time() - debut)))

        if process.returncode == 0:
            send_discord(webhook_url, title, f"✅ Terminé avec succès en `{duree_totale}`.", color=0x2ECC71)
        else:
            send_discord(
                webhook_url,
                title,
                f"💥 Plantage (code erreur `{process.returncode}`) après `{duree_totale}`.",
                color=0xE74C3C,
            )
    finally:
        stop_event.set()
        logs_thread.join(timeout=3)
        log_file.unlink(missing_ok=True)