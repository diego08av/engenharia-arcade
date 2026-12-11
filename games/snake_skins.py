"""Catalogo estavel de skins; desbloqueios usam o recorde ja salvo."""

SKINS = {
    "ciano": ("CIRCUITO AZUL", (65, 197, 234), (176, 244, 255)),
    "verde": ("ESMERALDA", (57, 194, 124), (186, 255, 207)),
    "roxo": ("PULSO VIOLETA", (156, 104, 225), (231, 202, 255)),
    "vermelho": ("RUBI NEON", (230, 75, 107), (255, 197, 209)),
    "ouro": ("ENGRENAGEM SOLAR", (229, 173, 60), (255, 238, 164)),
    "gelo": ("GELO ORBITAL", (161, 195, 221), (241, 252, 255)),
    "agente": ("AGENTE 88", (197, 160, 67), (255, 236, 153)),
    "cosmica": ("SERPENTE COSMICA", (115, 66, 188), (245, 141, 255)),
    "turbo": ("TURBO CARMESIM", (212, 64, 85), (123, 239, 255)),
}
METAS_RARAS = {"agente": 10, "cosmica": 25, "turbo": 45}


def disponivel(skin, recorde):
    return skin in SKINS and recorde >= METAS_RARAS.get(skin, 0)


def selecionada(dados):
    skin = dados.get("skin", "ciano")
    return skin if disponivel(skin, dados.get("recorde", 0)) else "ciano"
