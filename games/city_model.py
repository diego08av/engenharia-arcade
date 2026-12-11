"""Simulacao deterministica do City Escape, independente da renderizacao."""

import json
import math
import os
import random
import sys
from dataclasses import dataclass
from pathlib import Path

import pygame

LARGURA, ALTURA, CHAO_Y = 1000, 650, 550
PASSO = 1 / 120
GRAVIDADE, IMPULSO, REBOTE = 1850.0, -690.0, -430.0
RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = (
    Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "EngenhariaArcade"
    if getattr(sys, "frozen", False)
    else RAIZ
) / "dados"
ARQUIVO = PASTA_DADOS / "city_escape_progresso.json"
VELOCIDADE_MAXIMA = 620.0
FASES = ("APRENDIZ", "PERSEGUICAO", "ZONA CRITICA", "PROTOCOLO EXTREMO")

# Nome, velocidade propria, largura, altura, pontos.
TIPOS = {
    "besouro": (18, 44, 40, 25),
    "rover": (44, 52, 37, 35),
    "saltador": (30, 40, 50, 45),
    "blindado": (14, 43, 63, 90),
    "feiticeiro": (23, 43, 61, 100),
}


def numero(valor, padrao=0):
    try:
        return max(0, int(valor))
    except (ValueError, TypeError, OverflowError):
        return padrao


def carregar_dados():
    try:
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        if not isinstance(dados, dict):
            dados = {}
    except (OSError, ValueError):
        dados = {}
    for chave in ("recorde", "moedas", "tempo_recorde", "distancia_recorde"):
        dados[chave] = numero(dados.get(chave, 0))
    return dados


def salvar_dados(dados):
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        temporario = ARQUIVO.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")
        temporario.replace(ARQUIVO)
    except OSError as erro:
        print("Nao foi possivel salvar City Escape:", erro)


def velocidade_por_tempo(tempo):
    # Preserva a curva original ate 120s e chega ao limite sem salto de velocidade.
    if tempo <= 120:
        return 320.0 + 300.0 * (1 - math.exp(-max(0.0, tempo) / 65))
    if tempo >= 180:
        return VELOCIDADE_MAXIMA
    t = (tempo - 120) / 60
    inicio = 320.0 + 300.0 * (1 - math.exp(-120 / 65))
    tangente = 300.0 / 65 * math.exp(-120 / 65) * 60
    return (
        (2 * t**3 - 3 * t**2 + 1) * inicio
        + (t**3 - 2 * t**2 + t) * tangente
        + (-2 * t**3 + 3 * t**2) * VELOCIDADE_MAXIMA
    )


def dificuldade(tempo):
    """Curvas continuas e limitadas, inclusive depois dos 120 segundos."""
    tempo = max(0.0, tempo)
    return {
        "fase": 0 if tempo < 30 else 1 if tempo < 60 else 2 if tempo < 120 else 3,
        "velocidade": velocidade_por_tempo(tempo),
        "inimigo": 1.15 + 1.05 * (1 - math.exp(-tempo / 70)),
        "intervalo": 0.65 - 0.50 * (1 - math.exp(-tempo / 55)),
        "entrada": 1040.0 - 200.0 * (1 - math.exp(-tempo / 60)),
        "chance_aviao": 0 if tempo < 12 else 0.18 + 0.26 * (1 - math.exp(-(tempo - 12) / 65)),
    }


@dataclass
class Jogador:
    x: float = 145
    y: float = CHAO_Y - 72
    largura: int = 48
    altura: int = 72
    velocidade_y: float = 0
    no_chao: bool = True
    buffer_pulo: float = 0
    invulneravel: float = 0
    escudo: bool = False
    animacao: float = 0

    @property
    def rect(self):
        return pygame.Rect(round(self.x + 8), round(self.y + 4), 32, 66)

    def pular(self):
        # Comando antecipado e consumido ao aterrissar.
        self.buffer_pulo = 0.14

    def atualizar(self, dt):
        self.invulneravel = max(0.0, self.invulneravel - dt)
        self.buffer_pulo = max(0.0, self.buffer_pulo - dt)
        if self.buffer_pulo > 0 and self.no_chao:
            self.velocidade_y = IMPULSO
            self.no_chao = False
            self.buffer_pulo = 0
        self.animacao += dt
        if not self.no_chao:
            self.velocidade_y += GRAVIDADE * dt
            self.y += self.velocidade_y * dt
            if self.y >= CHAO_Y - self.altura:
                self.y = CHAO_Y - self.altura
                self.velocidade_y = 0
                self.no_chao = True


