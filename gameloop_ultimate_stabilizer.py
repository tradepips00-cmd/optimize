"""
GameLoop Ultimate Stabilizer - SAFE GUI

Doel:
- FPS drops zoveel mogelijk beperken
- GameLoop processen actief blijven optimaliseren
- Frametime stabiliteit verbeteren
- Geen cheats / geen recoil / geen aim / geen anti-cheat bypass

Belangrijk:
Geen enkele tool kan garanderen dat FPS nooit onder 115 komt.
Deze tool vermindert de kans op drops door Windows scheduling en power settings te optimaliseren.
"""

import ctypes
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

try:
    import psutil
except ImportError:
    messagebox.showerror("Missing dependency", "psutil ontbreekt. Installeer met: pip install psutil")
    sys.exit(1)

PROCESS_NAMES = {
    "AndroidEmulator.exe",
    "AndroidEmulatorEn.exe",
    "AndroidEmulatorEx.exe",
    "aow_exe.exe",
    "AppMarket.exe",
    "GameDownload.exe",
    "TBSWebRenderer.exe",
    "QMEmulatorService.exe",
    "TxGameAssistant.exe",
    "TBSWebRenderer.exe",
}

SAFE_BACKGROUND_NAMES = {
    "OneDrive.exe",
    "Teams.exe",
    "ms-teams.exe",
    "Discord.exe",
    "chrome.exe",
    "msedge.exe",
    "steamwebhelper.exe",
    "EpicWebHelper.exe",
    "Spotify.exe",
    "Widgets.exe",
    "YourPhone.exe",
    "PhoneExperienceHost.exe",
    "XboxAppServices.exe",
    "GameBar.exe",
    "GameBarFTServer.exe",
}

GAMELOOP_PATHS = [
    r"C:\Program Files\TxGameAssistant",
    r"C:\Program Files (x86)\TxGameAssistant",
    r"C:\Program Files\GameLoop",
    r"C:\Program Files (x86)\GameLoop",
    r"C:\TxGameAssistant",
]

LOG_PATH = Path.home() / "Desktop" / "gameloop_ultimate_stabilizer_log.txt"


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def run_cmd(cmd: list[str]) -> str:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, shell=False)
        return (result.stdout + result.stderr).strip()
    except Exception as e:
        return str(e)


def reg_add(path: str, name: str, value: str, reg_type: str = "REG_DWORD") -> str:
    return run_cmd(["reg", "add", path, "/v", name, "/t", reg_type, "/d", value, "/f"])


