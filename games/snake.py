"""Snake arcade: tres fases, arena progressiva e transicoes seguras."""

import json
import math
import os
import random
import sys
from collections import deque
from pathlib import Path

import pygame

from games.audio import AudioArcade

LARGURA, ALTURA, FPS = 1000, 650, 60
TAMANHO, TOPO = 25, 100
COLUNAS, LINHAS = 40, 22
PASSO_SIMULACAO = 1 / 120
DIRECOES = ((1, 0), (-1, 0), (0, 1), (0, -1))
BRANCO = (238, 248, 255)
VERDE = (83, 243, 158)
DOURADO = (255, 214, 103)
VERMELHO = (255, 103, 124)
FASES = (
    {
        "nome": "INICIANTE",
        "meta": 10,
        "limites": (0, 0, 40, 22),
        "velocidade": 6.0,
        "cor": (89, 221, 255),
    },
    {
        "nome": "INTERMEDIARIA",
        "meta": 25,
        "limites": (2, 1, 38, 21),
        "velocidade": 8.0,
        "cor": (177, 139, 255),
    },
    {
        "nome": "AVANCADA",
        "meta": 45,
        "limites": (4, 2, 36, 20),
        "velocidade": 10.0,
        "cor": (255, 89, 124),
    },
)
# Blocos pequenos, separados por corredores largos e sem becos fechados.
OBSTACULOS = (
    frozenset(),
    frozenset({(11, 7), (12, 7), (27, 14), (28, 14)}),
    frozenset(
        {
            (11, 7),
            (12, 7),
            (27, 14),
            (28, 14),
            (27, 7),
            (28, 7),
            (11, 14),
            (12, 14),
            (19, 10),
            (20, 10),
        }
    ),
)
ARQUIVO = (
    (
        Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "EngenhariaArcade"
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    / "dados"
    / "snake_progresso.json"
)


def carregar_dados():
    try:
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        if not isinstance(dados, dict):
            dados = {}
        for k in ("recorde", "moedas"):
            try:
                dados[k] = max(0, int(dados.get(k, 0)))
            except (ValueError, TypeError, OverflowError):
                dados[k] = 0
        return dados
    except (OSError, ValueError, TypeError, AttributeError, OverflowError):
        return {"recorde": 0, "moedas": 0}


def salvar_dados(dados):
    try:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        temporario = ARQUIVO.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, indent=4), encoding="utf-8")
        temporario.replace(ARQUIVO)
    except OSError as erro:
        print("Erro ao salvar Snake:", erro)


def dentro(pos, limites):
    x, y = pos
    esquerda, topo, direita, baixo = limites
    return esquerda <= x < direita and topo <= y < baixo


def nova_comida(jogo, gerador=random):
    # Frutas ja nascem na arena futura e nunca em obstaculos anunciados.
    limites = FASES[jogo["fase"]]["limites"]
    ocupadas = set(jogo["cobra"]) | set(OBSTACULOS[jogo["fase"]])
    livres = [
        (x, y)
        for x in range(limites[0], limites[2])
        for y in range(limites[1], limites[3])
        if (x, y) not in ocupadas
    ]
    return gerador.choice(livres) if livres else None


CHANCE_ENGRENAGEM = 0.35
CHANCE_SP_POR_PARTIDA = 0.20


def gerar_alimento(jogo):
    jogo["comida"] = nova_comida(jogo, jogo["_rng"])
    primeira = jogo["alimentos_gerados"] == 0
    jogo["alimentos_gerados"] += 1
    if primeira and jogo["sp_sorteado"]:
        jogo["comida_tipo"] = "spfc"
    else:
        jogo["comida_tipo"] = "engrenagem" if jogo["_rng"].random() < CHANCE_ENGRENAGEM else "fruta"


def nova_partida(gerador=None):
    gerador = gerador or random.Random()
    jogo = {
        "cobra": [(20, 11), (19, 11), (18, 11)],
        "direcao": (1, 0),
        "proxima_direcao": (1, 0),
        "fila_direcoes": deque(),
        "tempo_simulacao": 0.0,
        "pontos": 0,
        "estado": "INICIO",
        "fase": 0,
        "limites": FASES[0]["limites"],
        "obstaculos": set(),
        "aviso": 0.0,
        "passo_borda": 0.0,
        "contagem": 0.0,
        "velocidade": FASES[0]["velocidade"],
        "acumulador": 0.0,
        "recompensa_recebida": False,
        "_rng": gerador,
        "sp_sorteado": gerador.random() < CHANCE_SP_POR_PARTIDA,
        "alimentos_gerados": 0,
        "engrenagens": 0,
        "sp_coletado": False,
    }
    gerar_alimento(jogo)
    return jogo


