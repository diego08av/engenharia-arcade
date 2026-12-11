"""Feedback de recordes compartilhado, sem alterar persistencia ou simulacao."""

import pygame

from games.audio import RAIZ
from games.snake_visual import FontePixel


class Recorde:
    DURACAO = 2.8

    def __init__(self):
        self.fonte = FontePixel()
        imagem = pygame.image.load(str(RAIZ / "assets/interface/novo_recorde.png")).convert_alpha()
        self.banner = pygame.transform.scale(imagem, (440, 116))
        self.banner_compacto = pygame.transform.scale(imagem, (340, 90))
        self.iniciar(0)

    def iniciar(self, recorde):
        self.anterior = max(0, recorde)
        self.quebrado = False
        self.finalizado = False
        self.tempo = 0.0
        self.pontos = 0

    def atualizar(self, pontos, estado, dt, audio):
        if estado not in ("JOGANDO", "TRANSICAO", "TRANSFORMACAO", "DANO", "GAMEOVER", "VITORIA"):
            return
        self.tempo = max(0, self.tempo - max(0, dt))
        self.pontos = pontos
        if pontos > self.anterior and not self.quebrado:
            self.quebrado = True
            self.tempo = self.DURACAO
            audio.tocar("recorde_plim")
        if estado in ("GAMEOVER", "VITORIA") and self.quebrado and not self.finalizado:
            self.finalizado = True
            self.tempo = 0
            audio.tocar("recorde_final")

    def desenhar(self, tela, estado, compacto=False):
        if self.finalizado and estado in ("GAMEOVER", "VITORIA"):
            # Acima dos titulos e botoes das tres telas de resultado.
            banner = self.banner_compacto if compacto else self.banner
            rect = banner.get_rect(midtop=(tela.get_width() // 2, 8))
            tela.blit(banner, rect)
            return
        if self.tempo <= 0 or estado not in ("JOGANDO", "TRANSICAO", "TRANSFORMACAO"):
            return
        largura = min(290, tela.get_width() - 20)
        rect = pygame.Rect(tela.get_width() - largura - 16, 106, largura, 54)
        pygame.draw.rect(tela, (9, 20, 42), rect)
        pygame.draw.rect(tela, (255, 211, 100), rect, 2)
        img = self.fonte.render("NOVO RECORDE!", 2, (255, 226, 145))
        tela.blit(img, img.get_rect(center=rect.center))
