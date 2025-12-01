# logger.py
import csv, os
from datetime import datetime
from config import LOG_FILE

def init_log():
    if not os.path.isfile(LOG_FILE):
        with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["inicio_iso", "fin_iso", "duracion_seg", "ear_minimo"])

def log_event(inicio_dt, fin_dt, dur_s, ear_min):
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([inicio_dt.isoformat(), fin_dt.isoformat(), f"{dur_s:.2f}", f"{ear_min:.4f}"])
