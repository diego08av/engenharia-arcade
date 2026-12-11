"""Dados autorais da campanha: geometria, colecionaveis e mecanismos por periodo."""

from dataclasses import dataclass
from functools import cached_property


@dataclass(frozen=True)
class Fase:
    numero: int
    nome: str
    fundo: int
    cor: tuple
    largura: int
    plataformas: tuple
    controles: tuple
    especiais: tuple
    checkpoints: tuple
    dica: str
    mecanicas: tuple = ()

    @cached_property
    def moedas(self):
        # Seis trilhas de cinco moedas, entre trechos baixos e rotas de exploracao.
        trechos = (
            (220, 510),
            (700, 410),
            (1180, 510),
            (1670, 410),
            (2220, 510),
            (self.largura - 580, 410),
        )
        if self.numero == 8:
            trechos = trechos[:4] + ((2360, 250),) + trechos[5:]
        return tuple(
            (f"m{i * 5 + n:02d}", x + n * 38, y)
            for i, (x, y) in enumerate(trechos)
            for n in range(5)
        )


FASES = {
    1: Fase(
        1,
        "O CALOURO",
        1,
        (104, 235, 165),
        3000,
        (
            (680, 450, 170, 24),
            (820, 340, 150, 24),
            (940, 235, 160, 24),
            (1120, 450, 150, 24),
            (1320, 345, 180, 24),
            (1630, 435, 190, 24),
            (2180, 450, 150, 24),
            (2310, 340, 150, 24),
            (2440, 230, 180, 24),
        ),
        (("a", 520, 538, "botao"), ("b", 1380, 333, "botao")),
        (("e1", 990, 207), ("e2", 1700, 405), ("e3", 2510, 202)),
        (80, 1040, 2040),
        "PISE NOS DOIS BOTOES. A SETA VERDE MOSTRA O PORTAO.",
    ),
    2: Fase(
        2,
        "OFICINA MECANICA",
        4,
        (255, 183, 88),
        3400,
        (
            (400, 450, 140, 24),
            (560, 345, 130, 24),
            (720, 240, 140, 24),
            (1660, 450, 130, 24),
            (1800, 355, 130, 24),
            (1880, 270, 180, 24),
            (2340, 450, 150, 24),
            (2510, 345, 150, 24),
            (2660, 240, 170, 24),
        ),
        (("motor", 1940, 246, "alavanca"),),
        (("e1", 780, 212), ("e2", 2010, 242), ("e3", 2740, 212)),
        (80, 950, 2180),
        "EMPURRE AS DUAS CAIXAS ATE AS MARCAS. E: ALAVANCA. R: RECOMPOR.",
        ("caixas", "esteiras", "moveis"),
    ),
    3: Fase(
        3,
        "CIRCUITOS E ENERGIA",
        3,
        (97, 214, 255),
        3600,
        (
            (700, 450, 140, 24),
            (870, 340, 140, 24),
            (980, 230, 140, 24),
            (1360, 450, 150, 24),
            (1560, 340, 170, 24),
            (1810, 255, 150, 24),
            (2720, 450, 150, 24),
            (2850, 345, 150, 24),
            (3000, 240, 180, 24),
        ),
        (
            ("1", 670, 510, "interruptor"),
            ("2", 1630, 313, "interruptor"),
            ("3", 2470, 510, "interruptor"),
        ),
        (("e1", 1040, 202), ("e2", 1880, 227), ("e3", 3070, 212)),
        (80, 1250, 2610),
        "CIRCUITO PRINCIPAL: 1 > 2 > 3. E: ACIONAR. SALA EXTRA: 1 > 3 > 2.",
        ("circuito", "laser"),
    ),
    4: Fase(
        4,
        "TERMODINAMICA",
        6,
        (168, 225, 255),
        3500,
        (
            (490, 450, 170, 24),
            (680, 340, 150, 24),
            (870, 230, 150, 24),
            (1330, 450, 150, 24),
            (1510, 340, 150, 24),
            (1700, 235, 150, 24),
            (2290, 450, 150, 24),
            (2480, 340, 140, 24),
            (2660, 230, 150, 24),
        ),
        (("1", 560, 423, "valvula"), ("2", 1550, 313, "valvula"), ("3", 2550, 313, "valvula")),
        (("e1", 940, 202), ("e2", 1770, 207), ("e3", 2730, 202)),
        (80, 1170, 2160),
        "REGULE TRES VALVULAS PARA DESCONGELAR A MAQUINA. GELO DESLIZA.",
        ("gelo", "frageis", "vapor"),
    ),
    5: Fase(
        5,
        "RESISTENCIA DOS MATERIAIS",
        2,
        (192, 152, 255),
        3800,
        (
            (480, 450, 150, 24),
            (670, 340, 150, 24),
            (860, 230, 150, 24),
            (1430, 450, 170, 24),
            (1660, 340, 170, 24),
            (1900, 230, 170, 24),
            (2610, 450, 150, 24),
            (2800, 340, 150, 24),
            (2990, 230, 160, 24),
        ),
        (("contrapeso", 1290, 510, "alavanca"), ("rota", 2020, 510, "alavanca")),
        (("e1", 930, 202), ("e2", 1970, 202), ("e3", 3060, 202)),
        (80, 1170, 2450),
        "ATIVE O CONTRAPESO. LEVE O CARRINHO PELA ROTA REFORCADA ATE O ELEVADOR.",
        ("carrinho", "frageis"),
    ),
    6: Fase(
        6,
        "MECANICA DOS FLUIDOS",
        7,
        (90, 237, 216),
        3700,
        (
            (490, 450, 150, 24),
            (680, 340, 150, 24),
            (870, 230, 150, 24),
            (1430, 450, 170, 24),
            (1640, 340, 170, 24),
            (1850, 230, 170, 24),
            (2530, 450, 150, 24),
            (2720, 340, 150, 24),
            (2910, 230, 170, 24),
        ),
        (
            ("entrada", 600, 510, "valvula"),
            ("pressao", 1720, 313, "valvula"),
            ("saida", 2810, 510, "valvula"),
        ),
        (("e1", 940, 202), ("e2", 1920, 202), ("e3", 2980, 202)),
        (80, 1260, 2400),
        "E: VALVULAS. ABRA ENTRADA, REGULE PRESSAO E DRENE A SAIDA. SEGURE PULO PARA NADAR.",
        ("agua", "correntes"),
    ),
    7: Fase(
        7,
        "AUTOMACAO",
        8,
        (255, 212, 111),
        3900,
        (
            (500, 450, 150, 24),
            (690, 340, 150, 24),
            (880, 230, 150, 24),
            (1500, 450, 170, 24),
            (1720, 340, 170, 24),
            (1940, 230, 170, 24),
            (2700, 450, 150, 24),
            (2890, 340, 150, 24),
            (3080, 230, 170, 24),
        ),
        (("programa", 1680, 510, "painel"),),
        (("e1", 950, 202), ("e2", 2010, 202), ("e3", 3150, 202)),
        (80, 1320, 2540),
        "E: PROGRAMAR. ORGANIZE MOVER > ESPERAR > ATIVAR. ENTER: EXECUTAR.",
        ("programa", "esteiras", "laser", "moveis"),
    ),
    8: Fase(
        8,
        "AERODINAMICA",
        9,
        (186, 166, 255),
        4200,
        (
            (500, 450, 150, 24),
            (690, 340, 150, 24),
            (880, 230, 150, 24),
            (1450, 450, 160, 24),
            (1650, 340, 160, 24),
            (1850, 230, 160, 24),
            (2870, 450, 160, 24),
            (3070, 340, 160, 24),
            (3270, 230, 170, 24),
        ),
        (("1", 600, 510, "turbina"), ("2", 1720, 313, "turbina"), ("3", 2010, 510, "turbina")),
        (("e1", 950, 202), ("e2", 1920, 202), ("e3", 3340, 202)),
        (80, 1320, 2780),
        "OBSERVE AS SETAS NOS DUTOS. E: GIRAR TURBINAS // SEGURE PULO NO AR PARA PLANAR.",
        ("vento", "planar", "abismo"),
    ),
    9: Fase(
        9,
        "PROJETO FINAL",
        9,
        (255, 172, 134),
        4600,
        (
            (500, 450, 150, 24),
            (690, 340, 150, 24),
            (880, 230, 150, 24),
            (1510, 450, 160, 24),
            (1720, 340, 160, 24),
            (1930, 230, 160, 24),
            (3060, 450, 160, 24),
            (3260, 340, 160, 24),
            (3460, 230, 170, 24),
            (2300, 450, 140, 24),
            (2480, 340, 140, 24),
            (2650, 230, 170, 24),
        ),
        (
            ("circuito", 620, 510, "interruptor"),
            ("bomba", 1790, 313, "valvula"),
            ("plataforma", 2720, 203, "alavanca"),
            ("ventilacao", 3330, 313, "turbina"),
            ("seguranca", 4010, 510, "alavanca"),
        ),
        (("e1", 950, 202), ("e2", 2000, 202), ("e3", 3530, 202)),
        (80, 1370, 2900),
        "PREPARE O LANCAMENTO: CIRCUITO > BOMBA > PLATAFORMA > VENTILACAO > SEGURANCA.",
        ("integracao", "moveis", "laser", "esteiras"),
    ),
    10: Fase(
        10,
        "O TCC",
        10,
        (106, 224, 255),
        6000,
        (
            (500, 450, 150, 24),
            (690, 340, 150, 24),
            (880, 230, 150, 24),
            (1550, 450, 160, 24),
            (1760, 340, 160, 24),
            (1970, 230, 160, 24),
            (2800, 450, 170, 24),
            (3010, 340, 170, 24),
            (3220, 230, 170, 24),
            (4500, 420, 150, 24),
            (4900, 350, 150, 24),
            (4710, 390, 130, 24),
        ),
        (
            ("energia", 1610, 423, "interruptor"),
            ("hidraulica", 2860, 423, "valvula"),
            ("mecanismo", 3300, 203, "alavanca"),
            ("nucleo", 4750, 510, "interruptor"),
            ("redirecionar", 4950, 323, "interruptor"),
            ("desativar", 5350, 510, "alavanca"),
        ),
        (("e1", 950, 202), ("e2", 2040, 202), ("e3", 3290, 202)),
        (80, 1450, 2710, 4330),
        "TRES SECOES, TRES ETAPAS DO CHEFE. USE OS MECANISMOS QUANDO O NUCLEO ESTIVER EXPOSTO.",
        ("boss", "integracao", "gelo", "vento", "esteiras", "frageis", "laser", "moveis"),
    ),
}
