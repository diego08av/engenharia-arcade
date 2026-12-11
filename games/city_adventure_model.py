"""Plataforma determinista: dez periodos, sem modificar o corredor original."""

import math
from dataclasses import dataclass

import pygame

from games.city_adventure_levels import PERIODOS

PASSO = 1 / 120
MATERIAS = (
    "CALCULO I",
    "FISICA I",
    "DESENHO TECNICO",
    "MECANICA",
    "TERMODINAMICA",
    "MATERIAIS",
    "FLUIDOS",
    "PROJETO DE MAQUINAS",
    "ESTAGIO",
    "TCC",
)
FRASES = (
    "O LIMITE EXISTE. A PACIENCIA NEM SEMPRE.",
    "A GRAVIDADE NAO ACEITA RECURSO.",
    "COTAS CERTAS, PULOS PRECISOS.",
    "EQUILIBRIO ANTES DA PROVA.",
    "CAFE ENTRA. ENTROPIA SAI.",
    "RESISTENCIA DOS ALUNOS.",
    "NAO DEIXE A NOTA ESCOAR.",
    "FATOR DE SEGURANCA: MAIS UM PULO.",
    "EXPERIENCIA COMPROVADA EM DESVIAR DE ROBOS.",
    "SO FALTA DEFENDER O DIPLOMA!",
)


@dataclass
class Robo:
    x: float
    esquerda: float
    direita: float
    velocidade: float
    vivo: bool = True

    @property
    def rect(self):
        return pygame.Rect(round(self.x), 516, 34, 34)


