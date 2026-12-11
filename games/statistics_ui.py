"""Painel somente de leitura: usa os recordes reais, sem regravar progresso."""

import pygame

from games.achievements import DEFINICOES
from games.snake_visual import FontePixel


def numero(valor):
    try:
        return max(0, int(valor))
    except (TypeError, ValueError, OverflowError):
        return 0


def quantidade(valor):
    return len(set(v for v in valor if isinstance(v, str))) if isinstance(valor, list) else 0


def coletar_estatisticas(conquistas):
    from games import city_model, flappy, snake

    f, s, c = flappy.carregar_dados(), snake.carregar_dados(), city_model.carregar_dados()
    stats = conquistas.stats
    total = len(DEFINICOES)
    periodo = numero(c.get("aventura_periodo"))
    # As moedas de City Escape ja incluem a aventura. Nunca somar duas vezes.
    resumo = {
        "moedas": sum(numero(d.get("moedas")) for d in (f, s, c)),
        "conquistas": conquistas.quantidade,
        "total": total,
    }
    from games.session_stats import contadores

    grupos = [
        contadores(conquistas, k) for k in ("flappy", "snake", "city_corrida", "city_aventura")
    ]

    def comuns(grupo, dados, unidade, abates=False):
        return (
            ("RECORDE", f"{max(numero(dados.get('recorde')), grupo['recorde'])} {unidade}"),
            ("PARTIDAS REGISTRADAS", str(grupo["partidas"])),
            ("MORTES", str(grupo["mortes"])),
            ("ABATES", str(grupo["abates"]) if abates else "NAO SE APLICA"),
            ("MOEDAS GANHAS", str(grupo["moedas_ganhas"])),
        )

    aventura = dict(c, recorde=c.get("aventura_recorde", 0))
    cartoes = (
        (
            "FLAPPY BIRD",
            (255, 211, 110),
            comuns(grupos[0], f, "CANOS")
            + (
                ("SALDO DE MOEDAS", str(numero(f.get("moedas")))),
                ("SKINS LIBERADAS", str(quantidade(f.get("desbloqueados")))),
                ("SKINS USADAS", str(quantidade(stats.get("skins_usadas")))),
            ),
        ),
        (
            "SNAKE",
            (101, 242, 178),
            comuns(grupos[1], s, "PONTOS")
            + (
                ("SALDO DE MOEDAS", str(numero(s.get("moedas")))),
                ("SKINS USADAS", f"{quantidade(stats.get('snake_skins_usadas'))} / 9"),
                ("META FINAL", "45 PONTOS"),
            ),
        ),
        (
            "CITY ESCAPE // CORRIDA",
            (255, 128, 170),
            comuns(grupos[2], c, "PONTOS", True)
            + (
                ("MELHOR TEMPO", f"{numero(c.get('tempo_recorde'))} SEGUNDOS"),
                ("MAIOR DISTANCIA", f"{numero(c.get('distancia_recorde'))} METROS"),
                ("SALDO CITY + AVENTURA", str(numero(c.get("moedas")))),
            ),
        ),
        (
            "CITY ESCAPE // DIPLOMA",
            (162, 160, 255),
            comuns(grupos[3], aventura, "PONTOS", True)
            + (
                ("MELHOR PERIODO", f"{min(10, periodo)} / 10" if periodo else "SEM REGISTRO"),
                (
                    "FORMATURAS",
                    str(max(grupos[3]["vitorias"], numero(stats.get("aventura_vitorias")))),
                ),
                (
                    "CONQUISTA FORMADO",
                    "OBTIDA" if "city_diploma" in conquistas.obtidas else "CONCLUA O PERIODO 10",
                ),
            ),
        ),
    )
    return resumo, cartoes


class TelaEstatisticas:
    VOLTAR = pygame.Rect(380, 582, 240, 44)

    def __init__(self, conquistas):
        self.servico = conquistas
        self.fonte = FontePixel()
        self.fonte_dados = pygame.font.SysFont("consolas", 14)
        self.base = pygame.Surface((1000, 650))
        self.base.fill((5, 10, 26))
        for x in range(0, 1000, 25):
            for y in range(0, 650, 25):
                self.base.set_at((x, y), (22, 40, 68))
        for x, y in ((35, 30), (940, 45), (46, 570), (930, 580)):
            pygame.draw.rect(self.base, (34, 72, 108), (x, y, 25, 25), 2)
        self.painel = None

    def texto(self, tela, msg, centro, escala=1, cor=(226, 240, 255)):
        img = self.fonte.render(str(msg), escala, cor)
        tela.blit(img, img.get_rect(center=centro))

    def atualizar_dados(self):
        resumo, cartoes = coletar_estatisticas(self.servico)
        self.painel = self.base.copy()
        self.texto(self.painel, "ESTATISTICAS", (500, 40), 4, (100, 224, 255))
        self.texto(
            self.painel,
            f"CONQUISTAS {resumo['conquistas']}/{resumo['total']} // SALDO TOTAL {resumo['moedas']} MOEDAS",
            (500, 85),
            2,
        )
        for i, (titulo, cor, linhas) in enumerate(cartoes):
            rect = pygame.Rect(45 + (i % 2) * 465, 112 + (i // 2) * 224, 445, 210)
            pygame.draw.rect(self.painel, (10, 22, 43), rect)
            pygame.draw.rect(self.painel, cor, rect, 2)
            pygame.draw.line(
                self.painel, cor, (rect.x + 12, rect.y + 39), (rect.right - 12, rect.y + 39)
            )
            self.texto(self.painel, titulo, (rect.centerx, rect.y + 22), 2, cor)
            for n, (label, valor) in enumerate(linhas):
                y = rect.y + 58 + n * 19
                img = self.fonte_dados.render(label, False, (148, 171, 204))
                self.painel.blit(img, (rect.x + 14, y - 7))
                img = self.fonte_dados.render(valor, False, (235, 244, 255))
                self.painel.blit(img, (rect.right - 14 - img.get_width(), y - 7))
        self.texto(
            self.painel,
            "HISTORICO DISPONIVEL NOS SAVES. NOVAS CONTAGENS NAO RECONSTROEM PARTIDAS ANTIGAS.",
            (500, 552),
            1,
            (143, 169, 202),
        )

    def evento(self, evento):
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
            return "voltar"
        if (
            evento.type == pygame.MOUSEBUTTONDOWN
            and evento.button == 1
            and self.VOLTAR.collidepoint(evento.pos)
        ):
            return "voltar"

    def desenhar(self, tela):
        if self.painel is None:
            self.atualizar_dados()
        tela.blit(self.painel, (0, 0))
        pygame.draw.rect(
            tela,
            (20, 48, 78) if self.VOLTAR.collidepoint(pygame.mouse.get_pos()) else (10, 26, 48),
            self.VOLTAR,
        )
        pygame.draw.rect(tela, (100, 224, 255), self.VOLTAR, 2)
        self.texto(tela, "VOLTAR // ESC", self.VOLTAR.center, 2, (100, 224, 255))