def solicitar_direcao(jogo, nova):
    """Guarda duas curvas; valida contra a ultima intencao, nao so a cabeca."""
    if jogo["estado"] != "JOGANDO" or nova not in DIRECOES:
        return False
    fila = jogo["fila_direcoes"]
    referencia = fila[-1] if fila else jogo["direcao"]
    if len(fila) >= 2 or nova == referencia or nova == (-referencia[0], -referencia[1]):
        return False
    fila.append(nova)
    jogo["proxima_direcao"] = fila[0]
    return True


def atualizar_arena(jogo, dt):
    alvo = FASES[jogo["fase"]]["limites"]
    jogo["velocidade"] = min(FASES[jogo["fase"]]["velocidade"], jogo["velocidade"] + dt * 0.65)
    if jogo["aviso"] > 0:
        jogo["aviso"] = max(0.0, jogo["aviso"] - dt)
        return
    cabeca = jogo["cobra"][0]
    # Reserva o corpo e tres passos de reacao na direcao atual e na curva pendente.
    protegidas = set(jogo["cobra"])
    for dx, dy in (jogo["direcao"], jogo["proxima_direcao"]):
        protegidas.update((cabeca[0] + dx * n, cabeca[1] + dy * n) for n in range(1, 4))
    # Inclui o trajeto real das duas curvas ja aceitas antes de fechar bordas/blocos.
    pos = cabeca
    for dx, dy in jogo["fila_direcoes"]:
        pos = (pos[0] + dx, pos[1] + dy)
        protegidas.add(pos)
    jogo["passo_borda"] += dt
    if jogo["passo_borda"] >= 0.45:
        jogo["passo_borda"] = 0.0
        limites = jogo["limites"]
        # Fecha somente uma faixa de uma celula por vez; faixas ocupadas esperam.
        for indice in range(4):
            if limites[indice] == alvo[indice]:
                continue
            candidato = list(limites)
            candidato[indice] += 1 if indice < 2 else -1
            candidato = tuple(candidato)
            if all(dentro(p, candidato) for p in protegidas if dentro(p, limites)):
                jogo["limites"] = candidato
                break
    # Cada bloco anunciado espera ate estar longe da cabeca e livre do corpo.
    for bloco in OBSTACULOS[jogo["fase"]] - jogo["obstaculos"]:
        distancia = abs(bloco[0] - cabeca[0]) + abs(bloco[1] - cabeca[1])
        if bloco not in protegidas and bloco != jogo["comida"] and distancia >= 5:
            jogo["obstaculos"].add(bloco)


def preparar_passo(jogo):
    """Fixa o destino visual ate a proxima fronteira de celula, sem saltos laterais."""
    if "direcao_passo" in jogo:
        return
    fila = jogo["fila_direcoes"]
    jogo["direcao"] = fila.popleft() if fila else jogo["proxima_direcao"]
    jogo["proxima_direcao"] = fila[0] if fila else jogo["direcao"]
    jogo["direcao_passo"] = jogo["direcao"]


def reposicionar_inicio_fase(jogo):
    """Volta ao centro preservando comprimento, itens e pontuacao acumulada."""
    x, y = 20, 11
    esquerda, _, direita, _ = FASES[jogo["fase"]]["limites"]
    esquerda += 1
    caminho = [(coluna, y) for coluna in range(x, esquerda - 1, -1)] + [
        (coluna, y + 1) for coluna in range(esquerda, direita)
    ]
    jogo["cobra"] = caminho[: len(jogo["cobra"])]
    jogo["direcao"] = jogo["proxima_direcao"] = (1, 0)
    jogo["fila_direcoes"].clear()
    jogo["acumulador"] = 0.0
    jogo.pop("cobra_anterior", None)
    jogo.pop("direcao_passo", None)