class Aventura:
    largura, altura = 34, 54
    salto, gravidade, velocidade = -820.0, 1800.0, 290.0

    def __init__(self):
        self.periodo = 1
        self.moedas = self.bonus = self.eliminados = 0
        self.tempo = 0.0
        self.estado = "JOGANDO"
        self.eventos = []
        self.registrado = False
        self.escudo = False
        self.invulneravel = 0.0
        self.mecanicas_usadas = set()
        self.carregar_periodo()

    @property
    def pontos(self):
        return self.bonus + self.moedas * 20 + (self.periodo - 1) * 150

    @property
    def rect(self):
        return pygame.Rect(round(self.x), round(self.y), self.largura, self.altura)

    def carregar_periodo(self):
        self.config = PERIODOS[self.periodo - 1]
        self.comprimento = 2500 + self.periodo * 100
        self.solidos = [pygame.Rect(0, 550, self.comprimento, 100)]
        bases = list(range(480, self.comprimento - 600, self.config.passo))
        for i, x in enumerate(bases):
            topo = 550 - self.config.elevacao - (i % 2) * 15
            self.solidos += [
                pygame.Rect(x, topo, self.config.largura, 24),
                pygame.Rect(x + 175, topo - 85, max(105, self.config.largura - 35), 24),
            ]
        mecanicas = self.config.mecanicas
        self.blocos = set(range(2, len(self.solidos), 2)) if "blocos" in mecanicas else set()
        self.moveis = (
            {i: float(self.solidos[i].x) for i in range(1, len(self.solidos), 4)}
            if "moveis" in mecanicas
            else {}
        )
        self.frageis = (
            {i: 0.0 for i in range(3, len(self.solidos), 4)} if "frageis" in mecanicas else {}
        )
        self.molas = (
            [pygame.Rect(x + 330, 538, 38, 12) for x in bases[::2]] if "molas" in mecanicas else []
        )
        self.esteiras = (
            [(pygame.Rect(x + 45, 548, 220, 8), -65 if i % 2 else 65) for i, x in enumerate(bases)]
            if "esteiras" in mecanicas
            else []
        )
        self.ventos = (
            [
                (pygame.Rect(x + 300, 160, 300, 390), -55 if i % 2 else 55)
                for i, x in enumerate(bases)
            ]
            if "vento" in mecanicas
            else []
        )
        self.lasers = (
            [(pygame.Rect(x + 440, 528, 54, 22), i * 0.73) for i, x in enumerate(bases) if i % 2]
            if "laser" in mecanicas
            else []
        )
        self.escudos = {(x + 355, 510) for x in bases[::2]} if "escudos" in mecanicas else set()
        self.tempo_fase = 0.0
        self.suporte = None
        self.usados = set()
        self.coletaveis = {(x, 510) for x in range(260, self.comprimento - 160, 150)}
        for r in self.solidos[1:]:
            self.coletaveis.update((r.x + dx, r.y - 28) for dx in (25, 65, 105) if dx < r.w)
        # Alterna perigo terrestre e laser: nenhuma plataforma fecha o arco de salto.
        self.robos = [
            Robo(float(x + 440), x + 405, x + 475, -self.config.robos)
            for i, x in enumerate(bases)
            if "laser" not in mecanicas or i % 2 == 0
        ]
        self.x, self.y, self.vx, self.vy = 80.0, 496.0, 0.0, 0.0
        self.anterior = (self.x, self.y)
        self.no_chao, self.coyote, self.buffer = True, 0.10, 0.0
        self.direcao = 1
        self.andando = False
        self.animacao = 0.0
        self.contagem = 1.6 if self.periodo > 1 else 0.0
        self.acumulador = 0.0

    def pedir_pulo(self):
        if self.estado == "JOGANDO":
            self.buffer = 0.15

    def atualizar(self, dt, eixo=0):
        if self.estado != "JOGANDO" or not math.isfinite(dt) or dt <= 0:
            return
        # Passos fixos garantem as mesmas colisoes a 30, 60 ou 144 FPS.
        self.acumulador += min(dt, 0.25)
        while self.acumulador + 1e-10 >= PASSO:
            self.acumulador -= PASSO
            if self.contagem > 0:
                self.contagem = max(0.0, self.contagem - PASSO)
                continue
            self.passo(PASSO, max(-1, min(1, eixo)))
            if self.estado != "JOGANDO":
                self.acumulador = 0.0
                break

    def passo(self, dt, eixo):
        self.tempo += dt
        self.tempo_fase += dt
        self.invulneravel = max(0.0, self.invulneravel - dt)
        self.anterior = (self.x, self.y)
        for i, origem in self.moveis.items():
            anterior_x = self.solidos[i].x
            self.solidos[i].x = round(origem + math.sin(self.tempo_fase * 1.5 + i) * 35)
            if self.no_chao and self.suporte == i:
                self.x += self.solidos[i].x - anterior_x
                self.mecanicas_usadas.add("moveis")
        for i, tempo in self.frageis.items():
            if tempo < 0:
                self.frageis[i] = min(0.0, tempo + dt)
            elif self.suporte == i and self.no_chao:
                self.frageis[i] += dt
                if self.frageis[i] >= 0.6:
                    self.frageis[i] = -2.4
                    self.mecanicas_usadas.add("frageis")
            else:
                self.frageis[i] = 0.0
        ativos = [(i, r) for i, r in enumerate(self.solidos) if self.frageis.get(i, 0) >= 0]
        self.buffer = max(0.0, self.buffer - dt)
        self.coyote = 0.10 if self.no_chao else max(0.0, self.coyote - dt)
        if self.buffer > 0 and self.coyote > 0:
            self.vy, self.buffer, self.coyote, self.no_chao = self.salto, 0.0, 0.0, False
            self.eventos.append(("pulo",))
        self.vx = eixo * self.velocidade
        deriva = 0.0
        if self.no_chao:
            deriva = sum(v for r, v in self.esteiras if r.colliderect(self.rect.move(0, 3)))
            if deriva:
                self.mecanicas_usadas.add("esteiras")
        else:
            deriva = sum(v for r, v in self.ventos if r.colliderect(self.rect))
            if deriva:
                self.mecanicas_usadas.add("vento")
        if eixo:
            self.direcao = 1 if eixo > 0 else -1
        deslocamento_horizontal = self.vx + deriva
        self.x = max(
            0.0, min(self.comprimento - self.largura, self.x + deslocamento_horizontal * dt)
        )
        for _, r in ativos:
            if self.rect.colliderect(r):
                if deslocamento_horizontal > 0:
                    self.x = r.left - self.largura
                elif deslocamento_horizontal < 0:
                    self.x = float(r.right)
        self.vx = (self.x - self.anterior[0]) / dt
        self.andando = bool(eixo and abs(self.vx) > 0.01)
        self.animacao = self.animacao + abs(self.vx) * dt / 14 if self.andando else 0.0
        anterior = self.rect
        self.vy = min(1100.0, self.vy + self.gravidade * dt)
        self.y += self.vy * dt
        self.no_chao = False
        self.suporte = None
        for i, r in ativos:
            if not self.rect.colliderect(r):
                continue
            if self.vy >= 0 and anterior.bottom <= r.top + 1:
                self.y, self.vy, self.no_chao = float(r.top - self.altura), 0.0, True
                self.suporte = i
            elif self.vy < 0 and anterior.top >= r.bottom - 1:
                self.y, self.vy = float(r.bottom), 0.0
                if i in self.blocos and i not in self.usados:
                    self.usados.add(i)
                    self.mecanicas_usadas.add("blocos")
                    self.moedas += 3
                    self.eventos.append(("bloco",))
        # Rect arredonda para pixels inteiros. Um passo de gravidade de 0.125px
        # nao pode alternar entre repouso e queda quando os pes ja estao apoiados.
        if not self.no_chao and self.vy >= 0:
            for i, r in ativos:
                if (
                    self.x + self.largura > r.left
                    and self.x < r.right
                    and abs(self.y + self.altura - r.top) < 0.6
                    and anterior.bottom <= r.top + 1
                ):
                    self.y, self.vy, self.no_chao = float(r.top - self.altura), 0.0, True
                    self.suporte = i
                    break
        for mola in self.molas:
            if self.no_chao and self.rect.colliderect(mola):
                self.vy, self.no_chao, self.coyote = -1050.0, False, 0.0
                self.mecanicas_usadas.add("molas")
                self.eventos.append(("pulo",))
        for escudo in tuple(self.escudos):
            if self.rect.colliderect(pygame.Rect(escudo[0] - 14, escudo[1] - 18, 28, 36)):
                self.escudos.remove(escudo)
                self.escudo = True
                self.mecanicas_usadas.add("escudos")
                self.eventos.append(("escudo",))
        for laser, offset in self.lasers:
            if (
                self.anterior[0] + self.largura <= laser.centerx < self.x + self.largura
                and self.rect.bottom <= laser.top
                and self.laser_ativo(offset)
            ):
                self.mecanicas_usadas.add("laser")
            if self.laser_ativo(offset) and self.rect.colliderect(laser):
                self.sofrer_dano()
                if self.estado == "GAMEOVER":
                    return
        for moeda in tuple(self.coletaveis):
            if self.rect.colliderect(pygame.Rect(moeda[0] - 12, moeda[1] - 12, 24, 24)):
                self.coletaveis.remove(moeda)
                self.moedas += 1
                self.eventos.append(("coleta",))
        for robo in self.robos:
            if not robo.vivo:
                continue
            robo.x += robo.velocidade * dt
            if robo.x < robo.esquerda or robo.x > robo.direita:
                robo.x = max(robo.esquerda, min(robo.direita, robo.x))
                robo.velocidade *= -1
            if self.rect.colliderect(robo.rect):
                if self.vy > 0 and anterior.bottom <= robo.rect.top + 3:
                    robo.vivo = False
                    self.y, self.vy = float(robo.rect.top - self.altura), -540.0
                    self.bonus += 100
                    self.eliminados += 1
                    self.eventos.append(("pisao",))
                else:
                    self.sofrer_dano()
                    if self.estado == "GAMEOVER":
                        return
        if self.x >= self.comprimento - 130:
            self.ao_chegar_saida()

    def ao_chegar_saida(self):
        if self.periodo == 10:
            self.estado = "VITORIA"
            self.bonus += 500
            self.eventos.append(("fase",))
        else:
            self.periodo += 1
            self.carregar_periodo()

    def laser_ativo(self, offset):
        return (self.tempo_fase + offset) % 3.2 >= (1.8 if self.periodo < 10 else 1.5)

    def sofrer_dano(self):
        if self.invulneravel > 0:
            return
        if self.escudo:
            self.escudo = False
            self.invulneravel = 1.4
            self.eventos.append(("escudo",))
        else:
            self.estado = "GAMEOVER"
            self.andando = False
            self.eventos.append(("dano",))

    def registrar(self, dados):
        if self.registrado:
            return
        self.registrado = True
        dados["aventura_recorde"] = max(int(dados.get("aventura_recorde", 0)), self.pontos)
        dados["aventura_periodo"] = max(int(dados.get("aventura_periodo", 1)), self.periodo)
        dados["moedas"] = int(dados.get("moedas", 0)) + self.moedas
