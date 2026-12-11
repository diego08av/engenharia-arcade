"""Telas PNG completas, com hitboxes e espacos para dados reais do jogo."""

import sys
from pathlib import Path

import pygame

RAIZ = (
    Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
)
ARQUIVOS = {
    "snake_inicio": "assets/snake/interface/inicio_v2.png",
    "city_inicio": "assets/city_escape/interface/inicio_v2.png",
    "snake_pausa": "assets/snake/interface/pausa_v2.png",
    "snake_morte": "assets/snake/interface/derrota_v2.png",
    "snake_skins": "assets/snake/interface/skins_v2.png",
    "snake_mapas": "assets/snake/interface/mapas_v2.png",
    "city_pausa": "assets/city_escape/interface/pausa_v2.png",
    "city_morte": "assets/city_escape/interface/derrota_v2.png",
}
AREAS = {
    "snake_inicio": {
        "jogar": (212, 468, 276, 56),
        "ajuda": (511, 468, 275, 56),
        "skins": (218, 545, 173, 43),
        "mapas": (410, 545, 180, 43),
        "arcade": (605, 545, 178, 43),
    },
    "city_inicio": {
        "jogar": (163, 173, 348, 309),
        "aventura": (524, 173, 404, 309),
        "ajuda": (236, 533, 254, 52),
        "arcade": (518, 533, 248, 52),
    },
    "snake_pausa": {
        "continuar": (327, 294, 351, 60),
        "reiniciar": (327, 363, 351, 61),
        "menu": (327, 435, 351, 61),
    },
    "city_pausa": {
        "continuar": (341, 266, 320, 60),
        "reiniciar": (341, 338, 320, 62),
        "menu": (341, 411, 320, 62),
    },
    "snake_morte": {"reiniciar": (303, 374, 394, 55), "menu": (303, 443, 394, 55)},
    "city_morte": {"reiniciar": (315, 379, 374, 64), "menu": (315, 455, 374, 62)},
    "snake_skins": {"voltar": (387, 537, 227, 48)},
    "snake_mapas": {
        "mapa_0": (65, 155, 280, 339),
        "mapa_1": (360, 155, 280, 339),
        "mapa_2": (655, 155, 280, 339),
        "voltar": (388, 535, 224, 61),
    },
}
SKINS_ORDEM = ("ciano", "verde", "roxo", "vermelho", "ouro", "gelo", "agente", "cosmica", "turbo")
AREAS["snake_skins"].update(
    {
        "skin_" + skin: ((114, 377, 636)[i % 3], (147, 275, 402)[i // 3], 251, 121)
        for i, skin in enumerate(SKINS_ORDEM)
    }
)


def areas_menu(nome):
    return {acao: pygame.Rect(rect) for acao, rect in AREAS[nome].items()}


class MenusIlustrados:
    def __init__(self, nomes):
        self.imagens = {}
        self.areas = {}
        for nome in nomes:
            imagem = pygame.image.load(str(RAIZ / ARQUIVOS[nome])).convert()
            self.imagens[nome] = pygame.transform.scale(imagem, (1000, 650))
            self.areas[nome] = areas_menu(nome)

    def desenhar(self, tela, nome, mouse):
        tela.blit(self.imagens[nome], (0, 0))
        for acao, rect in self.areas[nome].items():
            if not acao.startswith("skin_") and rect.collidepoint(mouse):
                pygame.draw.rect(tela, (169, 240, 255), rect, 2)
