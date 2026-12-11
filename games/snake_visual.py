"""Apresentacao do Snake: PNGs locais e fonte bitmap, sem fontes do sistema."""

import json
import math
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

import pygame

from games.menu_art import MenusIlustrados, areas_menu
from games.snake_skins import METAS_RARAS, SKINS, disponivel, selecionada

RAIZ = (
    Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
)
ASSETS = RAIZ / "assets" / "snake"
AZUL = (89, 221, 255)
ROXO = (177, 139, 255)
VERMELHO = (255, 89, 124)
BRANCO = (227, 243, 255)
CINZA = (137, 161, 195)
ESCURO = (8, 16, 38)
CORES = (AZUL, ROXO, VERMELHO)
NOMES = ("CEU DE CIRCUITOS", "HORIZONTE VIOLETA", "PROTOCOLO NEON")


def caminho_cobra(jogo):
    """Interpola extremos ao longo da grade, mantendo as curvas ortogonais."""
    atual = jogo["cobra"]
    if "direcao_passo" in jogo and jogo["estado"] in ("JOGANDO", "PAUSADO"):
        # Destino fixado no inicio do passo; a ocupacao da celula muda so no fim.
        t = min(
            1.0,
            max(0.0, (jogo["acumulador"] + jogo.get("tempo_simulacao", 0)) * jogo["velocidade"]),
        )
        dx, dy = jogo["direcao_passo"]
        cabeca = (atual[0][0] + dx * t, atual[0][1] + dy * t)
        alvo = (atual[0][0] + dx, atual[0][1] + dy)
        if alvo == jogo["comida"]:
            return [cabeca] + list(atual)
        a, b = atual[-1], atual[-2]
        cauda = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        return [cabeca] + list(atual[:-1]) + [cauda]
    anterior = jogo.get("cobra_anterior")
    if not anterior or jogo["estado"] not in ("JOGANDO", "PAUSADO"):
        return list(atual)
    t = min(
        1.0, max(0.0, (jogo["acumulador"] + jogo.get("tempo_simulacao", 0)) * jogo["velocidade"])
    )

    def entre(a, b):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    cabeca = entre(anterior[0], atual[0])
    if len(atual) > len(anterior):
        return [cabeca] + anterior
    return [cabeca] + anterior[:-1] + [entre(anterior[-1], atual[-1])]


