"""PNG artistico da campanha: carregamento unico e escalas em cache."""

from functools import lru_cache

import pygame

from games.city_visual import ASSETS

PASTA = ASSETS / "campanha_arte_v2"


class ArteCampanha:
    def __init__(self):
        self.originais = {
            p.stem: pygame.image.load(str(p)).convert_alpha() for p in sorted(PASTA.glob("*.png"))
        }
        if not self.originais:
            raise FileNotFoundError(f"Recursos da campanha ausentes: {PASTA}")

    @lru_cache(maxsize=400)
    def imagem(self, nome, tamanho):
        return pygame.transform.scale(self.originais[nome], tamanho)

    def desenhar(self, tela, nome, rect):
        if nome.startswith(("painel_", "botao_")) and nome not in ("botao_mapa", "botao_proximo"):
            tela.blit(self.painel(nome, rect.size), rect)
        else:
            tela.blit(self.imagem(nome, rect.size), rect)

    @lru_cache(maxsize=160)
    def painel(self, nome, tamanho):
        """Tres faixas preservam os parafusos e a espessura das bordas."""
        origem = self.originais[nome]
        w, h = tamanho
        natural = max(3, round(origem.get_width() * h / origem.get_height()))
        base = self.imagem(nome, (natural, h))
        margem = min(natural // 3, w // 3)
        img = pygame.Surface(tamanho, pygame.SRCALPHA)
        img.blit(base, (0, 0), pygame.Rect(0, 0, margem, h))
        img.blit(base, (w - margem, 0), pygame.Rect(natural - margem, 0, margem, h))
        meio = base.subsurface(pygame.Rect(margem, 0, max(1, natural - 2 * margem), h))
        img.blit(pygame.transform.scale(meio, (max(1, w - 2 * margem), h)), (margem, 0))
        return img

    @lru_cache(maxsize=256)
    def faixa(self, nome, tamanho, quadro=0, inverter=False):
        """Repete sprites sem deformar roletes, cristais e circuitos."""
        largura, altura = tamanho
        img = pygame.Surface(tamanho, pygame.SRCALPHA)
        tile = self.imagem(
            f"{nome}_{quadro}" if nome in ("esteira", "lava", "agua") else nome,
            (max(48, altura * 4), altura),
        )
        if inverter:
            tile = pygame.transform.flip(tile, True, False)
        for x in range(0, largura, tile.get_width()):
            img.blit(tile, (x, 0))
        return img

    def aquecer(self):
        # Dimensoes usadas pelos mecanismos mesmo fora da camera inicial.
        for nome, tamanho in {
            "alavanca": (38, 46),
            "valvula": (38, 42),
            "placa": (50, 14),
            "interruptor": (36, 38),
            "turbina": (42, 42),
            "terminal": (48, 54),
            "checkpoint": (36, 74),
            "portal": (66, 128),
            "chave": (22, 22),
            "moeda": (22, 22),
            "engrenagem": (32, 32),
            "respingo": (40, 30),
            "caminho": (80, 14),
            "decoracao": (48, 48),
            "chip": (16, 16),
            "progresso": (156, 18),
            "banner": (800, 155),
        }.items():
            self.imagem(nome, tamanho)
        for n in range(4):
            self.imagem(f"nucleo_{n}", (180, 220))
            self.imagem(f"moeda_{n}", (22, 22))
            self.imagem(f"engrenagem_{n}", (32, 32))
            self.faixa("lava", (1000, 42), n)
            for h in (80, 185):
                self.imagem(f"agua_{n}", (128, h))