def mover(jogo):
    jogo["cobra_anterior"] = list(jogo["cobra"])
    preparar_passo(jogo)
    jogo.pop("direcao_passo")
    fila = jogo["fila_direcoes"]
    dx, dy = jogo["direcao"]
    x, y = jogo["cobra"][0]
    cabeca = (x + dx, y + dy)
    comeu = cabeca == jogo["comida"]
    corpo = jogo["cobra"] if comeu else jogo["cobra"][:-1]
    if not dentro(cabeca, jogo["limites"]) or cabeca in corpo or cabeca in jogo["obstaculos"]:
        jogo["estado"] = "GAMEOVER"
        fila.clear()
        return
    jogo["cobra"].insert(0, cabeca)
    if not comeu:
        jogo["cobra"].pop()
        return
    jogo["pontos"] += 1
    if jogo.get("comida_tipo") == "engrenagem":
        jogo["engrenagens"] += 1
    elif jogo.get("comida_tipo") == "spfc":
        jogo["sp_coletado"] = True
    if jogo["pontos"] >= 45:
        jogo["estado"] = "VITORIA"
        fila.clear()
        jogo["comida"] = None
        return
    fase = 2 if jogo["pontos"] >= 25 else 1 if jogo["pontos"] >= 10 else 0
    if fase != jogo["fase"]:
        jogo["fase"] = fase
        jogo["estado"] = "TRANSICAO"
        jogo["contagem"] = 3.0
        jogo["acumulador"] = 0.0
        jogo["aviso"] = 1.5
        jogo["passo_borda"] = 0.0
        reposicionar_inicio_fase(jogo)
    gerar_alimento(jogo)
    if jogo["comida"] is None:
        jogo["estado"] = "VITORIA"


def finalizar(jogo, dados):
    if not jogo["recompensa_recebida"]:
        jogo["recompensa_recebida"] = True
        dados["recorde"] = max(dados["recorde"], jogo["pontos"])
        dados["moedas"] += jogo["pontos"]
        salvar_dados(dados)


def acao_interface(jogo, acao):
    """Acoes compartilhadas pelos botoes e atalhos de teclado."""
    if acao in ("jogar", "reiniciar"):
        jogo = nova_partida()
        jogo["estado"] = "JOGANDO"
    elif acao == "ajuda":
        jogo["estado"] = "AJUDA"
    elif acao == "skins":
        jogo["estado"] = "SKINS"
    elif acao == "mapas":
        jogo["estado"] = "MAPAS"
    elif acao in ("menu", "voltar"):
        jogo = nova_partida()
    elif acao == "pausar" and jogo["estado"] in ("JOGANDO", "TRANSICAO"):
        jogo["antes_pausa"] = jogo["estado"]
        jogo["estado"] = "PAUSADO"
    elif acao == "continuar" and jogo["estado"] == "PAUSADO":
        jogo["estado"] = jogo.pop("antes_pausa", "JOGANDO")
    return jogo


def atualizar(jogo, dt):
    """Simula a 120 Hz; passos de celula mantem as velocidades 6/8/10 originais."""
    if not math.isfinite(dt) or dt <= 0:
        return
    if jogo["estado"] == "TRANSICAO":
        restante = jogo["contagem"]
        jogo["contagem"] = max(0.0, restante - dt)
        if jogo["contagem"] > 1e-9:
            return
        jogo["contagem"] = 0.0
        jogo["estado"] = "JOGANDO"
        jogo["acumulador"] = jogo["tempo_simulacao"] = 0.0
        jogo.pop("cobra_anterior", None)
        jogo.pop("direcao_passo", None)
        dt = max(0.0, dt - restante)
    if jogo["estado"] != "JOGANDO":
        return
    jogo["tempo_simulacao"] += dt
    while jogo["tempo_simulacao"] + 1e-12 >= PASSO_SIMULACAO and jogo["estado"] == "JOGANDO":
        preparar_passo(jogo)
        jogo["tempo_simulacao"] = max(0.0, jogo["tempo_simulacao"] - PASSO_SIMULACAO)
        atualizar_arena(jogo, PASSO_SIMULACAO)
        jogo["acumulador"] += PASSO_SIMULACAO
        intervalo = 1 / jogo["velocidade"]
        if jogo["acumulador"] + 1e-12 >= intervalo:
            jogo["acumulador"] = max(0.0, jogo["acumulador"] - intervalo)
            mover(jogo)
            if jogo["estado"] == "JOGANDO":
                preparar_passo(jogo)
    if jogo["estado"] != "JOGANDO":
        restante = jogo["tempo_simulacao"]
        jogo["tempo_simulacao"] = 0.0
        if jogo["estado"] == "TRANSICAO" and restante > 1e-12:
            atualizar(jogo, restante)