def amostrar_caminho(pontos, espacamento):
    """Distribui placas pela distancia percorrida, sem saltar ou cortar curvas."""
    saida = [pontos[0]]
    falta = espacamento
    for a, b in zip(pontos, pontos[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        distancia = abs(dx) + abs(dy)
        if distancia <= 1e-9:
            continue
        percorrido = falta
        while percorrido <= distancia + 1e-9:
            t = percorrido / distancia
            saida.append((a[0] + dx * t, a[1] + dy * t))
            percorrido += espacamento
        falta = percorrido - distancia
    if saida[-1] != pontos[-1]:
        saida.append(pontos[-1])
    return saida


class FontePixel:
    def __init__(self):
        self.atlas = pygame.image.load(str(ASSETS / "fonte/pixel_5x7.png")).convert_alpha()
        self.chars = json.loads((ASSETS / "fonte/pixel_5x7.json").read_text(encoding="utf-8"))[
            "caracteres"
        ]

    @lru_cache(maxsize=256)
    def render(self, mensagem, escala=2, cor=BRANCO):
        mensagem = str(mensagem).upper()
        base = pygame.Surface((max(1, len(mensagem) * 6 - 1), 10), pygame.SRCALPHA)
        for i, original in enumerate(mensagem):
            decomposicao = unicodedata.normalize("NFD", original)
            c = decomposicao[0]
            indice = self.chars.index(c if c in self.chars else "?")
            base.blit(self.atlas, (i * 6, 2), (indice * 6, 0, 5, 7))
            acentos = {
                "\u0302": ((1, 1), (2, 0), (3, 1)),
                "\u0303": ((1, 0), (2, 0), (2, 1), (3, 1)),
                "\u0301": ((2, 1), (3, 0)),
                "\u0327": ((2, 9), (3, 9)),
            }
            for acento in decomposicao[1:]:
                for x, y in acentos.get(acento, ()):
                    base.set_at((i * 6 + x, y), (255, 255, 255, 255))
        base.fill((*cor, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return pygame.transform.scale(base, (base.get_width() * escala, 10 * escala))


def viewport(tamanho):
    fator = min(tamanho[0] / 1000, tamanho[1] / 650)
    w, h = max(1, round(1000 * fator)), max(1, round(650 * fator))
    return pygame.Rect((tamanho[0] - w) // 2, (tamanho[1] - h) // 2, w, h)


def mouse_logico(pos, tamanho):
    area = viewport(tamanho)
    if not area.collidepoint(pos):
        return (-100, -100)
    return ((pos[0] - area.x) * 1000 / area.w, (pos[1] - area.y) * 650 / area.h)


def botoes(estado):
    if estado == "JOGANDO":
        return {"pausar": pygame.Rect(928, 15, 48, 34)}
    if estado == "INICIO":
        return areas_menu("snake_inicio")
    if estado == "MAPAS":
        return areas_menu("snake_mapas")
    if estado == "SKINS":
        return areas_menu("snake_skins")
    if estado == "AJUDA":
        return {"voltar": pygame.Rect(360, 525, 280, 48)}
    if estado == "PAUSADO":
        return areas_menu("snake_pausa")
    if estado == "GAMEOVER":
        return areas_menu("snake_morte")
    if estado == "VITORIA":
        return {"reiniciar": pygame.Rect(290, 445, 420, 50), "menu": pygame.Rect(290, 512, 420, 48)}
    return {}


class VisualSnake:
    def __init__(self):
        self.fonte = FontePixel()
        self.menus_ilustrados = MenusIlustrados(
            ("snake_inicio", "snake_pausa", "snake_morte", "snake_skins", "snake_mapas")
        )
        self.fundos = [self.imagem(f"fundos/fase_{i}.png", (1000, 550)) for i in (1, 2, 3)]
        self.telas = {
            nome: self.imagem(f"interface/{nome}.png", (1000, 650))
            for nome in ("inicio", "pausa", "derrota", "vitoria", "transicao")
        }
        self.paineis = {
            nome: self.imagem(f"interface/{nome}.png")
            for nome in ("botao", "botao_hover", "botao_vermelho", "painel")
        }
        self.sprites = {
            p.stem: pygame.image.load(str(p)).convert_alpha()
            for p in sorted((ASSETS / "sprites").glob("*.png"))
        }
        self.previews_transicao = [
            pygame.transform.scale(fundo, (360, 150)) for fundo in self.fundos
        ]
        self.decoracoes = {}
        for nome, tamanho, alpha in (("aviao", 44, 75), ("nuvem", 80, 30)):
            img = self.sprite(nome, tamanho).copy()
            img.set_alpha(alpha)
            self.decoracoes[nome] = img
        self.ultima_fase = 0
        self.cabecas = {}
        self.corpos = {}
        for chave in SKINS:
            self.corpos[chave] = pygame.image.load(
                str(ASSETS / "skins" / ("corpo_" + chave + ".png"))
            ).convert_alpha()
            img = pygame.image.load(str(ASSETS / "skins" / (chave + ".png"))).convert_alpha()
            for direcao, angulo in (((1, 0), 0), ((0, -1), 90), ((-1, 0), 180), ((0, 1), 270)):
                base = pygame.transform.scale(img, (29, 25))
                self.cabecas[(chave, direcao)] = pygame.transform.rotate(base, angulo)

    @staticmethod
    def imagem(nome, tamanho=None):
        img = pygame.image.load(str(ASSETS / nome)).convert_alpha()
        return pygame.transform.scale(img, tamanho) if tamanho else img

    @lru_cache(maxsize=128)
    def sprite(self, nome, tamanho=24, angulo=0):
        img = self.sprites[nome]
        proporcao = min(tamanho / img.get_width(), tamanho / img.get_height())
        img = pygame.transform.scale(
            img,
            (
                max(1, round(img.get_width() * proporcao)),
                max(1, round(img.get_height() * proporcao)),
            ),
        )
        return pygame.transform.rotate(img, angulo) if angulo else img

    def icone(self, tela, nome, centro, tamanho=24, angulo=0):
        img = self.sprite(nome, tamanho, angulo)
        tela.blit(img, img.get_rect(center=centro))

    def texto(self, tela, msg, centro, escala=2, cor=BRANCO):
        img = self.fonte.render(str(msg), escala, cor)
        tela.blit(img, img.get_rect(center=centro))

    def painel(self, tela, rect, estilo="painel"):
        tela.blit(self.painel_escalado(estilo, rect.size), rect)

    @lru_cache(maxsize=48)
    def painel_escalado(self, estilo, tamanho):
        return pygame.transform.scale(self.paineis[estilo], tamanho)

    @lru_cache(maxsize=32)
    def base_arena(self, fase, limites, mapa=None):
        base = self.fundos[fase if mapa is None else mapa].copy()
        arena = pygame.Rect(
            limites[0] * 25,
            limites[1] * 25,
            (limites[2] - limites[0]) * 25,
            (limites[3] - limites[1]) * 25,
        )
        sombra = pygame.Surface((1000, 550), pygame.SRCALPHA)
        sombra.fill((3, 6, 20, 195))
        pygame.draw.rect(sombra, (3, 6, 20, 25), arena)
        base.blit(sombra, (0, 0))
        for x in range(arena.left + 25, arena.right, 25):
            for y in range(arena.top + 25, arena.bottom, 25):
                base.set_at((x, y), (29, 48, 78))
        pygame.draw.rect(base, CORES[fase], arena.inflate(-4, -4), 2)
        return base

    @lru_cache(maxsize=32)
    def corpo_skin(self, skin, largura):
        return pygame.transform.scale(self.corpos[skin], (largura, largura))

    def desenhar_cobra(self, tela, pontos, direcao, skin="ciano", largura=20):
        skin = skin if skin in SKINS else "ciano"
        pontos = [(round(x), round(y)) for x, y in pontos]
        if len(pontos) < 2:
            return
        pygame.draw.lines(tela, (10, 22, 38), False, pontos, largura - 2)
        placas = self.corpo_skin(skin, largura)
        centros = amostrar_caminho(pontos, largura * 0.65)
        tela.blits(
            [(placas, placas.get_rect(center=(round(x), round(y)))) for x, y in reversed(centros)],
            doreturn=False,
        )

    def botao(self, tela, rect, legenda, mouse, vermelho=False):
        hover = rect.collidepoint(mouse)
        estilo = "botao_hover" if hover else "botao_vermelho" if vermelho else "botao"
        self.painel(tela, rect, estilo)
        self.texto(tela, legenda, rect.center, 2, BRANCO if hover else AZUL)

    def mundo(self, tela, jogo, tempo, fases, obstaculos):
        fase = jogo["fase"]
        limites = jogo["limites"]
        tela.blit(self.base_arena(fase, limites, jogo.get("mapa_visual")), (0, 100))
        # Voo ocasional: 4 segundos a cada 28. Decoracao discreta atras do jogo.
        voo = tempo % 28
        if 12 <= voo < 16:
            aviao = self.decoracoes["aviao"]
            x = int((voo - 12) / 4 * 1120 - 60)
            tela.blit(aviao, (x, 132))
        # Uma nuvem suave; PNG transparente e velocidade distante.
        nuvem = self.decoracoes["nuvem"]
        tela.blit(nuvem, (int((800 - tempo * 7) % 1150 - 100), 185))
        alvo = fases[fase]["limites"]
        if limites != alvo:
            aviso = pygame.Rect(
                alvo[0] * 25, 100 + alvo[1] * 25, (alvo[2] - alvo[0]) * 25, (alvo[3] - alvo[1]) * 25
            )
            if int(tempo * 3) % 2:
                pygame.draw.rect(tela, (245, 179, 110), aviso.inflate(-8, -8), 1)
        for pos in obstaculos[fase]:
            centro = (pos[0] * 25 + 12, 100 + pos[1] * 25 + 12)
            if pos in jogo["obstaculos"]:
                self.icone(tela, "obstaculo", centro, 23)
            elif int(tempo * 3) % 2:
                pygame.draw.rect(
                    tela, (245, 179, 110), (pos[0] * 25 + 4, 104 + pos[1] * 25, 17, 17), 1
                )
        if jogo["comida"] is not None:
            x, y = jogo["comida"]
            tipo = jogo.get("comida_tipo", "fruta")
            nome = tipo if tipo in ("spfc", "engrenagem") else ("maca", "cereja", "energia")[fase]
            self.icone(tela, nome, (x * 25 + 12, 112 + y * 25), 23)
        pontos = [(x * 25 + 12, 112 + y * 25) for x, y in caminho_cobra(jogo)]
        self.desenhar_cobra(tela, pontos, jogo["direcao"], jogo.get("skin", "ciano"))
        self.cabeca_skin(tela, jogo.get("skin", "ciano"), pontos[0], jogo["direcao"])

    def cabeca_skin(self, tela, skin, centro, direcao=(1, 0), tamanho=None):
        img = self.cabeca_escalada(skin if skin in SKINS else "ciano", direcao, tamanho)
        tela.blit(img, img.get_rect(center=(round(centro[0]), round(centro[1]))))

    @lru_cache(maxsize=64)
    def cabeca_escalada(self, skin, direcao, tamanho):
        img = self.cabecas[(skin, direcao)]
        return pygame.transform.scale(img, tamanho) if tamanho else img

    def hud(self, tela, jogo, dados, fases, obstaculos, mouse):
        cor = CORES[jogo["fase"]]
        pygame.draw.rect(tela, ESCURO, (0, 0, 1000, 100))
        pygame.draw.line(tela, cor, (20, 98), (980, 98), 2)
        self.icone(
            tela, "engrenagem", (32, 31), 26, int(jogo.get("visual_tempo", 0) * 12) // 15 * 15
        )
        self.texto(tela, "NEON CIRCUIT", (168, 27), 3, cor)
        self.texto(tela, f"PONTOS {jogo['pontos']:02d}", (390, 27), 3)
        self.texto(tela, f"RECORDE {dados['recorde']}", (585, 26), 2, CINZA)
        self.texto(tela, f"MOEDAS {dados['moedas']}", (786, 26), 2, CINZA)
        self.texto(tela, f"FASE {jogo['fase'] + 1} / 3", (110, 60), 2, cor)
        self.texto(tela, NOMES[jogo["fase"]], (377, 60), 2, CINZA)
        # Referencias nos instrumentos, sem alterar velocidade ou colisao.
        self.icone(tela, "capacitor", (671, 61), 24)
        self.texto(tela, "FLUX: OK", (739, 60), 1, cor)
        self.texto(tela, "88 MPH", (852, 60), 2, ROXO)
        if jogo["estado"] == "JOGANDO":
            self.botao(tela, botoes("JOGANDO")["pausar"], "II", mouse)
        for i, meta in enumerate((10, 25, 45)):
            x = 22 + i * 319
            inicio = (0, 10, 25)[i]
            progresso = max(0, min(1, (jogo["pontos"] - inicio) / (meta - inicio)))
            pygame.draw.rect(tela, (27, 39, 66), (x, 79, 306, 5))
            pygame.draw.rect(tela, CORES[i], (x, 79, round(306 * progresso), 5))
        pendente = jogo["limites"] != fases[jogo["fase"]]["limites"] or jogo["obstaculos"] != set(
            obstaculos[jogo["fase"]]
        )
        self.texto(
            tela,
            "ARENA FECHANDO COM SEGURANCA"
            if pendente
            else "SETAS / WASD: MOVER   ESC / P / ESPACO: PAUSA   F3: FPS",
            (500, 91),
            1,
            (245, 179, 110) if pendente else CINZA,
        )

    def tela_ilustrada(self, tela, jogo, dados, mouse):
        estado = jogo["estado"]
        nome = {"PAUSADO": "snake_pausa", "GAMEOVER": "snake_morte", "SKINS": "snake_skins"}[estado]
        self.menus_ilustrados.desenhar(tela, nome, mouse)
        if estado == "PAUSADO":
            self.texto(tela, f"FASE {jogo['fase'] + 1} // {jogo['pontos']} PONTOS", (500, 253), 2)
        elif estado == "GAMEOVER":
            self.texto(tela, f"PONTOS {jogo['pontos']:02d}", (500, 263), 3)
            self.texto(
                tela, f"FASE {jogo['fase'] + 1} // {NOMES[jogo['fase']]}", (500, 296), 2, CINZA
            )
            self.texto(tela, f"RECORDE {dados['recorde']}", (500, 320), 2, AZUL)
            self.texto(tela, f"+{jogo['pontos']} MOEDAS", (500, 342), 1, ROXO)
        else:
            for chave, (_, cor, _) in SKINS.items():
                rect = botoes("SKINS")["skin_" + chave]
                livre = disponivel(chave, dados["recorde"])
                equipada = jogo["skin"] == chave
                if equipada or rect.collidepoint(mouse):
                    pygame.draw.rect(tela, cor if equipada else AZUL, rect, 2)
                legenda = (
                    (
                        "EQUIPADA"
                        if equipada
                        else "RARA // SELECIONAR"
                        if chave in METAS_RARAS
                        else "SELECIONAR"
                    )
                    if livre
                    else f"RECORDE {METAS_RARAS[chave]} PARA LIBERAR"
                )
                self.texto(
                    tela, legenda, (rect.centerx, rect.bottom - 13), 1, AZUL if livre else CINZA
                )

    def desenhar(self, tela, jogo, dados, tempo, mouse, fases, obstaculos):
        estado = jogo["estado"]
        jogo["skin"] = selecionada(dados)
        mapa = dados.get("mapa_visual")
        jogo["mapa_visual"] = mapa if isinstance(mapa, int) and 0 <= mapa <= 2 else None
        if estado == "INICIO":
            self.menus_ilustrados.desenhar(tela, "snake_inicio", mouse)
            cenarios = ("JARDIM AZUL", "ORBITA VIOLETA", "NUCLEO NEON")
            cenario = (
                cenarios[jogo["mapa_visual"]]
                if jogo["mapa_visual"] is not None
                else "CENARIO POR FASE"
            )
            self.texto(tela, f"RECORDE {dados['recorde']} // {cenario}", (500, 154), 1, CINZA)
            for i, descricao in enumerate(
                (
                    "INICIANTE // ARENA AMPLA",
                    "INTERMEDIARIA // OBSTACULOS",
                    "AVANCADA // DESAFIO NEON",
                )
            ):
                self.texto(tela, descricao, ((247, 500, 752)[i], 426), 1, CORES[i])
            return
        if estado == "MAPAS":
            self.menus_ilustrados.desenhar(tela, "snake_mapas", mouse)
            for i, nome in enumerate(("JARDIM AZUL", "ORBITA VIOLETA", "NUCLEO NEON")):
                rect = botoes("MAPAS")["mapa_" + str(i)]
                if jogo["mapa_visual"] == i:
                    pygame.draw.rect(tela, AZUL, rect, 3)
                self.texto(tela, nome, (rect.centerx, rect.bottom - 24), 2)
                self.texto(
                    tela,
                    "SELECIONADO" if jogo["mapa_visual"] == i else "SELECIONAR",
                    (rect.centerx, rect.bottom - 9),
                    1,
                )
            self.texto(
                tela, "O CENARIO MUDA. AS TRES FASES E SUAS REGRAS CONTINUAM.", (500, 510), 1, CINZA
            )
            return
        if estado in ("PAUSADO", "GAMEOVER", "SKINS"):
            self.tela_ilustrada(tela, jogo, dados, mouse)
            return
        if estado == "JOGANDO":
            self.mundo(tela, jogo, tempo, fases, obstaculos)
            self.hud(tela, jogo, dados, fases, obstaculos, mouse)
            return
        else:
            nome = {
                "INICIO": "inicio",
                "AJUDA": "inicio",
                "SKINS": "inicio",
                "TRANSICAO": "transicao",
                "GAMEOVER": "derrota",
                "VITORIA": "vitoria",
            }[estado]
            tela.blit(self.telas[nome], (0, 0))
            self.texto(tela, "ENGENHARIA ARCADE // SNAKE", (500, 82), 2, CINZA)
            if estado == "AJUDA":
                self.texto(tela, "COMO JOGAR", (500, 144), 5, AZUL)
                linhas = (
                    "SETAS OU WASD PARA GUIAR A COBRA.",
                    "COLETE FRUTAS VERMELHAS E EVITE COLISOES.",
                    "ESC, P OU ESPACO PARA PAUSAR.",
                    "10 PONTOS: FASE 2. 25 PONTOS: FASE 3.",
                    "45 PONTOS: MISSAO CONCLUIDA.",
                    "AS BORDAS AMARELAS ANUNCIAM A NOVA ARENA.",
                    "BORDAS E BLOCOS ESPERAM UMA POSICAO SEGURA.",
                    "AVIOES E MECANISMOS SAO APENAS DECORACAO.",
                    "F3: MOSTRAR OU OCULTAR O INDICADOR DE FPS.",
                )
                for i, linha in enumerate(linhas):
                    self.texto(
                        tela,
                        linha,
                        (500, 225 + i * 33),
                        2 if i < 5 else 1,
                        BRANCO if i < 5 else CINZA,
                    )
            elif estado == "TRANSICAO":
                fase = jogo["fase"]
                self.texto(tela, f"FASE {fase + 1} DESBLOQUEADA", (500, 149), 4, CORES[fase])
                self.texto(tela, NOMES[fase], (500, 198), 2, CINZA)
                previa = self.previews_transicao[fase]
                tela.blit(previa, (320, 235))
                pygame.draw.rect(tela, CORES[fase], (320, 235, 360, 150), 2)
                self.texto(
                    tela,
                    "MAPA -18% // VELOCIDADE MODERADA"
                    if fase == 1
                    else "MAPA -35% // MAIS VELOCIDADE E BLOCOS",
                    (500, 419),
                    2,
                )
                self.texto(
                    tela, str(max(1, math.ceil(jogo["contagem"]))), (500, 490), 7, CORES[fase]
                )
                self.texto(
                    tela,
                    f"PONTOS {jogo['pontos']} // META {fases[fase]['meta']}",
                    (500, 552),
                    2,
                    CINZA,
                )
            else:
                vitoria = estado == "VITORIA"
                cor = AZUL if vitoria else VERMELHO
                self.texto(
                    tela, "MISSÃO CONCLUÍDA" if vitoria else "VOCÊ MORREU", (500, 149), 5, cor
                )
                self.icone(tela, "aviao" if vitoria else "cabeca", (500, 251), 112)
                if vitoria:
                    self.icone(tela, "aviao", (391, 271), 42)
                    self.icone(tela, "aviao", (609, 271), 42)
                    self.texto(tela, "ALA DE ELITE // VOO CONCLUIDO", (500, 326), 2, ROXO)
                else:
                    self.texto(
                        tela,
                        f"FASE {jogo['fase'] + 1} // {NOMES[jogo['fase']]}",
                        (500, 326),
                        2,
                        CINZA,
                    )
                self.texto(
                    tela,
                    f"PONTOS {jogo['pontos']:02d}  //  +{jogo['pontos']} MOEDAS",
                    (500, 370),
                    3,
                )
                self.texto(tela, f"RECORDE {dados['recorde']}", (500, 410), 2, CINZA)
            if estado != "TRANSICAO":
                self.texto(tela, "FLUX CAPACITOR: ONLINE    /    88 MPH", (500, 612), 1, ROXO)
        legendas = {
            "skins": "SKINS",
            "mapas": "MAPAS",
            "jogar": "JOGAR",
            "ajuda": "COMO JOGAR",
            "arcade": "VOLTAR AO ARCADE",
            "voltar": "VOLTAR",
            "continuar": "CONTINUAR",
            "menu": "MENU PRINCIPAL",
            "reiniciar": (
                "JOGAR NOVAMENTE"
                if estado == "VITORIA"
                else "TENTAR NOVAMENTE"
                if estado == "GAMEOVER"
                else "REINICIAR"
            ),
        }
        for acao, rect in botoes(estado).items():
            if acao.startswith("skin_"):
                continue
            self.botao(
                tela,
                rect,
                legendas.get(acao, acao),
                mouse,
                vermelho=estado == "GAMEOVER" and acao == "reiniciar",
            )

    @staticmethod
    def apresentar(logica, tela):
        area = viewport(tela.get_size())
        tela.fill((3, 6, 18))
        if area.size == logica.get_size():
            tela.blit(logica, area)
        else:
            # Destino reutilizado: escala sem alocar uma Surface em cada quadro.
            tamanho = area.size
            if getattr(VisualSnake, "_tamanho_saida", None) != tamanho:
                VisualSnake._saida = pygame.Surface(tamanho).convert()
                VisualSnake._tamanho_saida = tamanho
            pygame.transform.scale(logica, tamanho, VisualSnake._saida)
            tela.blit(VisualSnake._saida, area)