@dataclass
class Entidade:
    tipo: str
    x: float = 1040
    idade: float = 0
    vivo: bool = True
    largura: int = 44
    altura: int = 40
    y: float = CHAO_Y - 40
    anterior: pygame.Rect = None
    usado: bool = False
    contado: bool = False
    vida: int = 1
    imunidade: float = 0.0
    atingiu_jogador: bool = False

    def __post_init__(self):
        if self.tipo == "boss":
            self.largura, self.altura, self.vida = 78, 76, 3
            self.y = CHAO_Y - self.altura
        elif self.tipo in TIPOS:
            _, self.largura, self.altura, _ = TIPOS[self.tipo]
            self.y = CHAO_Y - self.altura
        elif self.tipo.startswith("aviao"):
            self.largura, self.altura, self.y = 88, 32, 411
        elif self.tipo == "caixa":
            self.largura, self.altura, self.y = 48, 48, CHAO_Y - 48
        elif self.tipo == "bloco":
            self.largura, self.altura, self.y = 44, 44, 396
        elif self.tipo in ("moeda", "escudo", "varinha"):
            self.largura, self.altura, self.y = 28, 28, CHAO_Y - 35
        self.anterior = self.rect

    @property
    def rect(self):
        return pygame.Rect(round(self.x), round(self.y), self.largura, self.altura)

    @property
    def aviao(self):
        return self.tipo.startswith("aviao")

    @property
    def inimigo(self):
        return self.tipo in TIPOS or self.tipo == "boss"

    def atualizar(self, dt, config):
        self.anterior = self.rect
        self.idade += dt
        self.imunidade = max(0.0, self.imunidade - dt)
        velocidade = config["velocidade"]
        if self.inimigo:
            propria = (65 if self.tipo == "boss" else TIPOS[self.tipo][0]) * config["inimigo"]
            if self.tipo == "rover":
                propria *= 1 + 0.2 * math.sin(self.idade * 4)
            if self.tipo == "saltador":
                # Passos saltitantes baixos, sempre superaveis pelo pulo normal.
                self.y = CHAO_Y - self.altura - max(0, math.sin(self.idade * 5)) * 12
            velocidade += propria
        elif self.aviao:
            velocidade += 140
            self.y = 411 + math.sin(self.idade * 4) * 4
        self.x -= velocidade * dt
        if self.tipo == "boss" and self.rect.right < 100:
            # Recuo e nova investida: o boss precisa ser derrotado, nao apenas saltado.
            self.x = max(900, config["entrada"])
            self.anterior = self.rect


def pisao(jogador, anterior, inimigo):
    """Cruzamento da superficie superior durante a descida, com tempo de impacto."""
    if jogador.velocidade_y <= 0 or not inimigo.inimigo:
        return False
    agora = jogador.rect
    topo_antes, topo_agora = inimigo.anterior.top, inimigo.rect.top
    d0 = anterior.bottom - topo_antes
    d1 = agora.bottom - topo_agora
    if d0 > 2 or d1 < 0:
        return False
    relativo = d1 - d0
    fator = max(0.0, min(1.0, -d0 / relativo)) if relativo > 0 else 0
    esquerda = inimigo.anterior.left + (inimigo.rect.left - inimigo.anterior.left) * fator
    direita = esquerda + inimigo.largura
    return agora.right > esquerda + 3 and agora.left < direita - 3


