import json
import threading
import time
from datetime import datetime, timedelta

import cv2
import numpy as np
import pyautogui
import pygetwindow as gw
from PIL import ImageGrab

from config import (
    GAME_WINDOW_TITLE,
    CHEST_STAGES,
    DEFAULT_STAGE,
    COOLDOWN_MINUTES,
    CHEST_TEMPLATE_THRESHOLD,
    CHEST_CHECK_INTERVAL,
)

COOLDOWNS_FILE = "cooldowns.json"
POSITIONS_FILE = "positions.json"

pyautogui.PAUSE = 0.4
pyautogui.FAILSAFE = True


# ─────────────────────────── helpers ───────────────────────────

def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_window():
    wins = [w for w in gw.getAllWindows() if GAME_WINDOW_TITLE.lower() in w.title.lower()]
    if not wins:
        raise RuntimeError(f"Janela '{GAME_WINDOW_TITLE}' não encontrada")
    return wins[0]


def click_at(win, pos):
    x = win.left + pos["x"]
    y = win.top + pos["y"]
    pyautogui.moveTo(x, y)
    time.sleep(0.15)
    pyautogui.click()


def open_blue_chest(win, pos):
    x = win.left + pos["x"]
    y = win.top + pos["y"]
    pyautogui.moveTo(x, y)
    time.sleep(0.15)
    pyautogui.rightClick()


def navigate_to(stage, win, pos):
    diff = stage["difficulty"]
    act  = stage["act"]
    sid  = stage["stage"]

    try:
        win.activate()
    except Exception:
        pass
    time.sleep(0.4)

    click_at(win, pos["difficulty_dropdown"])
    time.sleep(0.4)
    click_at(win, pos[f"difficulty_{diff}"])
    time.sleep(0.4)
    click_at(win, pos[f"act_{act}"])
    time.sleep(0.4)
    click_at(win, pos[f"stage_{act}_{sid}"])
    time.sleep(0.4)


def grab_region(x, y, w, h):
    return ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)


def load_template():
    tmpl = cv2.imread("chest_notification_template.png", cv2.IMREAD_GRAYSCALE)
    if tmpl is None:
        raise FileNotFoundError(
            "chest_notification_template.png não encontrado. "
            "Execute capture_template.py com a notificação visível."
        )
    return tmpl


