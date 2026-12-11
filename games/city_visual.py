"""Renderizacao em PNG e audio local do City Escape."""

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import pygame

from games.city_model import CHAO_Y, FASES, dificuldade
from games.menu_art import MenusIlustrados, areas_menu

# Reutiliza o renderizador bitmap e o viewport existentes sem alterar o Snake.
from games.snake_visual import FontePixel, viewport
from games.snake_visual import mouse_logico as mouse_logico

RAIZ = (
    Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
)
ASSETS = RAIZ / "assets/city_escape"
AZUL, ROXO, VERMELHO = (89, 221, 255), (180, 141, 255), (255, 96, 127)
BRANCO, CINZA, ESCURO = (237, 247, 255), (161, 181, 212), (8, 17, 37)
CORES = (AZUL, ROXO, VERMELHO, (255, 163, 92))


class FonteCity(FontePixel):
    def __init__(self):
        self.atlas = pygame.image.load(str(ASSETS / "fonte/pixel_5x7.png")).convert_alpha()
        self.chars = json.loads((ASSETS / "fonte/pixel_5x7.json").read_text(encoding="utf-8"))[
            "caracteres"
        ]


def botoes(estado):
    if estado == "INICIO":
        return areas_menu("city_inicio")
    if estado == "AJUDA":
        return {"voltar": pygame.Rect(350, 535, 300, 44)}
    if estado == "PAUSADO":
        return areas_menu("city_pausa")
    if estado == "GAMEOVER":
        return areas_menu("city_morte")
    if estado == "JOGANDO":
        return {"pausar": pygame.Rect(927, 17, 50, 32)}
    return {}


class Sons:
    def __init__(self):
        self.sons = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            for p in (ASSETS / "audio").glob("*.wav"):
                if p.stem.startswith("campanha_"):
                    continue
                som = pygame.mixer.Sound(str(p))
                som.set_volume(0.25)
                self.sons[p.stem] = som
        except pygame.error:
            self.sons = {}

    def tocar(self, eventos, ativo=True):
        if ativo:
            for evento in eventos:
                som = self.sons.get(evento[0])
                if som is not None:
                    som.play()


