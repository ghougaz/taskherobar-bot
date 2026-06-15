GAME_WINDOW_TITLE = "TaskBarHero"  # Ajuste se o título for diferente (cheque no Gerenciador de Tarefas)

COOLDOWN_MINUTES = 13  # Cooldown do baú em minutos

# Detecção da notificação do baú (por cor de pixel)
CHEST_TEMPLATE_THRESHOLD = 0.70  # Confiança mínima do template matching (0.0–1.0)
CHEST_CHECK_INTERVAL     = 2     # Segundos entre cada verificação

# Stages que dropam baú — edite livremente
CHEST_STAGES = [
    {"difficulty": "Pesadelo", "act": 1, "stage": "1-9"},
    {"difficulty": "Pesadelo", "act": 3, "stage": "3-5"},
    {"difficulty": "Inferno",  "act": 2, "stage": "2-5"},
]

# Stage padrão quando todos os stages de baú estão em cooldown
DEFAULT_STAGE = {"difficulty": "Inferno", "act": 3, "stage": "3-6"}