class UltimateStabilizer(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("GameLoop Ultimate Stabilizer - Safe")
        self.geometry("940x680")
        self.minsize(860, 620)

        self.cpu_count = os.cpu_count() or psutil.cpu_count(logical=True) or 1
        self.admin = is_admin()
        self.detected_processes = []
        self.watchdog_running = False
        self.watchdog_thread = None

        self.core_mode = tk.StringVar(value="isolated")
        self.priority_mode = tk.StringVar(value="high")
        self.watchdog_interval = tk.IntVar(value=10)
        self.power_mode = tk.BooleanVar(value=True)
        self.game_mode = tk.BooleanVar(value=True)
        self.background_lower = tk.BooleanVar(value=True)
        self.stability_status = tk.StringVar(value="Ready")
        self.admin_text = tk.StringVar(value="Administrator: YES" if self.admin else "Administrator: NO - run as admin")

        self.cpu_usage_text = tk.StringVar(value="CPU: --")
        self.ram_usage_text = tk.StringVar(value="RAM: --")
        self.gameloop_text = tk.StringVar(value="GameLoop: not detected")

        self.create_ui()
        self.log("GameLoop Ultimate Stabilizer gestart.")
        self.log("Geen enkele optimizer kan 115 FPS 100% garanderen; deze tool minimaliseert drops veilig.")
        self.log(f"CPU threads beschikbaar: {self.cpu_count}")
        self.log(self.admin_text.get())
        self.detect_install_paths()
        self.after(1000, self.update_stats_loop)

    def create_ui(self):
        main = ttk.Frame(self, padding=14)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x")

        ttk.Label(header, text="GameLoop Ultimate Stabilizer", font=("Segoe UI", 21, "bold")).pack(side="left")
        ttk.Label(header, textvariable=self.admin_text, font=("Segoe UI", 10, "bold")).pack(side="right")

        ttk.Label(
            main,
            text="Safe FPS-drop reducer: watchdog, CPU isolation, priority, power plan, background load control.",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(4, 14))

        stats = ttk.LabelFrame(main, text="Live System Status", padding=10)
        stats.pack(fill="x", pady=(0, 12))

        ttk.Label(stats, textvariable=self.cpu_usage_text, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 28))
        ttk.Label(stats, textvariable=self.ram_usage_text, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 28))
        ttk.Label(stats, textvariable=self.gameloop_text, font=("Segoe UI", 11, "bold")).pack(side="left")

        cards = ttk.Frame(main)
        cards.pack(fill="x", pady=(0, 12))

        cpu_card = ttk.LabelFrame(cards, text="CPU Stabilization", padding=12)
        cpu_card.pack(side="left", fill="both", expand=True, padx=(0, 8))

        ttk.Radiobutton(cpu_card, text="Recommended: GameLoop cores 2 t/m laatste core", variable=self.core_mode, value="isolated").pack(anchor="w", pady=2)
        ttk.Radiobutton(cpu_card, text="Max CPU: alle CPU threads", variable=self.core_mode, value="all").pack(anchor="w", pady=2)
        ttk.Radiobutton(cpu_card, text="Priority only", variable=self.core_mode, value="priority_only").pack(anchor="w", pady=2)

        prio_card = ttk.LabelFrame(cards, text="Priority", padding=12)
        prio_card.pack(side="left", fill="both", expand=True, padx=8)

        ttk.Radiobutton(prio_card, text="High priority", variable=self.priority_mode, value="high").pack(anchor="w", pady=2)
        ttk.Radiobutton(prio_card, text="Above normal", variable=self.priority_mode, value="above").pack(anchor="w", pady=2)
        ttk.Radiobutton(prio_card, text="Niet aanpassen", variable=self.priority_mode, value="none").pack(anchor="w", pady=2)

        extra_card = ttk.LabelFrame(cards, text="Ultimate Options", padding=12)
        extra_card.pack(side="right", fill="both", expand=True, padx=(8, 0))

        ttk.Checkbutton(extra_card, text="Power plan Ultimate/High", variable=self.power_mode).pack(anchor="w", pady=2)
        ttk.Checkbutton(extra_card, text="Windows Game Mode ON", variable=self.game_mode).pack(anchor="w", pady=2)
        ttk.Checkbutton(extra_card, text="Lower safe background apps", variable=self.background_lower).pack(anchor="w", pady=2)

        interval_frame = ttk.Frame(extra_card)
        interval_frame.pack(anchor="w", pady=(8, 0))
        ttk.Label(interval_frame, text="Watchdog sec:").pack(side="left")
        ttk.Spinbox(interval_frame, from_=5, to=60, width=5, textvariable=self.watchdog_interval).pack(side="left", padx=(6, 0))

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=(0, 12))

        ttk.Button(buttons, text="Detect GameLoop", command=lambda: self.run_thread(self.detect_processes)).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Apply Ultimate Optimize", command=lambda: self.run_thread(self.apply_optimization)).pack(side="left", padx=8)
        ttk.Button(buttons, text="Start Watchdog", command=self.start_watchdog).pack(side="left", padx=8)
        ttk.Button(buttons, text="Stop Watchdog", command=self.stop_watchdog).pack(side="left", padx=8)
        ttk.Button(buttons, text="Best 115+ Settings", command=self.show_115_settings).pack(side="left", padx=8)
        ttk.Button(buttons, text="Open Log", command=self.open_log_location).pack(side="right")

        status_frame = ttk.LabelFrame(main, text="Status", padding=10)
        status_frame.pack(fill="x", pady=(0, 12))
        ttk.Label(status_frame, textvariable=self.stability_status, font=("Segoe UI", 11, "bold")).pack(anchor="w")

        log_frame = ttk.LabelFrame(main, text="Live Log", padding=8)
        log_frame.pack(fill="both", expand=True)

        self.log_box = tk.Text(log_frame, height=19, wrap="word", font=("Consolas", 10))
        self.log_box.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_box.yview)
        scroll.pack(side="right", fill="y")
        self.log_box.configure(yscrollcommand=scroll.set)

        ttk.Label(
            main,
            text="Safe mode: geen aim assist, recoil scripts, memory injection, hit-register manipulatie of anti-cheat bypass.",
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(8, 0))

    def run_thread(self, func):
        threading.Thread(target=func, daemon=True).start()

    def log(self, msg: str):
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
        self.after(0, lambda: self._log_ui(line))
        try:
            with LOG_PATH.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass

    def _log_ui(self, line: str):
        self.log_box.insert("end", line + "\n")
        self.log_box.see("end")

    def set_status(self, text: str):
        self.stability_status.set(text)
        self.log(text)

    def detect_install_paths(self):
        found = [p for p in GAMELOOP_PATHS if Path(p).exists()]
        if found:
            self.log("GameLoop installatiemap gevonden:")
            for p in found:
                self.log(f" - {p}")
        else:
            self.log("Geen standaard GameLoop map gevonden. Start GameLoop en klik Detect.")

    def detect_processes(self):
        self.detected_processes.clear()
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                if proc.info.get("name") in PROCESS_NAMES:
                    self.detected_processes.append(proc)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        if not self.detected_processes:
            self.set_status("Geen GameLoop proces gevonden. Start GameLoop + game en klik opnieuw.")
            return []

        self.set_status(f"{len(self.detected_processes)} GameLoop proces(sen) gevonden.")
        for proc in self.detected_processes:
            try:
                self.log(f"Gevonden: {proc.name()} PID {proc.pid}")
            except Exception:
                pass
        return self.detected_processes

    def get_affinity_list(self):
        if self.core_mode.get() == "all":
            return list(range(self.cpu_count))
        if self.core_mode.get() == "isolated":
            if self.cpu_count >= 6:
                return list(range(2, self.cpu_count))
            return list(range(self.cpu_count))
        return None

    def set_priority(self, proc: psutil.Process):
        mode = self.priority_mode.get()
        if mode == "none":
            return

        try:
            if mode == "high":
                proc.nice(psutil.HIGH_PRIORITY_CLASS)
                self.log(f"{proc.name()} PID {proc.pid}: priority = HIGH")
            elif mode == "above":
                proc.nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
                self.log(f"{proc.name()} PID {proc.pid}: priority = ABOVE NORMAL")
        except Exception as e:
            self.log(f"{proc.name()} PID {proc.pid}: priority niet aangepast: {e}")

    def apply_optimization(self):
        if not self.admin:
            self.log("WAARSCHUWING: start als Administrator voor beste resultaat.")

        procs = self.detect_processes()
        if not procs:
            return

        affinity = self.get_affinity_list()
        changed = 0

        for proc in list(procs):
            try:
                if affinity is not None:
                    proc.cpu_affinity(affinity)
                    self.log(f"{proc.name()} PID {proc.pid}: CPU affinity = {affinity}")
                self.set_priority(proc)
                changed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                self.log(f"Geen toegang tot proces: {e}")
            except Exception as e:
                self.log(f"Fout bij GameLoop optimize: {e}")

        if self.background_lower.get():
            self.lower_background_apps()

        if self.power_mode.get():
            self.set_power_plan()

        if self.game_mode.get():
            self.enable_game_mode()

        self.set_status(f"Ultimate optimize klaar voor {changed} GameLoop proces(sen).")

    def lower_background_apps(self):
        self.log("Veilige achtergrondapps lager zetten...")
        count = 0
        for proc in psutil.process_iter(["pid", "name"]):
            try:
                name = proc.info.get("name")
                if name in SAFE_BACKGROUND_NAMES:
                    proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                    count += 1
                    self.log(f"{name} PID {proc.pid}: priority = BELOW NORMAL")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            except Exception as e:
                self.log(f"Background app fout: {e}")
        self.log(f"Achtergrondapps aangepast: {count}")

    def set_power_plan(self):
        self.log("Power plan optimaliseren...")
        ultimate = "e9a42b02-d5df-448d-aa00-03f14749eb61"
        high = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

        out = run_cmd(["powercfg", "-duplicatescheme", ultimate])
        if out:
            self.log(out)

        out = run_cmd(["powercfg", "-setactive", ultimate])
        if out:
            self.log(out)

        active = run_cmd(["powercfg", "/getactivescheme"])
        if ultimate.lower() not in active.lower():
            self.log("Ultimate niet actief, fallback naar High Performance.")
            out = run_cmd(["powercfg", "-setactive", high])
            if out:
                self.log(out)

        self.log(run_cmd(["powercfg", "/getactivescheme"]))

    def enable_game_mode(self):
        self.log("Windows Game Mode aanzetten...")
        out1 = reg_add(r"HKCU\Software\Microsoft\GameBar", "AllowAutoGameMode", "1")
        out2 = reg_add(r"HKCU\Software\Microsoft\GameBar", "AutoGameModeEnabled", "1")
        if out1:
            self.log(out1)
        if out2:
            self.log(out2)

    def start_watchdog(self):
        if self.watchdog_running:
            self.set_status("Watchdog draait al.")
            return
        self.watchdog_running = True
        self.watchdog_thread = threading.Thread(target=self.watchdog_loop, daemon=True)
        self.watchdog_thread.start()
        self.set_status("Watchdog gestart: optimalisatie wordt automatisch opnieuw toegepast.")

    def stop_watchdog(self):
        self.watchdog_running = False
        self.set_status("Watchdog gestopt.")

    def watchdog_loop(self):
        while self.watchdog_running:
            try:
                self.apply_optimization()
                interval = max(5, int(self.watchdog_interval.get()))
                for _ in range(interval):
                    if not self.watchdog_running:
                        break
                    time.sleep(1)
            except Exception as e:
                self.log(f"Watchdog fout: {e}")
                time.sleep(5)

    def update_stats_loop(self):
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            self.cpu_usage_text.set(f"CPU: {cpu:.0f}%")
            self.ram_usage_text.set(f"RAM: {ram:.0f}%")

            count = 0
            for proc in psutil.process_iter(["name"]):
                try:
                    if proc.info.get("name") in PROCESS_NAMES:
                        count += 1
                except Exception:
                    pass
            self.gameloop_text.set(f"GameLoop: {count} process(es)" if count else "GameLoop: not detected")
        except Exception:
            pass
        self.after(1500, self.update_stats_loop)

    def show_115_settings(self):
        messagebox.showinfo(
            "Best settings voor 115+ target",
            "Belangrijk: 115 FPS kan niet 100% gegarandeerd worden.\n\n"
            "Gebruik dit voor de hoogste kans op 115-120 FPS:\n\n"
            "GameLoop:\n"
            "- Resolution: 1920x1080\n"
            "- DPI: 160\n"
            "- FPS cap: 120\n"
            "- Rendering: DirectX+\n"
            "- Anti-aliasing: OFF\n"
            "- Shadows: OFF in game\n"
            "- Memory: 8192 MB of 16384 MB\n"
            "- Processor: 8 cores\n\n"
            "Tool:\n"
            "- CPU Mode: Recommended cores 2-last\n"
            "- Priority: High\n"
            "- Watchdog: ON, 10 sec\n\n"
            "Monitor:\n"
            "- Niet 3440x1440 gebruiken in GameLoop als je 115+ stabiel wil."
        )

    def open_log_location(self):
        try:
            LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            os.startfile(str(LOG_PATH.parent))
        except Exception as e:
            messagebox.showerror("Fout", str(e))


if __name__ == "__main__":
    app = UltimateStabilizer()
    app.mainloop()
