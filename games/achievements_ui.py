"""Tela de conquistas e notificacoes independentes da simulacao."""

import math
import sys
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import pygame

from games.achievements import CATALOGO, DEFINICOES, RARIDADES, obter_conquistas
from games.audio import AudioArcade
from games.snake_visual import FontePixel

RAIZ = (
    Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
)
ASSETS = RAIZ / "assets/achievements"
AZUL, BRANCO = (91, 219, 255), (233, 243, 255)


class Recursos:
    def __init__(self):
        self.pixel = FontePixel()
        self.fonte = pygame.font.SysFont("consolas", 16)
        self.pequena = pygame.font.SysFont("consolas", 13)
        self.icones = {
            p.stem: pygame.image.load(str(p)).convert_alpha()
            for p in (ASSETS / "icons").glob("*.png")
        }

    @lru_cache(maxsize=100)
    def icone(self, nome, tamanho=64, bloqueado=False):
        img = self.icones[Path(nome).stem]
        f = min(tamanho / img.get_width(), tamanho / img.get_height())
        img = pygame.transform.scale(
            img, (max(1, round(img.get_width() * f)), max(1, round(img.get_height() * f)))
        )
        if bloqueado:
            img.fill((65, 65, 80, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return img

    def texto(self, tela, texto, pos, cor=BRANCO, maximo=None, pequeno=False):
        fonte = self.pequena if pequeno else self.fonte
        img = fonte.render(str(texto), False, cor)
        if maximo and img.get_width() > maximo:
            img = pygame.transform.scale(
                img, (maximo, max(1, round(img.get_height() * maximo / img.get_width())))
            )
        tela.blit(img, pos)

    def titulo(self, tela, texto, centro, escala=2, cor=AZUL):
        img = self.pixel.render(texto, escala, cor)
        tela.blit(img, img.get_rect(center=centro))


class Notificacoes:
    DURACAO = 4.0

    def __init__(self, servico=None):
        self.servico = servico or obter_conquistas()
        self.recursos = Recursos()
        self.audio = AudioArcade()
        self.atual = None
        self.tempo = 0.0

    def atualizar(self, dt, som=True):
        if self.atual is None and self.servico.fila:
            self.atual = self.servico.fila.popleft()
            self.tempo = 0
            self.audio.recarregar()
            if som:
                self.audio.tocar("conquista")
        elif self.atual is not None:
            self.tempo += max(0.0, dt)
            if self.tempo >= self.DURACAO:
                self.atual = None
                self.tempo = 0

    def desenhar(self, tela):
        if self.atual is None:
            return
        d = DEFINICOES[self.atual]
        cor = RARIDADES[d["raridade"]]
        largura, altura = tela.get_size()
        escala = min(1.0, largura / 1000, altura / 650)
        w, h = min(410, largura - 24), 96
        cartao = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(cartao, (8, 17, 36, 245), (0, 0, w, h))
        pygame.draw.rect(cartao, cor, (0, 0, w, h), 2)
        pygame.draw.rect(cartao, cor, (0, 0, 5, h))
        if d["raridade"] in ("Épica", "Lendária", "Secreta"):
            brilho = round(35 + 30 * math.sin(self.tempo * 5))
            luz = tuple(min(255, c + brilho) for c in cor)
            pygame.draw.line(cartao, luz, (8, 3), (w - 8, 3), 2)
            for i in range(3 if d["raridade"] == "Lendária" else 1):
                x = 12 + round((self.tempo * (48 + i * 17)) % (w - 28))
                pygame.draw.rect(cartao, luz, (x, 4, 3, 3))
        img = self.recursos.icone(d["icone"], 64)
        cartao.blit(img, img.get_rect(center=(46, 48)))
        self.recursos.texto(cartao, "CONQUISTA DESBLOQUEADA", (90, 10), cor, w - 100, True)
        self.recursos.texto(cartao, d["nome"], (90, 33), BRANCO, w - 103)
        self.recursos.texto(cartao, d["raridade"], (90, 61), cor, w - 103, True)
        if escala < 1:
            cartao = pygame.transform.scale(
                cartao, (max(1, round(w * escala)), max(1, round(h * escala)))
            )
        margem = max(8, round(18 * escala))
        entrada = min(1.0, self.tempo / 0.32)
        saida = min(1.0, max(0, (self.DURACAO - self.tempo) / 0.4))
        visivel = min(entrada, saida)
        suave = visivel * visivel * (3 - 2 * visivel)
        x = (
            largura
            - cartao.get_width()
            - margem
            + round((1 - suave) * (cartao.get_width() + margem))
        )
        tela.blit(cartao, (x, altura - cartao.get_height() - margem))


class TelaConquistas:
    ALTURA_ITEM = 105
    VELOCIDADE = 430

    def __init__(self, servico=None):
        self.servico = servico or obter_conquistas()
        self.recursos = Recursos()
        self.jogos = ["Todos", "City Escape", "Snake", "Flappy Bird", "Geral"]
        self.raridades = ["Todas"] + list(RARIDADES)
        self.jogo = self.raridade = 0
        self.rolagem = 0.0
        self.teclas = set()
        self.lista = pygame.Rect(40, 152, 920, 424)
        self.trilho = pygame.Rect(969, 152, 8, 424)
        self.arrastando = False
        self.fundo = pygame.image.load(str(RAIZ / "assets/menu/menu_conquistas.png")).convert()
        self.fundo = pygame.transform.scale(self.fundo, (1000, 650))
        escuro = pygame.Surface((1000, 650), pygame.SRCALPHA)
        escuro.fill((3, 8, 25, 185))
        self.fundo.blit(escuro, (0, 0))
        self.areas = {
            "jogo": pygame.Rect(40, 100, 300, 38),
            "raridade": pygame.Rect(360, 100, 270, 38),
            "voltar": pygame.Rect(40, 595, 180, 36),
        }

    def filtradas(self):
        return [
            r[0]
            for r in CATALOGO
            if (not self.jogo or r[4] == self.jogos[self.jogo])
            and (not self.raridade or r[3] == self.raridades[self.raridade])
        ]

    def limite(self):
        return max(0, len(self.filtradas()) * self.ALTURA_ITEM - 8 - self.lista.h)

    def rolar(self, delta):
        self.rolagem = max(0.0, min(self.limite(), self.rolagem + delta))

    def atualizar(self, dt):
        direcao = int(pygame.K_DOWN in self.teclas) - int(pygame.K_UP in self.teclas)
        self.rolar(direcao * self.VELOCIDADE * max(0, dt))

    def posicionar_barra(self, y):
        proporcao = max(0, min(1, (y - self.trilho.top) / self.trilho.h))
        self.rolagem = proporcao * self.limite()

    def evento(self, evento):
        if evento.type == pygame.WINDOWFOCUSLOST:
            self.teclas.clear()
            self.arrastando = False
        if evento.type == pygame.KEYUP:
            self.teclas.discard(evento.key)
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self.teclas.clear()
                self.arrastando = False
                return "voltar"
            if evento.key in (pygame.K_UP, pygame.K_DOWN):
                if evento.key not in self.teclas:
                    self.rolar(
                        self.ALTURA_ITEM if evento.key == pygame.K_DOWN else -self.ALTURA_ITEM
                    )
                self.teclas.add(evento.key)
            elif evento.key in (pygame.K_LEFT, pygame.K_PAGEUP):
                self.rolar(-self.lista.h)
            elif evento.key in (pygame.K_RIGHT, pygame.K_PAGEDOWN):
                self.rolar(self.lista.h)
            elif evento.key == pygame.K_HOME:
                self.rolagem = 0
            elif evento.key == pygame.K_END:
                self.rolagem = self.limite()
        if evento.type == pygame.MOUSEWHEEL:
            self.rolar(-evento.y * 76)
        if evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            self.arrastando = False
        if evento.type == pygame.MOUSEMOTION and self.arrastando:
            self.posicionar_barra(evento.pos[1])
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.trilho.inflate(12, 0).collidepoint(evento.pos):
                self.arrastando = True
                self.posicionar_barra(evento.pos[1])
            for nome, rect in self.areas.items():
                if rect.collidepoint(evento.pos):
                    if nome == "voltar":
                        self.teclas.clear()
                        return "voltar"
                    if nome == "jogo":
                        self.jogo = (self.jogo + 1) % len(self.jogos)
                    elif nome == "raridade":
                        self.raridade = (self.raridade + 1) % len(self.raridades)
                    self.rolagem = 0
                    self.teclas.clear()
                    break
        self.rolar(0)

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        r = self.recursos
        r.titulo(tela, "CONQUISTAS", (260, 44), 4)
        n, total = self.servico.quantidade, len(DEFINICOES)
        r.titulo(tela, f"{n}/{total} // {round(n * 100 / total)}%", (804, 44), 2, (255, 215, 103))
        pygame.draw.rect(tela, (29, 40, 67), (40, 76, 920, 5))
        pygame.draw.rect(tela, AZUL, (40, 76, round(920 * n / total), 5))
        labels = {
            "jogo": "Jogo: " + self.jogos[self.jogo],
            "raridade": "Raridade: " + self.raridades[self.raridade],
            "voltar": "ESC: VOLTAR",
        }
        for nome, rect in self.areas.items():
            pygame.draw.rect(tela, (16, 32, 58), rect)
            pygame.draw.rect(tela, (65, 116, 166), rect, 1)
            r.texto(tela, labels[nome], (rect.x + 12, rect.y + 9), maximo=rect.w - 24)
        ids = self.filtradas()
        self.rolar(0)
        primeiro = int(self.rolagem // self.ALTURA_ITEM)
        fim = min(len(ids), primeiro + math.ceil(self.lista.h / self.ALTURA_ITEM) + 1)
        clip = tela.get_clip()
        tela.set_clip(self.lista.clip(clip))
        try:
            if not ids:
                r.titulo(tela, "NENHUMA CONQUISTA NESTE FILTRO", self.lista.center, 2)
            for k in range(primeiro, fim):
                d = self.servico.estado(ids[k])
                y = self.lista.y + k * self.ALTURA_ITEM - round(self.rolagem)
                rect = pygame.Rect(40, y, 920, 97)
                pygame.draw.rect(tela, (11, 22, 43), rect)
                cor = RARIDADES[d["raridade"]]
                pygame.draw.rect(tela, cor if d["desbloqueada"] else (44, 54, 75), rect, 1)
                icone = r.icone(d["icone"], 70, not d["desbloqueada"])
                tela.blit(icone, icone.get_rect(center=(90, y + 48)))
                r.texto(
                    tela,
                    d["nome"],
                    (145, y + 10),
                    BRANCO if d["desbloqueada"] else (133, 146, 169),
                    570,
                )
                r.texto(tela, d["raridade"], (800, y + 10), cor, 140, True)
                r.texto(tela, d["descricao"], (145, y + 38), (156, 179, 206), 790, True)
                data = d["obtida_em"]
                if data:
                    try:
                        data = datetime.fromisoformat(data).strftime("%d/%m/%Y %H:%M")
                    except (ValueError, TypeError):
                        data = "data preservada"
                r.texto(
                    tela,
                    "Obtida em " + data if data else "BLOQUEADA",
                    (145, y + 67),
                    cor if data else (85, 101, 130),
                    780,
                    True,
                )
        finally:
            tela.set_clip(clip)
        pygame.draw.rect(tela, (27, 42, 65), self.trilho)
        total_altura = max(self.lista.h, len(ids) * self.ALTURA_ITEM - 8)
        altura = max(24, round(self.trilho.h * self.lista.h / total_altura))
        y = self.trilho.y + round((self.trilho.h - altura) * self.rolagem / max(1, self.limite()))
        pygame.draw.rect(tela, AZUL, (self.trilho.x, y, self.trilho.w, altura))
        r.texto(
            tela,
            "SETAS / RODA DO MOUSE: ROLAR   HOME / END: INICIO / FIM",
            (270, 605),
            maximo=680,
            pequeno=True,
        )