def contato_vertical_bloco(jogador, anterior, bloco):
    """Testa a borda cruzada no instante do impacto, incluindo o movimento do bloco."""
    agora = jogador.rect
    if jogador.velocidade_y < 0:
        d0 = anterior.top - bloco.anterior.bottom
        d1 = agora.top - bloco.rect.bottom
        face = "baixo"
        if d0 < 0 or d1 > 0:
            return None
    else:
        d0 = anterior.bottom - bloco.anterior.top
        d1 = agora.bottom - bloco.rect.top
        face = "cima"
        if d0 > 2 or d1 < 0:
            return None
    t = max(0.0, min(1.0, -d0 / (d1 - d0))) if d1 != d0 else 0.0
    esquerda = bloco.anterior.left + (bloco.rect.left - bloco.anterior.left) * t
    if agora.right > esquerda and agora.left < esquerda + bloco.largura:
        return face
    return None


class Diretor:
    """Uma ameaca por corredor, seguida por intervalo minimo de recuperacao.

    Nao mistura aviao, caixa, bloco ou inimigo na passagem do jogador.
    O corredor acelera e encurta gradualmente; ha pelo menos 0.75s de reacao
    no extremo. Avioes e bosses sao sequenciais, nunca sobrepostos.
    """

    def __init__(self, rng):
        self.rng = rng
        self.espera = 0.75
        self.pendente = None
        self.aviso = 0.0
        self.historico = []
        self.ultima = "caixa"
        self.avisou_avioes = False
        self.mostrar_aviso = 0.0
        self.boss_proximo = False
        self.ultimo_boss = -100.0

    @staticmethod
    def corredor_ocupado(entidades, jogador):
        return any(
            e.vivo
            and (e.inimigo or e.aviao or e.tipo in ("caixa", "bloco"))
            and (e.tipo == "boss" or e.rect.right > jogador.rect.left - 45)
            for e in entidades
        )

    def escolher(self, tempo):
        cfg = dificuldade(tempo)
        if tempo >= 12 and not self.avisou_avioes:
            return "aviao_ciano"
        if tempo >= 12 and self.rng.random() < cfg["chance_aviao"]:
            if tempo >= 120 and self.rng.random() < 0.06:
                return "aviao_raro"
            return self.rng.choice(("aviao_ciano", "aviao_rubro"))
        sorteio = self.rng.random()
        if tempo >= 60 and sorteio < 0.035:
            return "feiticeiro"
        if tempo >= 40 and sorteio < 0.075:
            return "blindado"
        if sorteio > 0.96:
            return "bloco"
        opcoes = ["caixa", "besouro"]
        if tempo >= 8:
            opcoes.extend(("rover", "rover"))
        if tempo >= 30:
            opcoes.extend(("saltador", "saltador"))
        return self.rng.choice(opcoes)

    def atualizar(self, mundo, dt):
        self.mostrar_aviso = max(0.0, self.mostrar_aviso - dt)
        if self.corredor_ocupado(mundo.entidades, mundo.jogador):
            return
        if self.pendente:
            self.aviso -= dt
            if self.aviso <= 0:
                mundo.entidades.append(
                    Entidade(self.pendente, x=dificuldade(mundo.tempo)["entrada"])
                )
                if mundo.tempo >= 35 and mundo.tempo - self.ultimo_boss >= 35:
                    self.boss_proximo = True
                self.historico.append((mundo.tempo, self.pendente))
                mundo.eventos.append(("aviao",))
                self.pendente = None
                self.espera = dificuldade(mundo.tempo)["intervalo"]
            return
        self.espera -= dt
        if self.espera > 0:
            return
        tipo = "boss" if self.boss_proximo else self.escolher(mundo.tempo)
        self.ultima = tipo
        if tipo.startswith("aviao"):
            self.pendente = tipo
            self.aviso = 0.8 if not self.avisou_avioes else 0.0
            if not self.avisou_avioes:
                self.avisou_avioes = True
                self.mostrar_aviso = 3.0
                mundo.eventos.append(("alerta",))
        else:
            if tipo == "boss":
                self.boss_proximo = False
                self.ultimo_boss = mundo.tempo
                mundo.eventos.append(("fase",))
            mundo.entidades.append(Entidade(tipo, x=dificuldade(mundo.tempo)["entrada"]))
            self.historico.append((mundo.tempo, tipo))
            self.espera = dificuldade(mundo.tempo)["intervalo"]


