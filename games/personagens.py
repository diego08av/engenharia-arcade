import math
from pathlib import Path

import pygame

# ==========================================
# CONFIGURAÇÕES DOS PERSONAGENS
# ==========================================

PERSONAGENS = [
    {"nome": "CLASSICO", "preco": 0},
    {"nome": "ROBO", "preco": 5},
    {"nome": "HEROI", "preco": 10},
]

PASTA_PERSONAGENS = Path(__file__).resolve().parent.parent / "assets" / "flappy" / "personagens"

SPRITES = {}
CACHE_ESCALAS = {}


# ==========================================
# CARREGAR SPRITES
# ==========================================


def carregar_sprites():

    global SPRITES

    if SPRITES:
        return

    for nome in ("CLASSICO", "ROBO", "HEROI"):
        quadros = []

        for indice in range(3):
            arquivo = PASTA_PERSONAGENS / f"{nome.lower()}_{indice}.png"

            if arquivo.exists():
                try:
                    imagem = pygame.image.load(str(arquivo)).convert_alpha()

                    quadros.append(imagem)

                except pygame.error as erro:
                    print(f"Erro ao carregar {arquivo.name}:", erro)

        SPRITES[nome] = quadros if len(quadros) == 3 else []


# ==========================================
# PERSONAGENS PROVISÓRIOS
# PARA SKINS QUE AINDA NÃO TÊM PNG
# ==========================================


def desenhar_provisorio(tela, nome, x, y, tempo, velocidade_y, escala):

    tamanho = max(8, int(20 * escala))

    x = int(x)
    y = int(y)

    if nome == "ROBO":
        cor = (90, 165, 235)
    elif nome == "HEROI":
        cor = (245, 95, 100)
    else:
        cor = (255, 215, 70)

    # Corpo
    pygame.draw.circle(tela, (20, 25, 45), (x, y), tamanho + 2)

    pygame.draw.circle(tela, cor, (x, y), tamanho)

    # Asa animada
    movimento = math.sin(tempo * 0.3) * tamanho * 0.35

    pygame.draw.ellipse(
        tela,
        (245, 185, 65) if nome != "ROBO" else (150, 210, 255),
        (x - tamanho * 0.7, y + movimento, tamanho, tamanho * 0.65),
    )

    # Olho
    pygame.draw.circle(
        tela,
        (255, 255, 255),
        (x + int(tamanho * 0.4), y - int(tamanho * 0.35)),
        max(3, tamanho // 3),
    )

    pygame.draw.circle(
        tela, (15, 20, 35), (x + int(tamanho * 0.5), y - int(tamanho * 0.35)), max(2, tamanho // 7)
    )

    # Bico
    pygame.draw.polygon(
        tela,
        (255, 125, 35),
        [
            (x + tamanho * 0.65, y),
            (x + tamanho * 1.2, y + tamanho * 0.2),
            (x + tamanho * 0.65, y + tamanho * 0.4),
        ],
    )


# ==========================================
# DESENHAR PERSONAGEM
# ==========================================


def desenhar_personagem(tela, nome, x, y, tempo, velocidade_y=0, escala=1):

    carregar_sprites()

    nome = str(nome).upper()

    quadros = SPRITES.get(nome, [])

    if len(quadros) != 3:
        desenhar_provisorio(tela, nome, x, y, tempo, velocidade_y, escala)

        return

    # Sequência: asas altas, médias, baixas, médias
    sequencia = [0, 1, 2, 1]

    indice = sequencia[int(tempo * 0.16) % len(sequencia)]

    imagem_original = quadros[indice]

    # O tamanho base corresponde aproximadamente
    # ao pássaro anterior do Flappy Bird.
    tamanho = max(12, int(52 * escala))

    chave = (nome, indice, tamanho)

    if chave not in CACHE_ESCALAS:
        CACHE_ESCALAS[chave] = pygame.transform.scale(imagem_original, (tamanho, tamanho))

    imagem = CACHE_ESCALAS[chave]

    # Inclinação suave conforme a velocidade vertical
    angulo = max(-35, min(25, -velocidade_y * 3))

    imagem_rotacionada = pygame.transform.rotate(imagem, angulo)

    rect = imagem_rotacionada.get_rect(center=(int(x), int(y)))

    tela.blit(imagem_rotacionada, rect)
