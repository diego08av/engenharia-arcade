"""Identidade e progressao das dez etapas de Rumo ao Diploma."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Periodo:
    nome: str
    dica: str
    cor: tuple
    passo: int
    elevacao: int
    largura: int
    robos: int
    mecanicas: tuple


PERIODOS = (
    Periodo(
        "JARDINS DO CAMPUS",
        "APRENDA A EXPLORAR E SALTAR SOBRE OS ROBOS.",
        (87, 224, 255),
        700,
        100,
        170,
        42,
        (),
    ),
    Periodo(
        "LABORATORIO DE FISICA",
        "BATA POR BAIXO DOS BLOCOS PARA GANHAR MOEDAS.",
        (179, 137, 255),
        680,
        110,
        160,
        49,
        ("blocos",),
    ),
    Periodo(
        "OFICINA HOLOGRAFICA",
        "PLATAFORMAS MOVEIS CARREGAM VOCE. OBSERVE O CICLO.",
        (89, 246, 223),
        670,
        115,
        150,
        56,
        ("blocos", "moveis"),
    ),
    Periodo(
        "FORJA MECANICA",
        "MOLAS LARANJAS DAO UM SALTO EXTRA ALTO.",
        (255, 178, 88),
        660,
        120,
        145,
        63,
        ("blocos", "moveis", "molas"),
    ),
    Periodo(
        "VALE TERMICO",
        "LASER VERMELHO: PULE. A LUZ PISCA ANTES DE ATIVAR.",
        (255, 99, 131),
        650,
        125,
        140,
        70,
        ("blocos", "molas", "laser"),
    ),
    Periodo(
        "CAMARA DOS MATERIAIS",
        "PLATAFORMAS FRAGEIS CEDEM AO PISAR. NAO PARE.",
        (154, 210, 255),
        645,
        130,
        135,
        77,
        ("blocos", "moveis", "laser", "frageis"),
    ),
    Periodo(
        "ESTACAO HIDRAULICA",
        "ESTEIRAS EMPURRAM. COMPENSE COM A DIRECAO OPOSTA.",
        (88, 239, 208),
        640,
        130,
        135,
        84,
        ("blocos", "molas", "laser", "esteiras"),
    ),
    Periodo(
        "DOCAS ORBITAIS",
        "ESCUDOS CIANOS ABSORVEM UM IMPACTO.",
        (255, 213, 111),
        635,
        135,
        130,
        91,
        ("blocos", "moveis", "laser", "esteiras", "escudos"),
    ),
    Periodo(
        "CAMPO DE ESTAGIO",
        "VENTO ALTERNA A CADA TRECHO. AJUSTE OS SALTOS.",
        (195, 148, 255),
        630,
        140,
        125,
        98,
        ("blocos", "moveis", "molas", "laser", "frageis", "vento", "escudos"),
    ),
    Periodo(
        "OBSERVATORIO DO TCC",
        "COMBINE TUDO E ALCANCE A BANDEIRA DO DIPLOMA.",
        (106, 224, 255),
        625,
        145,
        125,
        105,
        ("blocos", "moveis", "molas", "laser", "frageis", "esteiras", "vento", "escudos"),
    ),
)