class VisualCity:
    def __init__(self):
        self.fonte = FonteCity()
        self.menus_ilustrados = MenusIlustrados(("city_inicio", "city_pausa", "city_morte"))
        self.sprites = {
            p.stem: pygame.image.load(str(p)).convert_alpha()
            for p in sorted((ASSETS / "sprites").glob("*.png"))
        }
        self.paineis = {
            n: self.carregar(f"interface/{n}.png")
            for n in ("painel", "botao", "botao_hover", "botao_vermelho")
        }
        dia = self.carregar("fundos/ceu.png")
        noite = self.carregar("fundos/noite.png")
        inter = dia.copy()
        mistura = noite.copy()
        mistura.set_alpha(120)
        inter.blit(mistura, (0, 0))
        extremo = noite.copy()
        tom = pygame.Surface(noite.get_size(), pygame.SRCALPHA)
        tom.fill((95, 9, 42, 35))
        extremo.blit(tom, (0, 0))
        self.fundos = [dia, inter, noite, extremo]
        self.parallax = self.carregar("fundos/parallax.png")
        self.parallax.set_alpha(145)
        self.piso = self.carregar("fundos/piso.png")
        self.camada = pygame.Surface((1000, 650), pygame.SRCALPHA)

    @staticmethod
    def carregar(nome):
        return pygame.image.load(str(ASSETS / nome)).convert_alpha()

    @lru_cache(maxsize=192)
    def sprite(self, nome, w, h):
        img = self.sprites[nome]
        fator = min(w / img.get_width(), h / img.get_height())
        return pygame.transform.scale(
            img, (max(1, round(img.get_width() * fator)), max(1, round(img.get_height() * fator)))
        )

    def icone(self, tela, nome, centro, w=32, h=None):
        img = self.sprite(nome, w, h or w)
        tela.blit(img, img.get_rect(center=centro))

    def texto(self, tela, msg, centro, escala=2, cor=BRANCO):
        img = self.fonte.render(str(msg), escala, cor)
        tela.blit(img, img.get_rect(center=centro))

    @lru_cache(maxsize=32)
    def painel(self, estilo, tamanho):
        return pygame.transform.scale(self.paineis[estilo], tamanho)

    def botao(self, tela, rect, msg, mouse, destaque=False):
        nome = (
            "botao_hover" if rect.collidepoint(mouse) else "botao_vermelho" if destaque else "botao"
        )
        tela.blit(self.painel(nome, rect.size), rect)
        self.texto(tela, msg, rect.center, 2, BRANCO)

    @staticmethod
    def repetir(tela, imagem, deslocamento, y):
        w = imagem.get_width()
        x = -int(deslocamento) % w - w
        while x < 1000:
            tela.blit(imagem, (x, y))
            x += w

    def cenario(self, tela, mundo):
        self.repetir(tela, self.fundos[mundo.fase], mundo.distancia * 0.035, 0)
        if mundo.transicao > 0 and mundo.fase > 0:
            anterior = self.fundos[mundo.fase - 1].copy()
            anterior.set_alpha(round(255 * mundo.transicao / 2.5))
            self.repetir(tela, anterior, mundo.distancia * 0.035, 0)
        if mundo.fase >= 2:
            x = 900 - int(mundo.distancia * 0.04) % 1600
            castelo = self.sprite("castelo", 155, 135).copy()
            castelo.set_alpha(90)
            tela.blit(castelo, (x, 271))
        self.repetir(tela, self.parallax, mundo.distancia * 0.24, 150)
        self.repetir(tela, self.piso, mundo.distancia, CHAO_Y)
        # Placas discretas no piso, fora da area de colisao.
        self.texto(tela, "ENG-88 // FLUX ONLINE", (165, 612), 1, CINZA)
        self.texto(tela, "M: SOM   ESC/P: PAUSA   ESPACO/W/CIMA: PULAR", (697, 612), 1, CINZA)

    def jogador(self, tela, mundo, parado=False):
        p = mundo.jogador
        prefixo = "sonic" if mundo.transformado else "heroi"
        if mundo.estado == "GAMEOVER":
            pose = "derrota"
        elif mundo.estado == "DANO":
            pose = "dano"
        elif parado:
            pose = "parado"
        elif not p.no_chao:
            pose = "pular" if p.velocidade_y < 0 else "cair"
        else:
            velocidade = dificuldade(mundo.tempo)["velocidade"]
            if mundo.tempo < 10:
                # Ciclo completo com passadas intermediarias; ritmo acompanha o piso.
                if prefixo == "heroi":
                    pose = f"passo_{int(p.animacao * (5.5 + (velocidade - 320) / 55)) % 4}"
                else:
                    pose = f"andar_{int(p.animacao * 5.5) % 2}"
            else:
                pose = f"correr_{int(p.animacao * (10 + (velocidade - 320) / 55)) % 2}"
        # Sonic compacto, com os pes na mesma linha do corredor original.
        tamanho = (64, 64) if mundo.transformado else (86, 72)
        img = self.sprite(f"{prefixo}_{pose}", *tamanho)
        if p.invulneravel > 0 and int(p.invulneravel * 12) % 2:
            img = img.copy()
            img.set_alpha(120)
        if p.escudo:
            halo = self.sprite("escudo", 86, 88).copy()
            halo.set_alpha(85)
            tela.blit(halo, halo.get_rect(center=(p.x + 24, p.y + 36)))
        tela.blit(img, img.get_rect(midbottom=(round(p.x + 24), round(p.y + 72))))

    def entidades(self, tela, mundo):
        for e in mundo.entidades:
            if e.inimigo:
                nome = f"{'blindado' if e.tipo == 'boss' else e.tipo}_{int(e.idade * (10 if e.tipo == 'rover' else 6)) % 2}"
            else:
                nome = e.tipo
            img = self.sprite(nome, e.largura + (8 if e.aviao else 0), e.altura)
            # Entrada suave no limite direito sem alterar o tamanho da colisao.
            alpha = min(255, round(e.idade / 0.16 * 255))
            if alpha < 255 or (e.tipo == "bloco" and e.usado):
                img = img.copy()
                img.set_alpha(alpha if not e.usado else 100)
            if e.aviao:
                self.icone(
                    tela,
                    "particula",
                    (int(e.x + e.largura + 7), int(e.y + e.altura / 2)),
                    10 + int(e.idade * 20) % 5,
                )
            tela.blit(img, img.get_rect(midbottom=e.rect.midbottom))
            if e.tipo == "feiticeiro":
                self.icone(
                    tela, "particula", (int(e.x - 6), int(e.y + 8 + math.sin(e.idade * 7) * 3)), 8
                )

    def efeitos(self, tela, mundo):
        for fx in mundo.efeitos:
            progresso = 1 - fx["vida"] / 0.7
            if "sprite" in fx and progresso < 0.45:
                # Achatamento breve do inimigo antes das particulas se dispersarem.
                img = self.sprite(fx["sprite"], 46, 50)
                altura = max(3, round(img.get_height() * (0.45 - progresso)))
                img = pygame.transform.scale(img, (img.get_width() + 8, altura))
                tela.blit(img, img.get_rect(center=(fx["x"], fx["y"] + 12)))
            for i in range(6):
                angulo = i * math.tau / 6 + progresso * 2
                centro = (
                    int(fx["x"] + math.cos(angulo) * progresso * 48),
                    int(fx["y"] + math.sin(angulo) * progresso * 32),
                )
                self.icone(tela, "particula", centro, max(3, round(12 * (1 - progresso))))
            if fx["legenda"]:
                self.texto(tela, fx["legenda"], (fx["x"], fx["y"] - 32), 2, fx["cor"])

    def hud(self, tela, mundo, dados):
        pygame.draw.rect(tela, ESCURO, (0, 0, 1000, 84))
        cor = CORES[mundo.fase]
        self.texto(tela, "CITY ESCAPE", (152, 25), 3, cor)
        self.texto(tela, f"PONTOS {mundo.pontos:05d}", (420, 25), 3)
        self.texto(tela, f"RECORDE {dados['recorde']}", (725, 24), 2, CINZA)
        self.texto(tela, f"{FASES[mundo.fase]} // {int(mundo.tempo):03d} S", (196, 59), 2, cor)
        self.texto(
            tela,
            f"{int(mundo.distancia / 15)} M // {mundo.eliminados} ELIMINADOS",
            (559, 59),
            2,
            CINZA,
        )
        self.texto(
            tela,
            "SONIC" if mundo.transformado else "ESCUDO" if mundo.jogador.escudo else "CORREDOR",
            (868, 59),
            1,
            AZUL,
        )
        if mundo.diretor.mostrar_aviso > 0:
            self.texto(tela, "AVIOES ATIVOS: FIQUE NO CHAO QUANDO PASSAREM", (500, 119), 2, BRANCO)
        elif mundo.transicao > 0:
            tela.blit(self.painel("painel", (576, 44)), (212, 103))
            self.texto(tela, FASES[mundo.fase] + " DESBLOQUEADO", (500, 124), 2, cor)
        boss = next((e for e in mundo.entidades if e.tipo == "boss" and e.vivo), None)
        if boss is not None:
            self.texto(tela, "BOSS: SENTINELA DE FERRO", (735, 580), 2, VERMELHO)
            for i in range(3):
                pygame.draw.rect(
                    tela, VERMELHO if i < boss.vida else (43, 27, 48), (650 + i * 60, 598, 50, 6)
                )

    def transformacao(self, tela, mundo):
        restante = mundo.transformacao_em
        progresso = 1 - restante / 1.6
        self.camada.fill((5, 12, 35, 130))
        tela.blit(self.camada, (0, 0))
        p = mundo.jogador
        centro = (round(p.x + 24), round(p.y + 36))
        for i in range(12):
            angulo = progresso * 9 + i * math.tau / 12
            raio = 55 + 15 * math.sin(progresso * math.pi * 4)
            self.icone(
                tela,
                "particula",
                (
                    int(centro[0] + math.cos(angulo) * raio),
                    int(centro[1] + math.sin(angulo) * raio),
                ),
                17,
            )
        prefixo = "sonic" if progresso > 0.45 else "heroi"
        tamanho = (64, 64) if prefixo == "sonic" else (86, 72)
        self.icone(tela, prefixo + "_parado", centro, *tamanho)
        self.texto(tela, "TRANSFORMACAO ATIVADA!", (545, 240), 4, AZUL)
        self.texto(tela, "SONIC // ENERGIA AZUL", (545, 293), 3, BRANCO)
        self.texto(tela, "A CORRIDA CONTINUA EM INSTANTES", (545, 340), 2, ROXO)
        pygame.draw.rect(tela, ESCURO, (300, 381, 490, 8))
        pygame.draw.rect(tela, AZUL, (300, 381, round(490 * progresso), 8))

    def desenhar(self, tela, mundo, dados, mouse):
        if mundo.estado == "INICIO":
            self.menus_ilustrados.desenhar(tela, "city_inicio", mouse)
            self.texto(
                tela,
                f"CORRIDA: {dados['recorde']} PTS // DIPLOMA: {dados.get('aventura_recorde', 0)} PTS",
                (500, 142),
                1,
                CINZA,
            )
            self.texto(tela, "DESVIE, PULE E SOBREVIVA", (337, 459), 1, AZUL)
            self.texto(tela, "MOEDAS, PLATAFORMAS E FORMATURA", (726, 459), 1, ROXO)
            return
        if mundo.estado in ("PAUSADO", "GAMEOVER"):
            pausa = mundo.estado == "PAUSADO"
            self.menus_ilustrados.desenhar(tela, "city_pausa" if pausa else "city_morte", mouse)
            self.texto(
                tela,
                f"PONTOS {mundo.pontos} // {int(mundo.tempo)} SEGUNDOS",
                (500, 234 if pausa else 265),
                2,
            )
            if not pausa:
                self.texto(
                    tela,
                    f"{mundo.eliminados} ELIMINADOS // +{mundo.moedas} MOEDAS",
                    (500, 300),
                    2,
                    ROXO,
                )
                self.texto(tela, f"RECORDE {dados['recorde']}", (500, 335), 2, AZUL)
            return
        self.cenario(tela, mundo)
        self.entidades(tela, mundo)
        self.jogador(tela, mundo, mundo.estado in ("INICIO", "AJUDA"))
        self.efeitos(tela, mundo)
        self.hud(tela, mundo, dados)
        estado = mundo.estado
        if estado == "TRANSFORMACAO":
            self.transformacao(tela, mundo)
        elif estado == "DANO":
            self.camada.fill((120, 8, 32, round(100 * mundo.dano_em / 0.48)))
            tela.blit(self.camada, (0, 0))
        elif estado in ("INICIO", "AJUDA", "PAUSADO", "GAMEOVER"):
            self.camada.fill((3, 8, 26, 190))
            tela.blit(self.camada, (0, 0))
            rect = pygame.Rect(125, 103, 750, 493)
            tela.blit(self.painel("painel", rect.size), rect)
            cor = VERMELHO if estado == "GAMEOVER" else AZUL
            self.texto(
                tela,
                {
                    "INICIO": "CITY ESCAPE",
                    "AJUDA": "COMO JOGAR",
                    "PAUSADO": "PAUSADO",
                    "GAMEOVER": "VOCÊ MORREU",
                }[estado],
                (500, 161),
                5,
                cor,
            )
            if estado == "AJUDA":
                linhas = (
                    "A CORRIDA E AUTOMATICA.",
                    "ESPACO, W OU CIMA: PULAR.",
                    "CAIA SOBRE OS INIMIGOS PARA ELIMINA-LOS.",
                    "CONTATO LATERAL E PERIGOSO.",
                    "AVIAO PASSANDO? FIQUE NO CHAO!",
                    "O ESCUDO ABSORVE UM IMPACTO.",
                    "BOSS: TRES PISOES. BLOCOS: BATA POR BAIXO.",
                    "AOS 45S: UMA CHANCE DE 60% DE VIRAR SONIC.",
                    "ESC/P: PAUSAR. M: LIGAR/DESLIGAR SOM.",
                )
                for i, linha in enumerate(linhas):
                    self.texto(
                        tela,
                        linha,
                        (500, 225 + i * 32),
                        2 if i < 6 else 1,
                        BRANCO if i < 6 else CINZA,
                    )
            elif estado == "PAUSADO":
                self.texto(
                    tela,
                    f"PONTOS {mundo.pontos} // {int(mundo.tempo)} SEGUNDOS",
                    (500, 237),
                    2,
                    CINZA,
                )
                self.texto(tela, "ESC OU P PARA CONTINUAR", (500, 530), 1, CINZA)
            else:
                self.texto(tela, f"PONTOS {mundo.pontos:05d}", (500, 235), 4)
                self.texto(
                    tela,
                    f"{int(mundo.tempo)} SEGUNDOS // {int(mundo.distancia / 15)} METROS",
                    (500, 288),
                    2,
                    CINZA,
                )
                self.texto(
                    tela,
                    f"{mundo.eliminados} ELIMINADOS // +{mundo.moedas} MOEDAS",
                    (500, 330),
                    2,
                    ROXO,
                )
                self.texto(tela, f"RECORDE {dados['recorde']}", (500, 372), 2, AZUL)
        legendas = {
            "jogar": "CORRIDA",
            "aventura": "10 PERIODOS",
            "ajuda": "COMO JOGAR",
            "arcade": "VOLTAR AO ARCADE",
            "voltar": "VOLTAR",
            "continuar": "CONTINUAR",
            "reiniciar": "TENTAR NOVAMENTE",
            "menu": "MENU PRINCIPAL",
            "pausar": "II",
        }
        for acao, rect in botoes(estado).items():
            self.botao(
                tela, rect, legendas[acao], mouse, estado == "GAMEOVER" and acao == "reiniciar"
            )

    @staticmethod
    def apresentar(logica, tela):
        area = viewport(tela.get_size())
        tela.fill((3, 7, 20))
        tela.blit(pygame.transform.scale(logica, area.size), area)
