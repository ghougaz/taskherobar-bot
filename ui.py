import queue
import time
import tkinter as tk
from tkinter import ttk, scrolledtext

from config import CHEST_STAGES, DEFAULT_STAGE, COOLDOWN_MINUTES
from bot import BotRunner, stage_key, stage_label, load_json, save_json, COOLDOWNS_FILE

# ─── paleta ───
BG       = "#1e1f22"
PANEL    = "#2b2d30"
BORDER   = "#3c3f41"
FG       = "#cdd6f4"
FG_DIM   = "#6c7086"
GREEN    = "#a6e3a1"
GREEN_BG = "#1e3a2f"
ORANGE   = "#fab387"
ORG_BG   = "#3a2a1a"
BLUE     = "#89b4fa"
BLUE_BG  = "#1a2a3a"
RED      = "#f38ba8"
STAR     = "#f9e2af"
BTN_GO   = "#40a02b"
BTN_STOP = "#d20f39"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TaskBarHero Bot")
        self.configure(bg=BG)
        self.resizable(False, False)

        self._queue  = queue.Queue()
        self._bot    = None
        self._status = {"cooldowns": {}, "current_stage": None, "state": "idle"}

        self._build()
        self._center()
        self._tick()

    # ─────────────── layout ───────────────

    def _build(self):
        root_pad = {"padx": 14, "pady": 6}

        # ── header ──
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=14, pady=(14, 4))
        tk.Label(hdr, text="TaskBarHero Bot", bg=BG, fg=FG,
                 font=("Segoe UI", 15, "bold")).pack(side="left")

        # ── controls ──
        ctrl = tk.Frame(self, bg=PANEL, bd=0, highlightthickness=1,
                        highlightbackground=BORDER)
        ctrl.pack(fill="x", **root_pad)

        inner = tk.Frame(ctrl, bg=PANEL, padx=12, pady=10)
        inner.pack(fill="x")

        self._btn_start = tk.Button(
            inner, text="▶  Iniciar Bot", command=self._start,
            bg=BTN_GO, fg="white", activebackground="#33801f", activeforeground="white",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=5, cursor="hand2",
            bd=0
        )
        self._btn_start.pack(side="left", padx=(0, 8))

        self._btn_stop = tk.Button(
            inner, text="■  Parar", command=self._stop,
            bg=BTN_STOP, fg="white", activebackground="#a00b2b", activeforeground="white",
            font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=5,
            cursor="hand2", state="disabled", bd=0
        )
        self._btn_stop.pack(side="left", padx=(0, 20))

        tk.Label(inner, text="Estado:", bg=PANEL, fg=FG_DIM,
                 font=("Segoe UI", 10)).pack(side="left")
        self._lbl_state = tk.Label(inner, text="● Parado", bg=PANEL,
                                   font=("Segoe UI", 10, "bold"), fg=FG_DIM)
        self._lbl_state.pack(side="left", padx=6)

        # ── cycle panel ──
        cyc = tk.Frame(self, bg=PANEL, bd=0, highlightthickness=1,
                       highlightbackground=BORDER)
        cyc.pack(fill="x", **root_pad)

        cyc_inner = tk.Frame(cyc, bg=PANEL, padx=12, pady=10)
        cyc_inner.pack(fill="x")

        tk.Label(cyc_inner, text="CICLO DE STAGES", bg=PANEL, fg=FG_DIM,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 8))

        # start selector
        sel = tk.Frame(cyc_inner, bg=PANEL)
        sel.pack(fill="x", pady=(0, 10))
        tk.Label(sel, text="Início do ciclo:", bg=PANEL, fg=FG,
                 font=("Segoe UI", 10)).pack(side="left")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TCombobox",
                        fieldbackground=BORDER, background=BORDER,
                        foreground=FG, selectbackground=BORDER,
                        selectforeground=FG, arrowcolor=FG)

        self._combo = ttk.Combobox(
            sel, values=[stage_label(s) for s in CHEST_STAGES],
            state="readonly", width=36, font=("Segoe UI", 10), style="Dark.TCombobox"
        )
        self._combo.current(0)
        self._combo.pack(side="left", padx=10)
        self._combo.bind("<<ComboboxSelected>>", self._on_combo)

        # table header
        cols = [("", 3), ("Ato / Stage", 14), ("Dificuldade", 12), ("Status", 20)]
        hdr_row = tk.Frame(cyc_inner, bg=BORDER)
        hdr_row.pack(fill="x")
        for txt, w in cols:
            tk.Label(hdr_row, text=txt, bg=BORDER, fg=FG_DIM,
                     font=("Segoe UI", 8, "bold"), width=w,
                     anchor="w", padx=6, pady=4).pack(side="left")

        # stage rows
        self._rows = []
        tbl = tk.Frame(cyc_inner, bg=PANEL)
        tbl.pack(fill="x", pady=(1, 0))

        for s in CHEST_STAGES:
            row_frame = tk.Frame(tbl, bg=PANEL)
            row_frame.pack(fill="x", pady=1)

            star = tk.Label(row_frame, text="", bg=PANEL, fg=STAR,
                            font=("Segoe UI", 11), width=3, anchor="center", pady=6)
            star.pack(side="left")

            stg = tk.Label(row_frame, text=f"Ato {s['act']}  ·  {s['stage']}", bg=PANEL,
                           fg=FG, font=("Segoe UI", 10), width=14, anchor="w", padx=6, pady=6)
            stg.pack(side="left")

            dif = tk.Label(row_frame, text=s["difficulty"], bg=PANEL,
                           fg=FG, font=("Segoe UI", 10), width=12, anchor="w", padx=6, pady=6)
            dif.pack(side="left")

            cd = tk.Label(row_frame, text="—", bg=PANEL,
                          fg=FG_DIM, font=("Segoe UI", 10, "bold"), width=20, anchor="w", padx=6, pady=6)
            cd.pack(side="left")

            rst = tk.Button(
                row_frame, text="↺", cursor="hand2", relief="flat", bd=0,
                bg=PANEL, fg=FG_DIM, activebackground=BORDER, activeforeground=FG,
                font=("Segoe UI", 11), padx=6, pady=2,
                command=lambda stage=s: self._reset_stage(stage)
            )
            rst.pack(side="left", padx=(4, 0))

            self._rows.append({
                "frame": row_frame,
                "star": star, "stg": stg, "dif": dif, "cd": cd, "rst": rst,
                "widgets": [row_frame, star, stg, dif, cd, rst]
            })

        # default stage label
        tk.Label(cyc_inner, text=f"Stage padrão:  {stage_label(DEFAULT_STAGE)}",
                 bg=PANEL, fg=FG_DIM, font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 0))

        # ── log ──
        log_frame = tk.Frame(self, bg=PANEL, bd=0, highlightthickness=1,
                             highlightbackground=BORDER)
        log_frame.pack(fill="both", expand=True, padx=14, pady=(6, 14))

        log_inner = tk.Frame(log_frame, bg=PANEL, padx=12, pady=10)
        log_inner.pack(fill="both", expand=True)

        tk.Label(log_inner, text="LOG", bg=PANEL, fg=FG_DIM,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))

        self._log_box = scrolledtext.ScrolledText(
            log_inner, height=11, state="disabled",
            font=("Consolas", 9), bg="#11111b", fg="#cdd6f4",
            relief="flat", padx=8, pady=6, wrap="word",
            insertbackground=FG
        )
        self._log_box.pack(fill="both", expand=True)

        tk.Button(log_inner, text="Limpar", command=self._clear_log,
                  bg=BORDER, fg=FG_DIM, activebackground=BORDER, activeforeground=FG,
                  font=("Segoe UI", 9), relief="flat", cursor="hand2",
                  padx=8, pady=2, bd=0).pack(anchor="e", pady=(6, 0))

    def _center(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"+{x}+{y}")

    # ─────────────── bot control ───────────────

    def _start(self):
        idx = self._combo.current()
        self._bot = BotRunner(
            log_cb=lambda msg: self._queue.put(("log", msg)),
            status_cb=lambda data: self._queue.put(("status", data)),
            start_index=idx,
        )
        self._bot.start()
        self._btn_start.config(state="disabled")
        self._btn_stop.config(state="normal")

    def _stop(self):
        if self._bot:
            self._bot.stop()
        self._btn_start.config(state="normal")
        self._btn_stop.config(state="disabled")
        self._lbl_state.config(text="● Parado", fg=FG_DIM)

    def _on_combo(self, _=None):
        if self._bot:
            self._bot.set_start_index(self._combo.current())

    def _reset_stage(self, stage):
        if self._bot and self._bot.is_running():
            self._bot.reset_cooldown(stage)
        else:
            cooldowns = load_json(COOLDOWNS_FILE)
            cooldowns.pop(stage_key(stage), None)
            save_json(COOLDOWNS_FILE, cooldowns)
            self._status.setdefault("cooldowns", {}).pop(stage_key(stage), None)
        self._write_log(f"[{__import__('datetime').datetime.now().strftime('%H:%M:%S')}] Cooldown resetado: {stage_label(stage)}")

    # ─────────────── log ───────────────

    def _write_log(self, msg):
        self._log_box.config(state="normal")
        self._log_box.insert("end", msg + "\n")
        self._log_box.see("end")
        self._log_box.config(state="disabled")

    def _clear_log(self):
        self._log_box.config(state="normal")
        self._log_box.delete("1.0", "end")
        self._log_box.config(state="disabled")

    # ─────────────── polling ───────────────

    def _tick(self):
        try:
            while True:
                kind, data = self._queue.get_nowait()
                if kind == "log":
                    self._write_log(data)
                elif kind == "status":
                    self._status = data
        except queue.Empty:
            pass

        self._refresh_state()
        self._refresh_table()

        if self._bot and not self._bot.is_running() and self._btn_stop["state"] == "normal":
            self._stop()

        self.after(500, self._tick)

    def _refresh_state(self):
        if not (self._bot and self._bot.is_running()):
            return
        mapping = {
            "running":       ("● Iniciando...",        GREEN),
            "navigating":    ("● Navegando...",         BLUE),
            "waiting_chest": ("● Aguardando baú...",   ORANGE),
            "waiting":       ("● Aguardando cooldown", "#cba6f7"),
            "on_default":    ("● Stage padrão",        FG_DIM),
            "idle":          ("● Parado",              FG_DIM),
        }
        txt, color = mapping.get(self._status.get("state", "idle"), ("● ...", FG_DIM))
        self._lbl_state.config(text=txt, fg=color)

    def _refresh_table(self):
        now         = time.time()
        limit       = COOLDOWN_MINUTES * 60
        cds         = self._status.get("cooldowns", {})
        current     = self._status.get("current_stage")
        bot_running = bool(self._bot and self._bot.is_running())
        next_i      = self._status.get("search_from", self._combo.current()) if bot_running else self._combo.current()

        for i, (s, row) in enumerate(zip(CHEST_STAGES, self._rows)):
            key       = stage_key(s)
            remaining = limit - (now - cds.get(key, 0))
            is_cur    = bool(current and stage_key(current) == key)

            row["star"].config(text="★" if i == next_i else "")

            if is_cur:
                bg, cd_txt, cd_fg = BLUE_BG, "▶  Em andamento", BLUE
            elif remaining <= 0:
                bg, cd_txt, cd_fg = GREEN_BG, "DISPONÍVEL  ✓", GREEN
            else:
                m, sc = divmod(int(remaining), 60)
                bg, cd_txt, cd_fg = ORG_BG, f"{m:02d}:{sc:02d} restante", ORANGE

            for w in row["widgets"]:
                w.config(bg=bg)
            row["cd"].config(text=cd_txt, fg=cd_fg)


if __name__ == "__main__":
    App().mainloop()
