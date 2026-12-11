"""Fisica e progressao do Flappy, sem dependencia das telas."""

import math
import random

import pygame

PASSO = 1 / 120
LARGURA, ALTURA, RAIO = 1000, 650, 20
GRAVIDADE, IMPULSO = 0.45, -9.0


def dificuldade(pontos, tempo=0):
    progresso = 1 - math.exp(-(max(0, pontos) / 28 + max(0, tempo) / 200))
    return {
        "velocidade": 4.0 + 3.4 * progresso,
        "abertura": round(220 - 60 * progresso),
        "intervalo": 1.6 - 0.3 * progresso,
        "variacao": round(85 + 20 * progresso),
    }


def novo_jogo():
    return {
        "y": 300.0,
        "velocidade_y": 0.0,
        "canos": [],
        "pontos": 0,
        "contador": 0.0,
        "tempo_partida": 0.0,
        "acumulador": 0.0,
        "morto": False,
        "recompensa_recebida": False,
        "centro_anterior": 325,
        "recorde_anunciado": False,
    }


def novo_cano(jogo, rng=random):
    cfg = dificuldade(jogo["pontos"], jogo["tempo_partida"])
    abertura = cfg["abertura"]
    anterior = jogo["centro_anterior"]
    minimo = math.ceil(abertura / 2 + 75)
    maximo = math.floor(ALTURA - abertura / 2 - 75)
    centro = rng.randint(
        max(minimo, anterior - cfg["variacao"]), min(maximo, anterior + cfg["variacao"])
    )
    jogo["centro_anterior"] = centro
    return {
        "x": float(LARGURA),
        "altura": round(centro - abertura / 2),
        "abertura": abertura,
        "pontuou": False,
    }


def retangulos_cano(cano):
    x, h = int(cano["x"]), cano["altura"]
    y = h + cano["abertura"]
    # Inclui exatamente o acabamento de 95px que aparece na arte.
    return (
        pygame.Rect(x, 0, 85, h),
        pygame.Rect(x - 5, h - 25, 95, 25),
        pygame.Rect(x, y, 85, ALTURA - y),
        pygame.Rect(x - 5, y, 95, 25),
    )


def _passo(jogo, dt, rng, eventos):
    quadros = dt * 60
    jogo["tempo_partida"] += dt
    cfg = dificuldade(jogo["pontos"], jogo["tempo_partida"])
    jogo["velocidade_y"] += GRAVIDADE * quadros
    jogo["y"] += jogo["velocidade_y"] * quadros
    jogo["contador"] += dt
    if jogo["contador"] >= cfg["intervalo"]:
        jogo["contador"] -= cfg["intervalo"]
        jogo["canos"].append(novo_cano(jogo, rng))
    for cano in jogo["canos"]:
        cano["x"] -= cfg["velocidade"] * quadros
    passaro = pygame.Rect(250 - RAIO, round(jogo["y"]) - RAIO, RAIO * 2, RAIO * 2)
    bateu = jogo["y"] - RAIO <= 0 or jogo["y"] + RAIO >= ALTURA
    if not bateu:
        bateu = any(
            passaro.colliderect(rect) for cano in jogo["canos"] for rect in retangulos_cano(cano)
        )
    if bateu:
        jogo["morto"] = True
        eventos.append("derrota")
        return
    for cano in jogo["canos"]:
        if not cano["pontuou"] and cano["x"] + 90 < passaro.left:
            cano["pontuou"] = True
            jogo["pontos"] += 1
            eventos.append("ponto")
            if jogo["pontos"] % 10 == 0:
                eventos.append("fase")
    jogo["canos"] = [c for c in jogo["canos"] if c["x"] + 90 > 0]


def atualizar(jogo, dt, rng=random):
    eventos = []
    if jogo["morto"]:
        return eventos
    jogo["acumulador"] += max(0.0, dt)
    while jogo["acumulador"] + 1e-12 >= PASSO and not jogo["morto"]:
        jogo["acumulador"] = max(0.0, jogo["acumulador"] - PASSO)
        _passo(jogo, PASSO, rng, eventos)
    return eventos
