"""Creditos do arcade: uma tela atualizada pelo loop principal, sem loop proprio."""

import random

import pygame

from games.snake_visual import FontePixel

VELOCIDADE = 40.0
AZUL = (91, 219, 255)
BRANCO = (237, 246, 255)
# Texto, estilo, espaco depois da linha. Nomes e acentos preservados.
CONTEUDO = (
    ("ENGENHARIA ARCADE", "titulo", 22),
    ("PROJETO ACADÊMICO", "secao", 52),
    ("UNIVERSIDADE FEDERAL DE SERGIPE", "secao", 14),
    ("Curso de Engenharia Mecânica", "corpo", 48),
    ("DISCIPLINA", "secao", 14),
    ("Programação para Engenharia Mecânica", "corpo", 48),
    ("PROFESSOR RESPONSÁVEL", "secao", 14),
    ("Prof. Dr. Wilson Luciano de Souza", "corpo", 48),
    ("DESENVOLVIDO POR", "secao", 18),
    ("Diego Araujo Vasconcelos", "corpo", 16),
    ("Luan Felipe Santos Andrade", "corpo", 16),
    ("Mariah Sampaio Moraes", "corpo", 48),
    ("TECNOLOGIAS UTILIZADAS", "secao", 18),
    ("Python", "corpo", 14),
    ("Pygame", "corpo", 48),
    ("MINIJOGOS", "secao", 18),
    ("Snake", "corpo", 14),
    ("Flappy Bird", "corpo", 14),
    ("City Escape", "corpo", 48),
    ("AGRADECIMENTOS", "secao", 18),
    ("Universidade Federal de Sergipe", "corpo", 16),
    ("Prof. Dr. Wilson Luciano de Souza", "corpo", 60),
    ("OBRIGADO POR JOGAR!", "secao", 30),
    ("ENGENHARIA ARCADE", "titulo", 0),
)


class TelaCreditos:
    def __init__(self, tamanho=(1000, 650)):
        self.largura, self.altura = tamanho
        self.fonte_pixel = FontePixel()
        self.largura_texto = self.largura - 100
        self.linhas = []
        y = 0
        for texto, estilo, espaco in CONTEUDO:
            if estilo == "corpo":
                # Rasterizacao sem antialias, ampliada em pixels, mantendo minusculas.
                fonte = pygame.font.SysFont("consolas", 12)
                img = fonte.render(texto, False, BRANCO)
                img = pygame.transform.scale(img, (img.get_width() * 2, img.get_height() * 2))
            else:
                img = self.fonte_pixel.render(
                    texto, 4 if estilo == "titulo" else 2, AZUL if estilo == "titulo" else BRANCO
                )
            if img.get_width() > self.largura_texto:
                fator = self.largura_texto / img.get_width()
                img = pygame.transform.scale(
                    img, (self.largura_texto, max(1, round(img.get_height() * fator)))
                )
            rect = img.get_rect(midtop=(self.largura_texto // 2, y))
            self.linhas.append((texto, img, rect))
            y = rect.bottom + espaco
        self.altura_conteudo = y
        self.conteudo = pygame.Surface((self.largura_texto, y), pygame.SRCALPHA)
        for _, img, rect in self.linhas:
            self.conteudo.blit(img, rect)
        self.fundo = self._criar_fundo()
        self.dica = self.fonte_pixel.render("ESC: MENU", 1, AZUL)
        self.reiniciar()

    def _criar_fundo(self):
        """Cenario discreto e deterministico, preparado uma unica vez."""
        fundo = pygame.Surface((self.largura, self.altura))
        fundo.fill((5, 10, 27))
        rng = random.Random(88)
        for _ in range(65):
            x, y = rng.randrange(self.largura), rng.randrange(self.altura)
            pygame.draw.rect(
                fundo, rng.choice(((20, 36, 65), (29, 45, 80))), (x // 3 * 3, y // 3 * 3, 2, 2)
            )
        # Circuitos nas margens; centro livre para os nomes.
        for lado in (0, 1):
            x = 18 if lado == 0 else self.largura - 19
            cor = (25, 72, 111)
            pygame.draw.lines(
                fundo,
                cor,
                False,
                [
                    (x, 100),
                    (x, 230),
                    (x + (18 if lado == 0 else -18), 248),
                    (x + (18 if lado == 0 else -18), self.altura - 100),
                ],
                2,
            )
            for y in (100, 230, self.altura - 100):
                pygame.draw.rect(fundo, AZUL, (x - 2, y - 2, 5, 5), 1)
        return fundo

    def reiniciar(self):
        self.posicao_y = float(self.altura)

    def atualizar(self, dt):
        self.posicao_y -= VELOCIDADE * max(0.0, dt)
        if self.posicao_y + self.altura_conteudo <= 0:
            # Preserva o excedente de tempo, inclusive em frames muito longos.
            excedente = -self.posicao_y - self.altura_conteudo
            periodo = self.altura + self.altura_conteudo
            self.posicao_y = self.altura - excedente % periodo

    def desenhar(self, tela):
        tela.blit(self.fundo, (0, 0))
        tela.blit(self.conteudo, ((self.largura - self.largura_texto) // 2, round(self.posicao_y)))
        tela.blit(self.dica, (24, 22))


def desenhar_botao(tela, rect, mouse, fonte):
    """Botao de canto com borda neon e cantos em pixels, como o menu do arcade."""
    sombra = rect.move(3, 4)
    pygame.draw.rect(tela, (3, 7, 19), sombra)
    cor = (23, 65, 105) if rect.collidepoint(mouse) else (9, 24, 53)
    pontos = [
        (rect.left + 5, rect.top),
        (rect.right - 5, rect.top),
        (rect.right, rect.top + 5),
        (rect.right, rect.bottom - 5),
        (rect.right - 5, rect.bottom),
        (rect.left + 5, rect.bottom),
        (rect.left, rect.bottom - 5),
        (rect.left, rect.top + 5),
    ]
    pygame.draw.polygon(tela, cor, pontos)
    pygame.draw.polygon(tela, AZUL, pontos, 2)
    img = fonte.render("CRÉDITOS", 2, BRANCO)
    tela.blit(img, img.get_rect(center=rect.center))
