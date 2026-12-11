import random

import pygame

# =====================================
# CONFIGURAÇÕES
# =====================================
LARGURA = 1000
ALTURA = 650
ALTURA_CHAO = 70

# Gerador de prédios (sempre o mesmo cenário)
gerador = random.Random(42)
PREDIOS = [
    (x, gerador.randint(120, 350), gerador.choice([(45, 65, 105), (55, 75, 120), (35, 55, 90)]))
    for x in range(0, 1600, 75)
]


def desenhar_cenario(tela, mapa, tempo=0):
    if mapa == "NOVA_YORK":
        tela.fill((85, 145, 215))
        pygame.draw.circle(tela, (255, 220, 140), (820, 115), 55)
        deslocamento = int(tempo * 0.4) % 1500

        for x, altura, cor in PREDIOS:
            pos_x = (x - deslocamento) % 1500 - 100
            topo = ALTURA - ALTURA_CHAO - altura
            pygame.draw.rect(tela, cor, (pos_x, topo, 70, altura))
            for janela_y in range(topo + 20, ALTURA - ALTURA_CHAO - 10, 28):
                for janela_x in range(pos_x + 12, pos_x + 60, 20):
                    pygame.draw.rect(tela, (245, 215, 135), (janela_x, janela_y, 9, 12))

        pygame.draw.rect(tela, (75, 80, 95), (0, ALTURA - ALTURA_CHAO, LARGURA, ALTURA_CHAO))
        for x in range(-100, LARGURA + 100, 110):
            pos_x = (x - int(tempo * 3)) % 1100 - 100
            pygame.draw.rect(tela, (220, 215, 165), (pos_x, ALTURA - 36, 55, 5))
    else:
        tela.fill((115, 195, 255))
        pygame.draw.circle(tela, (255, 230, 145), (840, 115), 55)
        nuvens = [(100, 120), (440, 80), (790, 170)]
        for indice, (x, y) in enumerate(nuvens):
            velocidade = 0.5 + indice * 0.2
            pos_x = int((x - tempo * velocidade) % 1200 - 100)
            for dx, dy, raio in [(0, 0, 30), (32, -12, 38), (68, 0, 30)]:
                pygame.draw.circle(tela, (255, 255, 255), (pos_x + dx, y + dy), raio)
        pygame.draw.ellipse(tela, (100, 195, 110), (-150, 400, 700, 330))
        pygame.draw.ellipse(tela, (65, 165, 90), (350, 440, 800, 300))
        pygame.draw.rect(tela, (65, 175, 95), (0, ALTURA - ALTURA_CHAO, LARGURA, ALTURA_CHAO))
        pygame.draw.rect(tela, (45, 125, 70), (0, ALTURA - ALTURA_CHAO, LARGURA, 8))


def desenhar_cano(tela, x, altura, abertura, mapa):
    x = int(x)
    if mapa == "NOVA_YORK":
        cor = (95, 105, 130)
        borda = (40, 50, 75)
        detalhe = (160, 175, 195)
    else:
        cor = (55, 180, 80)
        borda = (25, 105, 45)
        detalhe = (115, 225, 115)

    inferior_y = altura + abertura

    # O cano inferior termina na borda da tela (y = 650),
    # sem reservar a antiga faixa invisível de 70 pixels.
    for topo, comprimento in [(0, altura), (inferior_y, ALTURA - inferior_y)]:
        pygame.draw.rect(tela, cor, (x, topo, 85, comprimento))
        pygame.draw.rect(tela, borda, (x, topo, 85, comprimento), 4)
        pygame.draw.rect(tela, detalhe, (x + 12, topo, 10, comprimento))

    # Acabamento do cano superior
    pygame.draw.rect(tela, borda, (x - 5, altura - 25, 95, 25), border_radius=4)
    pygame.draw.rect(tela, cor, (x - 2, altura - 22, 89, 19), border_radius=3)

    # Acabamento do cano inferior
    pygame.draw.rect(tela, borda, (x - 5, inferior_y, 95, 25), border_radius=4)
    pygame.draw.rect(tela, cor, (x - 2, inferior_y + 3, 89, 19), border_radius=3)
