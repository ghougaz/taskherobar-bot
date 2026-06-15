"""
Rode esse script COM a notificação "Baú de tesouro" visível na tela.
Ele captura a região da notificação e salva como template para detecção.
"""
import pygetwindow as gw
from PIL import ImageGrab
from config import GAME_WINDOW_TITLE
from bot import get_notification_region

wins = [w for w in gw.getAllWindows() if GAME_WINDOW_TITLE.lower() in w.title.lower()]
if not wins:
    print(f"Janela '{GAME_WINDOW_TITLE}' não encontrada.")
    exit()

win    = wins[0]
region = get_notification_region(win)
x, y, w, h = region["x"], region["y"], region["w"], region["h"]

print(f"Janela: {win.width}x{win.height} em ({win.left}, {win.top})")
print(f"Capturando região: x={x} y={y} w={w} h={h}")

screenshot = ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)
screenshot.save("chest_notification_template.png")

print("\nTemplate salvo em: chest_notification_template.png")
print("Abra a imagem e confirme que a notificação está visível.")
print("Se estiver boa, o bot vai usar essa imagem para detectar o baú.")