def jogar_snake(tela, relogio):
    # O menu externo recebe de volta sua resolucao e flags originais.
    tamanho_original = tela.get_size()
    flags_originais = tela.get_flags()
    try:
        tela = pygame.display.set_mode(tamanho_original, pygame.RESIZABLE)
        return _executar_snake(tela, relogio)
    finally:
        pygame.display.set_mode(tamanho_original, flags_originais)


def _executar_snake(tela, relogio):
    from games.achievements import obter_conquistas
    from games.achievements_ui import Notificacoes
    from games.records import Recorde
    from games.snake_skins import SKINS, disponivel, selecionada
    from games.snake_visual import VisualSnake, botoes, mouse_logico

    conquistas = obter_conquistas()
    from games.session_stats import SessaoPartida

    sessao = SessaoPartida(conquistas, "snake")
    notificacoes = Notificacoes(conquistas)
    dados, jogo = carregar_dados(), nova_partida()
    visual = VisualSnake()
    audio = AudioArcade()
    recorde = Recorde()
    logica = pygame.Surface((LARGURA, ALTURA))
    tempo, dt = 0.0, 1 / FPS
    mostrar_fps = False
    fps_medido, amostra_fps, quadros_fps = 0.0, 0.0, 0
    direcoes = {
        pygame.K_UP: (0, -1),
        pygame.K_w: (0, -1),
        pygame.K_DOWN: (0, 1),
        pygame.K_s: (0, 1),
        pygame.K_LEFT: (-1, 0),
        pygame.K_a: (-1, 0),
        pygame.K_RIGHT: (1, 0),
        pygame.K_d: (1, 0),
    }

    def aplicar_acao(jogo_atual, acao):
        if acao in ("jogar", "reiniciar", "menu", "voltar"):
            sessao.finalizar(
                pontos=jogo_atual["pontos"],
                moedas=jogo_atual["pontos"],
                morte=jogo_atual["estado"] == "GAMEOVER",
                vitoria=jogo_atual["estado"] == "VITORIA",
            )
        if acao.startswith("mapa_"):
            dados["mapa_visual"] = int(acao[5:])
            salvar_dados(dados)
            audio.tocar("clique")
            return jogo_atual
        if acao.startswith("skin_"):
            skin = acao[5:]
            if disponivel(skin, dados["recorde"]):
                dados["skin"] = skin
                salvar_dados(dados)
                audio.tocar("clique")
            return jogo_atual
        if acao in ("jogar", "reiniciar", "menu") and jogo_atual["pontos"] > 0:
            finalizar(jogo_atual, dados)
        resultado = acao_interface(jogo_atual, acao)
        if acao in ("jogar", "reiniciar"):
            sessao.iniciar()
            recorde.iniciar(dados["recorde"])
            conquistas.evento("snake_inicio", skin=selecionada(dados), disponiveis=list(SKINS))
        audio.tocar(
            {
                "jogar": "inicio",
                "reiniciar": "inicio",
                "pausar": "pausa",
                "continuar": "continuar",
                "menu": "voltar",
                "voltar": "voltar",
            }.get(acao, "clique")
        )
        return resultado

    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                sessao.finalizar(
                    pontos=jogo["pontos"],
                    moedas=jogo["pontos"],
                    morte=jogo["estado"] == "GAMEOVER",
                    vitoria=jogo["estado"] == "VITORIA",
                )
                if jogo["pontos"] > 0:
                    finalizar(jogo, dados)
                salvar_dados(dados)
                return False
            if evento.type == pygame.WINDOWFOCUSLOST and jogo["estado"] in ("JOGANDO", "TRANSICAO"):
                jogo = aplicar_acao(jogo, "pausar")
            if evento.type == pygame.VIDEORESIZE:
                tela = pygame.display.set_mode(
                    (max(320, evento.w), max(240, evento.h)), pygame.RESIZABLE
                )
                continue
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                pos = mouse_logico(evento.pos, tela.get_size())
                if jogo["estado"] == "JOGANDO" and pygame.Rect(655, 45, 32, 32).collidepoint(pos):
                    conquistas.evento("future")
                for acao, rect in botoes(jogo["estado"]).items():
                    if rect.collidepoint(pos):
                        if acao == "arcade":
                            salvar_dados(dados)
                            return True
                        jogo = aplicar_acao(jogo, acao)
                        break
            if evento.type != pygame.KEYDOWN:
                continue
            estado = jogo["estado"]
            if evento.key == pygame.K_F3:
                mostrar_fps = not mostrar_fps
                continue
            if evento.key == pygame.K_m:
                audio.alternar()
                continue
            if evento.key == pygame.K_ESCAPE:
                if estado == "INICIO":
                    salvar_dados(dados)
                    return True
                if estado in ("AJUDA", "SKINS", "MAPAS"):
                    jogo = aplicar_acao(jogo, "voltar")
                elif estado == "PAUSADO":
                    jogo = aplicar_acao(jogo, "continuar")
                elif estado in ("JOGANDO", "TRANSICAO"):
                    jogo = aplicar_acao(jogo, "pausar")
                else:
                    jogo = aplicar_acao(jogo, "menu")
            elif evento.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_p):
                if estado in ("INICIO", "GAMEOVER", "VITORIA") and evento.key != pygame.K_p:
                    jogo = aplicar_acao(jogo, "jogar")
                elif estado in ("JOGANDO", "TRANSICAO"):
                    jogo = aplicar_acao(jogo, "pausar")
                elif estado == "PAUSADO":
                    jogo = aplicar_acao(jogo, "continuar")
            elif evento.key in direcoes:
                if not getattr(evento, "repeat", False):
                    solicitar_direcao(jogo, direcoes[evento.key])

        if jogo["estado"] in ("JOGANDO", "TRANSICAO", "INICIO", "VITORIA"):
            tempo += dt
        pontos_antes, fase_antes, estado_antes = jogo["pontos"], jogo["fase"], jogo["estado"]
        contagem_antes = math.ceil(jogo["contagem"])
        atualizar(jogo, dt)
        if jogo["pontos"] > pontos_antes:
            audio.tocar("comida")
        if jogo["fase"] != fase_antes:
            audio.tocar("fase")
        elif jogo["estado"] == "TRANSICAO" and 0 < math.ceil(jogo["contagem"]) < contagem_antes:
            audio.tocar("contagem")
        if jogo["estado"] != estado_antes and jogo["estado"] in ("GAMEOVER", "VITORIA"):
            audio.tocar("vitoria" if jogo["estado"] == "VITORIA" else "derrota")
        recorde.atualizar(jogo["pontos"], jogo["estado"], dt, audio)
        if jogo["estado"] in ("GAMEOVER", "VITORIA"):
            sessao.finalizar(
                pontos=jogo["pontos"],
                moedas=jogo["pontos"],
                morte=jogo["estado"] == "GAMEOVER",
                vitoria=jogo["estado"] == "VITORIA",
            )
            finalizar(jogo, dados)
        conquistas.evento(
            "snake",
            pontos=jogo["pontos"],
            comprimento=len(jogo["cobra"]),
            engrenagens=jogo["engrenagens"],
            sp=jogo["sp_coletado"],
            vitoria=jogo["estado"] == "VITORIA",
            fase=jogo["fase"],
        )
        jogo["visual_tempo"] = tempo
        pos_mouse = mouse_logico(pygame.mouse.get_pos(), tela.get_size())
        visual.desenhar(logica, jogo, dados, tempo, pos_mouse, FASES, OBSTACULOS)
        recorde.desenhar(logica, jogo["estado"], compacto=True)
        visual.texto(
            logica, audio.legenda, (943, 60) if jogo["estado"] == "JOGANDO" else (920, 632), 1
        )
        notificacoes.atualizar(dt, audio.ativo)
        notificacoes.desenhar(logica)
        if mostrar_fps:
            pygame.draw.rect(logica, (5, 12, 28), (12, 112, 174, 24))
            visual.texto(logica, f"FPS {fps_medido:.0f} // F3", (99, 124), 1)
        visual.apresentar(logica, tela)
        pygame.display.flip()
        tempo_quadro = max(relogio.tick(FPS) / 1000.0, 0.0)
        amostra_fps += tempo_quadro
        quadros_fps += 1
        if amostra_fps >= 0.5:
            fps_medido = quadros_fps / amostra_fps
            amostra_fps, quadros_fps = 0.0, 0
        dt = tempo_quadro
