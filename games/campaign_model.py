"""Campanha de exploracao: reutiliza a fisica validada e acrescenta mecanismos."""

import math
from dataclasses import dataclass
from types import SimpleNamespace

import pygame

from games.campaign_levels import FASES
from games.campaign_puzzles import Puzzle
from games.city_adventure_model import Aventura, Robo


@dataclass
class Caixa:
    x: float
    y: float = 508.0
    peso: int = 1
    travada: bool = False

    @property
    def rect(self):
        return pygame.Rect(round(self.x), round(self.y), 42, 42)


VELOCIDADE_ESTEIRA_CHAO = 155.0
VELOCIDADE_ESTEIRA_ALTA = 175.0
DURACAO_ENTRADA = 3.0


class Campanha(Aventura):
    def __init__(self, numero, progresso, retomar=True):
        if numero not in FASES:
            raise ValueError(numero)
        self.definicao = FASES[numero]
        self.progresso = progresso
        self.retomar = retomar
        super().__init__()

    def carregar_periodo(self):
        f = self.definicao
        self.periodo = f.numero
        self.config = SimpleNamespace(nome=f.nome, cor=f.cor, mecanicas=f.mecanicas, dica=f.dica)
        self.comprimento = f.largura
        self.solidos = [pygame.Rect(0, 550, f.largura, 180)] + [
            pygame.Rect(r) for r in f.plataformas
        ]
        self.puzzle = Puzzle(f.numero)
        self.caixas = (
            [Caixa(1100.0), Caixa(1400.0)]
            if f.numero == 2
            else [Caixa(1480.0, peso=2)]
            if f.numero == 5
            else []
        )
        self.inicios_caixas = [c.x for c in self.caixas]
        self.indices_caixas = []
        for caixa in self.caixas:
            self.indices_caixas.append(len(self.solidos))
            self.solidos.append(caixa.rect)
        self.indice_portao = len(self.solidos)
        self.solidos.append(pygame.Rect(f.largura - 230, 180, 32, 370))
        self.portas = []
        self.portas_setores = []
        if f.numero == 3:
            for x in (1080, 2100, 2970):
                self.portas.append(len(self.solidos))
                self.solidos.append(pygame.Rect(x, 370 if x < 2900 else 80, 24, 180))
        if f.numero in (9, 10):
            setores = (
                ((1250, "circuito"), (2210, "bomba"), (2870, "plataforma"), (3850, "ventilacao"))
                if f.numero == 9
                else ((4230, "preparacao"),)
            )
            for x, chave in setores:
                indice = len(self.solidos)
                self.portas.append(indice)
                self.portas_setores.append((indice, chave))
                self.solidos.append(pygame.Rect(x, 0, 25, 550))
        self.indice_elevador = None
        if f.numero == 5:
            self.indice_elevador = len(self.solidos)
            self.solidos.append(pygame.Rect(2260, 550, 150, 18))
        if f.numero == 8:
            self.solidos[0].w = 2250
            self.solidos.append(pygame.Rect(2720, 550, f.largura - 2720, 180))
            self.solidos.append(pygame.Rect(3250, 65, 180, 24))
        self.moveis = (
            {5: float(self.solidos[5].x)}
            if f.numero == 2
            else ({5: float(self.solidos[5].x)} if "moveis" in f.mecanicas else {})
        )
        if f.numero == 9:
            self.moveis[11] = float(self.solidos[11].x)
        self.frageis = (
            {i: 0.0 for i in (2, 3, 8) if i < len(self.solidos)} if "frageis" in f.mecanicas else {}
        )
        self.blocos = set()
        self.usados = set()
        self.coletaveis = set()
        self.escudos = set()
        self.molas = []
        self.esteiras = (
            [
                (pygame.Rect(400, 548, 360, 8), -VELOCIDADE_ESTEIRA_CHAO),
                (pygame.Rect(560, 343, 130, 8), -VELOCIDADE_ESTEIRA_ALTA),
            ]
            if "esteiras" in f.mecanicas
            else []
        )
        self.ventos = []
        laser_x = {3: 2250, 7: 2460, 9: 3900}.get(f.numero)
        self.lasers = [(pygame.Rect(laser_x, 528, 60, 22), 0.3)] if laser_x is not None else []
        self.robos = (
            [Robo(1930.0, 1880, 1980, -35 - f.numero * 4)]
            if f.numero < 4
            else [Robo(1120.0, 1050, 1180, -55)]
        )
        if 4 <= f.numero < 10:
            self.robos.append(
                Robo(float(f.largura - 420), f.largura - 480, f.largura - 360, -55 - f.numero * 3)
            )
        self.x, self.y, self.vx, self.vy = 80.0, 496.0, 0.0, 0.0
        self.anterior = (self.x, self.y)
        self.no_chao = True
        self.suporte = None
        self.coyote = 0.1
        self.buffer = 0.0
        self.acumulador = 0.0
        self.contagem = DURACAO_ENTRADA
        self.direcao = 1
        self.andando = False
        self.animacao = 0.0
        self.tempo_fase = 0.0
        self.checkpoint_atual = 80
        self.painel_aberto = False
        self.cursor_programa = 0
        self.correr = False
        self.saltar_seguro = False
        self.inercia = 0.0
        self.mensagem = ""
        self.mensagem_em = 0.0
        self.planagem_restante = 1.6
        self.boss_alvo = 4600.0
        self.boss_ciclo = -1
        self.boss_flash = 0.0
        self.boss_inicio = None
        self.especiais_locais = list(f.especiais)
        if f.numero == 8:
            self.especiais_locais[-1] = ("e3", 3340, 37)
        salvo = self.progresso.fase(f.numero).get("checkpoint") if self.retomar else None
        if isinstance(salvo, dict):
            self.x = float(salvo.get("x", 80))
            self.checkpoint_atual = int(self.x)
            self.tempo = float(salvo.get("tempo", 0))
            self.puzzle.restaurar(salvo.get("puzzle", {}))
            for caixa, pos in zip(self.caixas, salvo.get("caixas", [])):
                caixa.x = float(pos[0])
                caixa.y = float(pos[1])
                caixa.travada = bool(pos[2])
            if self.indice_elevador is not None and self.caixas[0].travada:
                self.solidos[self.indice_elevador].y = round(self.caixas[0].y + 42)
            self.anterior = (self.x, self.y)
        self.coleta = {"moedas": set(), "especiais": set()}
        self.colecao_inicial = (0, 0)
        self.sincronizar_mecanismos()

    @property
    def numero_contagem(self):
        return min(3, max(0, math.ceil(self.contagem - 1e-8)))

    def pedir_pulo(self):
        if self.contagem <= 0:
            super().pedir_pulo()

    def atualizar(self, dt, eixo=0):
        super().atualizar(dt, eixo)
        # Evita um passo extra de espera por residuos de ponto flutuante.
        if 0 < self.contagem < 1e-8:
            self.contagem = 0.0

    @property
    def pontos(self):
        r = self.coleta
        return len(r["moedas"]) * 20 + len(r["especiais"]) * 100 + self.bonus

    def avisar(self, msg):
        self.mensagem = msg
        self.mensagem_em = 3.0

    def snapshot(self):
        return {
            "x": self.checkpoint_atual,
            "tempo": self.tempo,
            "puzzle": self.puzzle.exportar(),
            "caixas": [[c.x, c.y, c.travada] for c in self.caixas],
        }

    def salvar_checkpoint(self):
        self.progresso.checkpoint(self.periodo, self.snapshot())

    def sincronizar_mecanismos(self):
        self.solidos[self.indice_portao].y = 800 if self.puzzle.resolvido else 180
        if self.periodo == 2:
            self.solidos[5].y = 355 if len(self.puzzle.placas) == 2 else 800
        if self.periodo == 3:
            for i, indice in enumerate(self.portas):
                aberta = (str(i + 1) in self.puzzle.ativos) if i < 2 else self.puzzle.segredo
                self.solidos[indice].y = 800 if aberta else (370 if i < 2 else 80)
        if self.periodo == 4 and self.puzzle.resolvido:
            self.frageis.clear()
        for indice, chave in self.portas_setores:
            aberta = (
                len(self.puzzle.sequencia) == 3
                if chave == "preparacao"
                else chave in self.puzzle.ativos
            )
            self.solidos[indice].y = 800 if aberta else 0
        for indice, caixa in zip(self.indices_caixas, self.caixas):
            self.solidos[indice] = caixa.rect

    def interagir(self):
        if self.estado != "JOGANDO" or self.contagem > 0:
            return False
        controles = [
            c
            for c in self.definicao.controles
            if abs(c[1] - self.rect.centerx) < 68 and abs(c[2] - self.rect.centery) < 75
        ]
        if not controles:
            self.avisar("APROXIME-SE DE UM MECANISMO PARA USAR E")
            return False
        ident = controles[0][0]
        if self.periodo == 7:
            self.painel_aberto = not self.painel_aberto
            self.andando = False
            return True
        if self.periodo == 10 and ident in ("nucleo", "redirecionar", "desativar"):
            esperado = ("nucleo", "redirecionar", "desativar")[min(2, self.puzzle.boss_etapa)]
            if ident == esperado and self.boss_exposto and len(self.puzzle.sequencia) == 3:
                self.puzzle.boss_etapa += 1
                self.boss_flash = 0.8
                self.boss_inicio = self.tempo_fase
                self.boss_ciclo = -1
                self.eventos.append(("pisao",))
                self.bonus += 250
                if self.puzzle.boss_etapa == 3:
                    self.puzzle.resolvido = True
                self.salvar_checkpoint()
            else:
                self.avisar("ESPERE O NUCLEO ACENDER E USE O MECANISMO DA ETAPA")
        else:
            self.puzzle.acionar(ident)
        if self.puzzle.erro:
            self.avisar(self.puzzle.erro)
        self.eventos.append(("bloco",))
        self.sincronizar_mecanismos()
        self.progresso.sujo = True
        return True

    @property
    def boss_exposto(self):
        return self.boss_tempo >= 4.4 and self.puzzle.boss_etapa < 3

    @property
    def boss_tempo(self):
        return (self.tempo_fase - self.boss_inicio) % 7 if self.boss_inicio is not None else -1

    def programa_tecla(self, tecla):
        if not self.painel_aberto:
            return
        if tecla in (pygame.K_LEFT, pygame.K_a):
            self.cursor_programa = (self.cursor_programa - 1) % 3
        elif tecla in (pygame.K_RIGHT, pygame.K_d):
            self.cursor_programa = (self.cursor_programa + 1) % 3
        elif tecla in (pygame.K_UP, pygame.K_DOWN, pygame.K_SPACE):
            comandos = ("MOVER", "ESPERAR", "ATIVAR")
            i = self.cursor_programa
            self.puzzle.programa[i] = comandos[(comandos.index(self.puzzle.programa[i]) + 1) % 3]
        elif tecla == pygame.K_TAB:
            self.puzzle.espera = 0.6 if self.puzzle.espera > 1 else 1.2
        elif tecla == pygame.K_RETURN:
            self.puzzle.executar()
            self.painel_aberto = False
        elif tecla in (pygame.K_ESCAPE, pygame.K_e):
            self.painel_aberto = False

    def mover_caixas(self, dt, eixo):
        for i, c in enumerate(self.caixas):
            if c.travada:
                continue
            dx = 0.0
            alvo = self.rect.move(round(eixo * self.velocidade * dt), 0)
            if eixo and alvo.colliderect(c.rect) and self.rect.bottom > c.rect.top + 8:
                dx = eixo * 135 * dt
            for r, v in self.esteiras:
                if c.rect.move(0, 2).colliderect(r):
                    dx += v * dt
            destino = c.rect.move(round(dx), 0)
            bloqueado = any(
                destino.colliderect(outro.rect) for outro in self.caixas if outro is not c
            )
            bloqueado = bloqueado or any(
                destino.colliderect(r)
                for k, r in enumerate(self.solidos)
                if k not in self.indices_caixas and r.top < c.rect.bottom - 2
            )
            if not bloqueado:
                c.x = max(40.0, min(self.comprimento - 300, c.x + dx))
            if self.periodo == 2:
                placa = (1280, 1550)[i]
                if abs(c.rect.centerx - placa) < 18:
                    c.x = float(placa - 21)
                    c.travada = True
                    self.puzzle.placas.add(i)
                    self.eventos.append(("bloco",))
            elif self.periodo == 5:
                if c.x > 2100 and "rota" not in self.puzzle.ativos:
                    c.x = 1480.0
                    self.avisar("PONTE: CARGA 1. CARRINHO: CARGA 2. SELECIONE A ROTA REFORCADA.")
                if c.x > 2260 and {"rota", "contrapeso"} <= self.puzzle.ativos:
                    c.travada = True
                    self.puzzle.acionar("carrinho")
                    self.mecanicas_usadas.add("carrinho")

    def passo(self, dt, eixo):
        if self.painel_aberto:
            self.andando = False
            self.anterior = (self.x, self.y)
            return
        self.mensagem_em = max(0.0, self.mensagem_em - dt)
        self.boss_flash = max(0.0, self.boss_flash - dt)
        executando = self.puzzle.execucao >= 0
        self.puzzle.atualizar(dt)
        if executando and self.puzzle.execucao < 0:
            self.avisar(self.puzzle.erro or "SENSOR ATIVO // PLATAFORMA PROGRAMADA")
            self.eventos.append(("fase",))
        self.velocidade = 360.0 if self.correr else 265.0
        self.gravidade = 1800.0
        self.salto = -820.0
        self.ventos = []
        efetivo = eixo
        if "gelo" in self.config.mecanicas and 900 < self.x < 2200 and self.no_chao:
            self.inercia += (eixo - self.inercia) * min(1.0, dt * 4)
            efetivo = self.inercia
        else:
            self.inercia = eixo
        if "vento" in self.config.mecanicas:
            self.ventos = [(pygame.Rect(900, 160, 1500, 390), 45)]
        if self.periodo == 8 and self.puzzle.resolvido:
            self.ventos = [(pygame.Rect(2150, 0, 700, 700), 120)]
            if 2200 < self.x < 2700 and self.y > 220:
                self.vy = min(self.vy, -150.0)
            if self.puzzle.segredo and 3100 < self.x < 3500 and self.y > 40:
                self.vy = min(self.vy, -450.0)
        if self.periodo in (6, 9, 10):
            drenada = (
                self.puzzle.resolvido
                if self.periodo == 6
                else ("bomba" if self.periodo == 9 else "hidraulica") in self.puzzle.ativos
            )
            superficie = (
                550
                if drenada
                else 470
                if self.periodo == 6 and len(self.puzzle.sequencia) > 1
                else 365
            )
            inicio, fim = (
                (1050, 2200)
                if self.periodo == 6
                else (1450, 2100)
                if self.periodo == 9
                else (2500, 3100)
            )
            if inicio < self.x < fim and self.rect.centery > superficie:
                self.gravidade = 430.0
                self.vy = min(190.0, self.vy)
                self.salto = -610.0
                self.ventos = [
                    (pygame.Rect(inicio, superficie, fim - inicio, 550 - superficie), 65)
                ]
                if self.saltar_seguro:
                    self.vy = min(self.vy, -330.0)
        if self.no_chao:
            self.planagem_restante = 1.6
        if (
            "planar" in self.config.mecanicas
            and self.saltar_seguro
            and not self.no_chao
            and self.vy > 100
            and self.planagem_restante > 0
        ):
            self.vy = 100.0
            self.gravidade = 180.0
            self.planagem_restante = max(0.0, self.planagem_restante - dt)
        if self.periodo == 4:
            self.molas = [pygame.Rect(1230, 538, 45, 12), pygame.Rect(2180, 538, 45, 12)]
        self.mover_caixas(dt, efetivo)
        if self.indice_elevador is not None and self.caixas[0].travada:
            r = self.solidos[self.indice_elevador]
            r.y = max(390, r.y - 1)
            self.caixas[0].y = float(r.y - 42)
        self.sincronizar_mecanismos()
        super().passo(dt, efetivo)
        self.andando = self.andando and bool(eixo)
        if self.estado != "JOGANDO":
            return
        if self.y > 700:
            self.sofrer_dano()
            return
        if self.periodo == 1:
            for ident, x, y, _ in self.definicao.controles:
                if self.rect.colliderect(pygame.Rect(x - 16, y, 32, 12)):
                    if ident not in self.puzzle.ativos:
                        self.eventos.append(("bloco",))
                    self.puzzle.acionar(ident)
        for tipo, moedas in (
            ("moedas", self.definicao.moedas),
            ("especiais", self.especiais_locais),
        ):
            for ident, x, y in moedas:
                if (
                    tipo == "especiais"
                    and ident == "e3"
                    and self.periodo in (3, 7, 8)
                    and not self.puzzle.segredo
                ):
                    continue
                if (
                    self.rect.colliderect(pygame.Rect(x - 12, y - 12, 24, 24))
                    and ident not in self.coleta[tipo]
                ):
                    self.coleta[tipo].add(ident)
                    self.progresso.coletar(self.periodo, tipo, ident)
                    self.progresso.sujo = True
                    self.moedas += 1
                    self.progresso.dados["moedas"] = int(self.progresso.dados.get("moedas", 0)) + 1
                    self.eventos.append(("coleta",))
        for x in self.definicao.checkpoints:
            if (
                x > self.checkpoint_atual
                and abs(self.x - x) < 42
                and self.no_chao
                and self.y >= 490
            ):
                self.checkpoint_atual = x
                self.salvar_checkpoint()
                self.eventos.append(("fase",))
                self.avisar("CHECKPOINT SALVO")
        if self.periodo == 9 and len(self.coleta["especiais"]) == 3 and not self.puzzle.segredo:
            self.puzzle.segredo = True
            self.bonus += 300
            self.avisar("MONTAGEM SECUNDARIA CONCLUIDA // +300")
        if (
            self.periodo == 10
            and self.x > 4380
            and len(self.puzzle.sequencia) == 3
            and self.puzzle.boss_etapa < 3
        ):
            self.atualizar_boss()
        self.sincronizar_mecanismos()

    def atualizar_boss(self):
        if self.boss_inicio is None:
            self.boss_inicio = self.tempo_fase
        ciclo = int((self.tempo_fase - self.boss_inicio) / 7)
        t = self.boss_tempo
        if self.rect.colliderect(pygame.Rect(5540, 330, 180, 220)):
            self.sofrer_dano()
        if ciclo != self.boss_ciclo:
            self.boss_ciclo = ciclo
            self.boss_alvo = self.rect.centerx
        if (
            1.5 < t < 1.85
            and abs(self.rect.centerx - self.boss_alvo) < 85
            and self.rect.bottom > 470
        ):
            self.sofrer_dano()
        if (
            self.puzzle.boss_etapa >= 1
            and 3.5 < t < 4.1
            and self.rect.colliderect(pygame.Rect(4400, 405, 1300, 28))
        ):
            self.sofrer_dano()
        if self.puzzle.boss_etapa >= 2 and 2.3 < t < 2.65 and self.rect.bottom > 530:
            self.sofrer_dano()

    def ao_chegar_saida(self):
        if not self.puzzle.resolvido:
            return
        self.estado = "RESULTADO"
        self.progresso.concluir(self.periodo, self.tempo, self.pontos)
        self.eventos.append(("fase",))