def _match_template(win, template_gray):
    screenshot = grab_region(win.left, win.top, win.width, win.height)
    img_gray   = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
    th, tw = template_gray.shape
    if th > img_gray.shape[0] or tw > img_gray.shape[1]:
        return 0.0
    result = cv2.matchTemplate(img_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, _ = cv2.minMaxLoc(result)
    return round(max_val, 3)


def is_blue_chest_visible(win, pos, radius=40):
    """Checa pixels azuis ao redor da coordenada calibrada do baú."""
    cx = win.left + pos["x"]
    cy = win.top  + pos["y"]
    screenshot = grab_region(cx - radius, cy - radius, radius * 2, radius * 2)
    img   = np.array(screenshot)
    red   = img[:, :, 0].astype(int)
    green = img[:, :, 1].astype(int)
    blue  = img[:, :, 2].astype(int)
    # Azul típico do baú: canal B alto, R baixo
    mask  = (blue > 120) & (blue > red + 40) & (blue > green + 20)
    return int(np.sum(mask)) >= 15


def find_chest_notification(win, template_gray):
    # Scan apenas a parte inferior onde a notificação aparece
    region_h   = max(80, int(win.height * 0.35))
    screenshot = grab_region(win.left, win.bottom - region_h, win.width, region_h)
    img_gray   = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
    th, tw = template_gray.shape
    if th > img_gray.shape[0] or tw > img_gray.shape[1]:
        return False, 0.0
    result     = cv2.matchTemplate(img_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, _ = cv2.minMaxLoc(result)
    confidence = round(max_val, 3)
    return confidence >= CHEST_TEMPLATE_THRESHOLD, confidence


def stage_key(s):
    return f"{s['difficulty']}|{s['act']}|{s['stage']}"


def stage_label(s):
    return f"{s['difficulty']} | Ato {s['act']} | {s['stage']}"


def secs_until_next(cooldowns):
    now   = time.time()
    limit = COOLDOWN_MINUTES * 60
    vals  = [limit - (now - cooldowns.get(stage_key(s), 0)) for s in CHEST_STAGES]
    return max(0.0, min(vals))


# ─────────────────────────── BotRunner ───────────────────────────

class BotRunner:
    def __init__(self, log_cb=None, status_cb=None, start_index=0):
        self.log_cb      = log_cb    or (lambda msg: print(msg))
        self.status_cb   = status_cb or (lambda data: None)
        self.start_index = start_index
        self._search_from = start_index  # próxima busca começa aqui
        self.cooldowns   = load_json(COOLDOWNS_FILE)
        self._stop       = threading.Event()
        self._thread     = None
        self._state      = "idle"
        self._current    = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    def set_start_index(self, idx):
        self.start_index  = idx
        self._search_from = idx

    def reset_cooldown(self, s):
        self.cooldowns.pop(stage_key(s), None)
        save_json(COOLDOWNS_FILE, self.cooldowns)
        self._emit()

    # ── internals ──

    def _log(self, msg):
        self.log_cb(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

    def _emit(self, state=None):
        if state:
            self._state = state
        self.status_cb({
            "cooldowns":     dict(self.cooldowns),
            "current_stage": self._current,
            "state":         self._state,
            "search_from":   self._search_from,
        })

    def _next_ready(self):
        now   = time.time()
        limit = COOLDOWN_MINUTES * 60
        n     = len(CHEST_STAGES)
        for i in range(n):
            idx = (self._search_from + i) % n
            s   = CHEST_STAGES[idx]
            if now - self.cooldowns.get(stage_key(s), 0) >= limit:
                return idx, s
        return None, None

    def _wait_for_chest(self, win, stage, template):
        self._emit("waiting_chest")
        self._log(f"Aguardando baú em {stage_label(stage)}...")

        while not self._stop.is_set():
            found, confidence = find_chest_notification(win, template)
            if found:
                self._log("─" * 40)
                self._log(f"★  Baú obtido! (confiança: {confidence})")
                self._log("─" * 40)
                return True
            self._stop.wait(CHEST_CHECK_INTERVAL)

        return False

    def _loop(self):
        pos = load_json(POSITIONS_FILE)
        if not pos:
            self._log("Calibração não encontrada. Execute calibrate.py primeiro.")
            return
        if "open_blue_chest" not in pos:
            self._log("Recalibre: posição 'open_blue_chest' não encontrada em positions.json.")
            return

        try:
            template = load_template()
        except FileNotFoundError as e:
            self._log(str(e))
            return

        on_default = False
        self._emit("running")
        self._log("Loop iniciado.")

        while not self._stop.is_set():
            try:
                win = get_window()
            except RuntimeError as e:
                self._log(f"{e}. Aguardando 15s...")
                self._stop.wait(15)
                continue

            ready_idx, ready = self._next_ready()

            if ready:
                on_default    = False
                self._current = ready
                self._emit("navigating")
                self._log(f"Stage disponível → {stage_label(ready)}")
                try:
                    navigate_to(ready, win, pos)
                    time.sleep(1.0)
                    if is_blue_chest_visible(win, pos["open_blue_chest"]):
                        self._log("Baú azul encontrado — abrindo...")
                        open_blue_chest(win, pos["open_blue_chest"])
                    if self._wait_for_chest(win, ready, template):
                        self.cooldowns[stage_key(ready)] = time.time()
                        save_json(COOLDOWNS_FILE, self.cooldowns)
                        self._search_from = (ready_idx + 1) % len(CHEST_STAGES)
                        self._emit()

                except pyautogui.FailSafeException:
                    self._log("Failsafe ativado. Bot encerrado.")
                    break
                except Exception as e:
                    self._log(f"Erro: {e}")
                    self._stop.wait(5)

            else:
                wait = secs_until_next(self.cooldowns)
                if not on_default:
                    self._current = DEFAULT_STAGE
                    self._emit("on_default")
                    self._log(f"Todos em cooldown → stage padrão: {stage_label(DEFAULT_STAGE)}")
                    try:
                        navigate_to(DEFAULT_STAGE, win, pos)
                        on_default = True
                    except pyautogui.FailSafeException:
                        self._log("Failsafe ativado. Bot encerrado.")
                        break
                    except Exception as e:
                        self._log(f"Erro: {e}")

                next_at = datetime.now() + timedelta(seconds=wait)
                self._log(f"Próximo baú às {next_at.strftime('%H:%M:%S')} ({wait / 60:.1f} min).")
                self._emit("waiting")

                elapsed = 0
                while elapsed < wait and not self._stop.is_set():
                    self._stop.wait(min(CHEST_CHECK_INTERVAL, wait - elapsed))
                    elapsed += CHEST_CHECK_INTERVAL
                    self._emit()
                    if self._next_ready()[0] is not None:
                        break

        self._emit("idle")
        self._log("Bot parado.")


if __name__ == "__main__":
    runner = BotRunner()
    try:
        runner.start()
        runner._thread.join()
    except KeyboardInterrupt:
        runner.stop()
        print("\nBot encerrado.")