class Mundo:
    def __init__(self, semente=None):
        self.rng = random.Random(semente)
        self.jogador = Jogador()
        self.diretor = Diretor(self.rng)
        self.entidades = []
        self.tempo = self.distancia = self.bonus = 0
        self.moedas = self.eliminados = self.bosses = 0
        self.estado = "INICIO"
        self.efeitos = []
        self.eventos = []
        self.item_em = 7.0
        self.fase = 0
        self.transicao = 0.0
        self.dano_em = 0.0
        self.recompensa_recebida = False
        self.transformacao_sorteada = False
        self.transformado = False
        self.transformacao_em = 0.0
        self.avioes_evitados = 0
        self.colisoes = 0
        self.tempo_alta_velocidade = 0.0

    @property
    def pontos(self):
        return int(self.distancia / 15) + int(self.tempo * 2) + int(self.bonus)

    def efeito(self, tipo, pos, legenda="", cor=(89, 221, 255)):
        self.efeitos.append(
            {
                "tipo": tipo,
                "x": float(pos[0]),
                "y": float(pos[1]),
                "vida": 0.7,
                "legenda": legenda,
                "cor": cor,
            }
        )

    def coletar(self, entidade):
        entidade.vivo = False
        premio = {"moeda": 20, "escudo": 50, "varinha": 80}[entidade.tipo]
        self.bonus += premio
        self.moedas += 5 if entidade.tipo == "moeda" else 2
        if entidade.tipo == "escudo":
            self.jogador.escudo = True
        self.efeito(
            "magia" if entidade.tipo == "varinha" else "recompensa",
            entidade.rect.center,
            f"+{premio}",
        )
        self.eventos.append(("magia" if entidade.tipo == "varinha" else "coleta",))

    def sofrer_dano(self, entidade):
        p = self.jogador
        self.colisoes += 1
        entidade.atingiu_jogador = True
        if p.invulneravel > 0:
            return
        if p.escudo:
            p.escudo = False
            p.invulneravel = 1.2
            if entidade.tipo != "boss":
                entidade.vivo = False
            else:
                entidade.x = 1000
                entidade.imunidade = 0.25
            self.efeito("escudo", p.rect.center, "ESCUDO")
            self.eventos.append(("escudo",))
        else:
            self.estado = "DANO"
            self.dano_em = 0.48
            self.efeito("dano", p.rect.center, "IMPACTO", (255, 89, 124))
            self.eventos.append(("dano",))

    def atualizar(self, dt):
        # Chamado em passos fixos de 1/120s; protecao para chamadas externas.
        if dt < 0 or dt > 0.05:
            raise ValueError("Use passos de simulacao de ate 50ms")
        if self.estado == "TRANSFORMACAO":
            self.transformacao_em = max(0.0, self.transformacao_em - dt)
            if self.transformacao_em <= 0:
                self.transformado = True
                self.jogador.invulneravel = max(self.jogador.invulneravel, 0.8)
                self.estado = "JOGANDO"
            return
        if self.estado not in ("JOGANDO", "DANO"):
            return
        for fx in self.efeitos:
            fx["vida"] -= dt
            fx["y"] -= 30 * dt
        self.efeitos = [fx for fx in self.efeitos if fx["vida"] > 0]
        if self.estado == "DANO":
            self.dano_em -= dt
            if self.dano_em <= 0:
                self.estado = "GAMEOVER"
            return
        self.tempo += dt
        # Uma unica tentativa de 60% aos 45s, sem depender do FPS.
        if self.tempo >= 45 and not self.transformacao_sorteada:
            self.transformacao_sorteada = True
            if self.rng.random() < 0.6:
                self.estado = "TRANSFORMACAO"
                self.transformacao_em = 1.6
                self.eventos.append(("transformacao",))
                return
        config = dificuldade(self.tempo)
        self.transicao = max(0, self.transicao - dt)
        if config["fase"] != self.fase:
            self.fase = config["fase"]
            self.transicao = 2.5
            self.eventos.append(("fase",))
        self.distancia += config["velocidade"] * dt
        if config["velocidade"] >= VELOCIDADE_MAXIMA * 0.8:
            self.tempo_alta_velocidade += dt
        p = self.jogador
        if p.no_chao and p.y < CHAO_Y - p.altura - 0.1:
            p.no_chao = any(
                e.vivo
                and e.tipo == "bloco"
                and abs(p.rect.bottom - e.rect.top) <= 2
                and p.rect.right > e.rect.left
                and p.rect.left < e.rect.right
                for e in self.entidades
            )
        anterior = p.rect
        p.atualizar(dt)
        for e in self.entidades:
            if not e.vivo:
                continue
            e.atualizar(dt, config)
            if e.aviao and not e.contado and e.rect.right < p.rect.left:
                e.contado = True
                if not e.atingiu_jogador:
                    self.avioes_evitados += 1
            if e.tipo == "bloco":
                # Usado continua solido; so a recompensa e concedida uma vez.
                face = contato_vertical_bloco(p, anterior, e)
                if face == "baixo":
                    p.y = e.rect.bottom - 4
                    p.velocidade_y = 50
                    p.no_chao = False
                    if not e.usado:
                        e.usado = True
                        self.bonus += 50
                        self.moedas += 5
                        self.efeito("recompensa", e.rect.midtop, "+50 / MOEDA")
                        self.eventos.append(("bloco",))
                elif face == "cima":
                    p.y = e.rect.top - 70
                    p.velocidade_y = 0
                    p.no_chao = True
                elif p.rect.colliderect(e.rect):
                    # Entrada lateral durante o salto: impede atravessar a quina.
                    p.y = e.rect.bottom - 4
                    p.velocidade_y = max(50, p.velocidade_y)
                    p.no_chao = False
                continue
            if e.tipo in ("moeda", "escudo", "varinha"):
                if p.rect.colliderect(e.rect):
                    self.coletar(e)
                continue
            if e.imunidade > 0:
                continue
            if pisao(p, anterior, e):
                e.vida -= 1
                e.vivo = e.vida > 0
                premio = (250 if not e.vivo else 15) if e.tipo == "boss" else TIPOS[e.tipo][3]
                if not e.vivo:
                    self.eliminados += 1
                    if e.tipo == "boss":
                        self.bosses += 1
                self.bonus += premio
                p.y = e.rect.top - 70
                p.velocidade_y = REBOTE
                p.no_chao = False
                self.efeito("pisao", e.rect.center, f"+{premio}")
                self.efeitos[-1]["sprite"] = ("blindado" if e.tipo == "boss" else e.tipo) + "_0"
                self.eventos.append(("pisao",))
                if e.vivo:
                    # O recuo devolve tempo de aterrissar antes da investida seguinte.
                    e.x = max(900, config["entrada"])
                    e.imunidade = 0.25
                    e.anterior = e.rect
            elif p.rect.colliderect(e.rect):
                self.sofrer_dano(e)
                if self.estado == "DANO":
                    break
        self.entidades = [e for e in self.entidades if e.vivo and e.rect.right > -60]
        if self.estado == "JOGANDO":
            self.diretor.atualizar(self, dt)
            self.item_em -= dt
            if self.item_em <= 0:
                tipo = self.rng.choices(("moeda", "escudo", "varinha"), (70, 20, 10))[0]
                self.entidades.append(Entidade(tipo, x=1100))
                self.item_em = self.rng.uniform(9, 15)
        # Event stream e efeitos tem tamanho limitado; diretor guarda so ultimas ocorrencias.
        self.diretor.historico = self.diretor.historico[-50:]
        self.eventos = self.eventos[-64:]

    def registrar(self, dados):
        if self.recompensa_recebida:
            return
        self.recompensa_recebida = True
        dados["recorde"] = max(numero(dados.get("recorde")), self.pontos)
        dados["tempo_recorde"] = max(numero(dados.get("tempo_recorde")), int(self.tempo))
        dados["distancia_recorde"] = max(
            numero(dados.get("distancia_recorde")), int(self.distancia / 15)
        )
        dados["moedas"] = numero(dados.get("moedas")) + self.moedas
        salvar_dados(dados)
