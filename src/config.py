N_PARTICLES = 10000
DT = 0.008
SUBSTEPS = 2
FPS = 60

PARTICLE_SIZE = 5.5
PARTICLE_ALPHA = 120

# критическое отношение масс Рауса: (1 - sqrt(69)/9) / 2
MU_ROUTH = 0.0385209

PRESETS = {
    "Земля - Луна": {
        "mu": 0.01215,
        "m1_color": "#2ecc71", "m1_size": 20,
        "m2_color": "#dcdde1", "m2_size": 10,
        "p_color": (50, 220, 255)
    },
    "Солнце - Юпитер": {
        "mu": 0.00095,
        "m1_color": "#ffd32a", "m1_size": 24,
        "m2_color": "#ff793f", "m2_size": 12,
        "p_color": (0, 240, 255)
    },
    "Предел Рауса (μ = 0.0385)": {
        "mu": 0.03852,
        "m1_color": "#f1c40f", "m1_size": 22,
        "m2_color": "#e67e22", "m2_size": 13,
        "p_color": (180, 120, 255)
    },
    "Плутон - Харон (неустойчиво)": {
        "mu": 0.1085,
        "m1_color": "#e58e26", "m1_size": 18,
        "m2_color": "#95a5a6", "m2_size": 14,
        "p_color": (255, 90, 140)
    },
    "Тесная двойная система": {
        "mu": 0.28,
        "m1_color": "#3498db", "m1_size": 22,
        "m2_color": "#e74c3c", "m2_size": 18,
        "p_color": (0, 255, 180)
    }
}