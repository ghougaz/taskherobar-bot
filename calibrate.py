import json
import sys
import time
import pyautogui
import pygetwindow as gw

from config import GAME_WINDOW_TITLE, CHEST_STAGES, DEFAULT_STAGE


def list_windows():
    print("\nJanelas abertas no momento:")
    for w in gw.getAllWindows():
        if w.title.strip():
            print(f"  '{w.title}'")
    print()


def get_window():
    wins = [w for w in gw.getAllWindows() if GAME_WINDOW_TITLE.lower() in w.title.lower()]
    if not wins:
        print(f"Janela com '{GAME_WINDOW_TITLE}' não encontrada.")
        list_windows()
        print(f"Ajuste GAME_WINDOW_TITLE em config.py com o título correto.")
        sys.exit(1)
    return wins[0]


def record(prompt, win):
    print(f"\n  >>> {prompt}")
    input("      Posicione o mouse e pressione ENTER...")
    x, y = pyautogui.position()
    pos = {"x": x - win.left, "y": y - win.top}
    print(f"      Salvo: offset ({pos['x']}, {pos['y']}) relativo à janela")
    return pos


def main():
    print("=" * 50)
    print("     CALIBRAÇÃO DO BOT - TaskBarHero")
    print("=" * 50)
    print("\nEste script vai registrar onde ficam os elementos da UI.")
    print("Para cada elemento: posicione o mouse sobre ele e pressione ENTER.\n")

    win = get_window()
    try:
        win.activate()
    except Exception:
        pass
    print(f"Janela encontrada: '{win.title}' em ({win.left}, {win.top})\n")

    positions = {}

    # ------------------------------------------------------------------ #
    # PASSO 1 — Dropdown de dificuldade
    # ------------------------------------------------------------------ #
    input("\n[PASSO 1] Abra o Portal e deixe a tela de seleção de stage visível.\n"
          "          Pressione ENTER para continuar...")
    positions["difficulty_dropdown"] = record(
        "Hover sobre o DROPDOWN de dificuldade (texto 'Pesadelo' / 'Normal' / 'Inferno')", win
    )

    # ------------------------------------------------------------------ #
    # PASSO 2 — Opções do dropdown
    # ------------------------------------------------------------------ #
    input("\n[PASSO 2] CLIQUE no dropdown para abrir as opções.\n"
          "          Pressione ENTER quando estiver aberto...")
    positions["difficulty_Normal"]   = record("Hover sobre a opção 'Normal'", win)
    positions["difficulty_Pesadelo"] = record("Hover sobre a opção 'Pesadelo'", win)
    positions["difficulty_Inferno"]  = record("Hover sobre a opção 'Inferno'", win)

    # ------------------------------------------------------------------ #
    # PASSO 3 — Abas dos Atos
    # ------------------------------------------------------------------ #
    input("\n[PASSO 3] Feche o dropdown (ESC ou clique fora).\n"
          "          Pressione ENTER para continuar...")
    positions["act_1"] = record("Hover sobre a aba 'Ato 1'", win)
    positions["act_2"] = record("Hover sobre a aba 'Ato 2'", win)
    positions["act_3"] = record("Hover sobre a aba 'Ato 3'", win)

    # ------------------------------------------------------------------ #
    # PASSO 4 — Nós dos stages (por Ato — posição é igual em qualquer dificuldade)
    # ------------------------------------------------------------------ #
    all_stages = CHEST_STAGES + [DEFAULT_STAGE]
    seen = set()
    unique = []
    for s in all_stages:
        k = (s["act"], s["stage"])
        if k not in seen:
            seen.add(k)
            unique.append(s)

    print("\n[PASSO 4] Vamos calibrar cada nó de stage.")
    print("          Os nós têm a mesma posição em qualquer dificuldade — basta ter o Ato certo aberto.")

    for s in unique:
        act = s["act"]
        sid = s["stage"]
        input(f"\n  Clique na aba 'Ato {act}' para exibir o mapa desse Ato.\n"
              f"  Pressione ENTER quando o mapa do Ato {act} estiver visível...")
        key = f"stage_{act}_{sid}"
        positions[key] = record(f"Hover sobre o nó [{sid}] no mapa", win)

    # ------------------------------------------------------------------ #
    # Salvar
    # ------------------------------------------------------------------ #
    # PASSO 5 — Right-click após trocar de stage
    # ------------------------------------------------------------------ #
    input("\n[PASSO 5] Vamos calibrar o ponto de Abrir o bau azul  executado após cada troca de stage.\n"
          "          Pressione ENTER quando o jogo estiver visível...")
    positions["open_blue_chest"] = record(
        "Hover sobre o ponto onde o bot deve dar RIGHT-CLICK para abrir o bau azul ao chegar num stage", win
    )

    with open("positions.json", "w", encoding="utf-8") as f:
        json.dump(positions, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 50)
    print("  Calibração concluída! 'positions.json' salvo.")
    print("  Execute 'python bot.py' para iniciar o bot.")
    print("=" * 50)


if __name__ == "__main__":
    main()
