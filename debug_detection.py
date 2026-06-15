"""
Rode com a notificação "Baú de tesouro" visível para confirmar que o template matching funciona.
"""
import cv2
import numpy as np
import pygetwindow as gw
from PIL import ImageGrab
from config import GAME_WINDOW_TITLE, CHEST_TEMPLATE_THRESHOLD
from bot import grab_region, load_template

wins = [w for w in gw.getAllWindows() if GAME_WINDOW_TITLE.lower() in w.title.lower()]
if not wins:
    print(f"Janela '{GAME_WINDOW_TITLE}' não encontrada.")
    exit()

win = wins[0]
print(f"Janela: '{win.title}' em ({win.left}, {win.top}) {win.width}x{win.height}")

template = load_template()
print(f"Template carregado: {template.shape[1]}x{template.shape[0]}px")

screenshot = grab_region(win.left, win.top, win.width, win.height)
screenshot.save("debug_region.png")
print("Screenshot salva em debug_region.png")

img_gray = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
result   = cv2.matchTemplate(img_gray, template, cv2.TM_CCOEFF_NORMED)
_, max_val, _, max_loc = cv2.minMaxLoc(result)

print(f"\nConfiança máxima: {max_val:.3f}")
print(f"Posição encontrada: {max_loc}")
print(f"Threshold configurado: {CHEST_TEMPLATE_THRESHOLD}")
print(f"Resultado: {'✓ DETECTARIA o baú' if max_val >= CHEST_TEMPLATE_THRESHOLD else '✗ NÃO detectaria'}")
