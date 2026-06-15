"""
Rode com os dois baús visíveis na tela.
Mostra os valores de pixel na região calibrada e salva o recorte.
"""
import numpy as np
import pygetwindow as gw
from PIL import ImageGrab
from bot import grab_region, load_json
from config import GAME_WINDOW_TITLE

wins = [w for w in gw.getAllWindows() if GAME_WINDOW_TITLE.lower() in w.title.lower()]
if not wins:
    print("Janela não encontrada.")
    exit()

win = wins[0]
pos = load_json("positions.json")
chest_pos = pos["open_blue_chest"]

radius = 40
cx = win.left + chest_pos["x"]
cy = win.top  + chest_pos["y"]

screenshot = grab_region(cx - radius, cy - radius, radius * 2, radius * 2)
screenshot.save("debug_blue_chest.png")
print(f"Recorte salvo em debug_blue_chest.png  (centro: {cx},{cy}  raio: {radius}px)")

img   = np.array(screenshot)
red   = img[:, :, 0].astype(int)
green = img[:, :, 1].astype(int)
blue  = img[:, :, 2].astype(int)

print(f"\nCanais na região (min / média / max):")
print(f"  R: {red.min():3d} / {red.mean():.0f} / {red.max():3d}")
print(f"  G: {green.min():3d} / {green.mean():.0f} / {green.max():3d}")
print(f"  B: {blue.min():3d} / {blue.mean():.0f} / {blue.max():3d}")

mask = (blue > 120) & (blue > red + 40) & (blue > green + 20)
print(f"\nPixels azuis com máscara atual (B>120, B>R+40, B>G+20): {int(np.sum(mask))}")

print(f"\n--- Top 5 pixels mais azuis ---")
diff = (blue - red).flatten()
for idx in np.argsort(diff)[-5:][::-1]:
    row, col = divmod(int(idx), radius * 2)
    print(f"  ({col},{row}): R={red[row,col]} G={green[row,col]} B={blue[row,col]}")
