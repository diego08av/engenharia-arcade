"""Controle e apresentacao do modo Rumo ao Diploma."""

import math

import pygame

from games.audio import AudioArcade
from games.city_adventure_model import FRASES, MATERIAS, Aventura
from games.city_model import salvar_dados
from games.city_visual import ASSETS, AZUL, BRANCO, ROXO, Sons, mouse_logico
from games.records import Recorde


def pose_aventura(jogo):
    """Animacao ligada a movimento real, nunca apenas ao tempo da partida."""
    if jogo.estado != "JOGANDO" or jogo.contagem > 0:
        return "heroi_parado"
    if not jogo.no_chao:
        return "heroi_pular" if jogo.vy < -10 else "heroi_cair"
    return "heroi_passo_" + str(int(jogo.animacao) % 4) if jogo.andando else "heroi_parado"


class VisualAventura:
    def __init__(self, visual):
        self.visual = visual
        self.fundos = [
            pygame.transform.scale(
                pygame.image.load(str(ASSETS / f"fundos/periodo_{i:02d}.png")).convert(),
                (1000, 650),
            )
            for i in range(1, 11)
        ]
        self.herois = {}
        for nome in (
            "heroi_parado",
            "heroi_pular",
            "heroi_cair",
            "heroi_passo_0",
            "heroi_passo_1",
            "heroi_passo_2",
            "heroi_passo_3",
        ):
            img = visual.sprite(nome, 68, 60)
            self.herois[nome, 1] = img
            self.herois[nome, -1] = pygame.transform.flip(img, True, False)

    def desenhar(self, tela, jogo, mouse):
        v = self.visual
        if jogo.estado in ("PAUSADO", "GAMEOVER"):
            pausa = jogo.estado == "PAUSADO"
            v.menus_ilustrados.desenhar(tela, "city_pausa" if pausa else "city_morte", mouse)
            v.texto(
                tela,
                f"PERIODO {jogo.periodo}/10 // {jogo.pontos} PONTOS",
                (500, 234 if pausa else 265),
                2,
            )
            if not pausa:
                v.texto(
                    tela,
                    f"{jogo.moedas} MOEDAS // {MATERIAS[jogo.periodo - 1]}",
                    (500, 310),
                    2,
                    ROXO,
                )
            return
        fundo = self.fundos[jogo.periodo - 1]
        cor = jogo.config.cor
        tela.blit(fundo, (-int(jogo.x * 0.04) % 1000 - 1000, 0))
        tela.blit(fundo, (-int(jogo.x * 0.04) % 1000, 0))
        camera = max(0.0, min(jogo.comprimento - 1000, jogo.x - 350))
        for i, r in enumerate(jogo.solidos):
            if jogo.frageis.get(i, 0) < 0:
                continue
            rect = r.move(-round(camera), 0)
            if rect.right < 0 or rect.left > 1000:
                continue
            if i == 0:
                pygame.draw.rect(tela, (10, 23, 45), rect)
                pygame.draw.line(tela, cor, (0, 550), (1000, 550), 3)
                for x in range(-int(camera) % 48 - 48, 1000, 48):
                    pygame.draw.line(tela, (27, 51, 79), (x, 555), (x, 650))
            else:
                tela.blit(v.painel("botao", r.size), rect)
                pygame.draw.line(tela, cor, rect.topleft, rect.topright, 3)
                if i in jogo.moveis:
                    v.texto(tela, "< >", rect.center, 1, cor)
                if i in jogo.frageis:
                    pygame.draw.lines(
                        tela,
                        (255, 120, 150),
                        False,
                        [
                            (rect.x + 15, rect.y + 4),
                            (rect.x + 28, rect.y + 10),
                            (rect.x + 20, rect.y + 20),
                        ],
                        2,
                    )
                    if jogo.frageis[i] > 0.25:
                        pygame.draw.rect(tela, (255, 120, 150), rect, 2)
                if i in jogo.blocos:
                    v.texto(tela, "OK" if i in jogo.usados else "?", rect.center, 1, BRANCO)
        for r, velocidade in jogo.esteiras:
            rect = r.move(-round(camera), 0)
            if rect.right < 0 or rect.left > 1000:
                continue
            pygame.draw.rect(tela, (34, 65, 90), rect)
            for x in range(rect.left + int(jogo.tempo_fase * velocidade) % 24, rect.right, 24):
                sentido = 1 if velocidade > 0 else -1
                pygame.draw.lines(
                    tela,
                    cor,
                    False,
                    [(x, rect.y), (x + sentido * 5, rect.y + 4), (x, rect.y + 8)],
                    2,
                )
        for r in jogo.molas:
            rect = r.move(-round(camera), 0)
            pygame.draw.rect(tela, (255, 177, 83), rect)
            pygame.draw.lines(
                tela,
                (255, 238, 182),
                False,
                [
                    (rect.x, rect.y),
                    (rect.x + 10, rect.y + 5),
                    (rect.x + 20, rect.y),
                    (rect.x + 30, rect.y + 5),
                    (rect.right, rect.y),
                ],
                2,
            )
        for r, offset in jogo.lasers:
            rect = r.move(-round(camera), 0)
            ativo = jogo.laser_ativo(offset)
            aviso = (jogo.tempo_fase + offset) % 3.2 >= 1.05
            pygame.draw.rect(tela, (87, 34, 61), rect)
            if ativo:
                pygame.draw.rect(tela, (255, 76, 123), rect.inflate(-4, 0))
                pygame.draw.line(
                    tela, (255, 225, 230), (rect.centerx, rect.top), (rect.centerx, rect.bottom), 3
                )
            elif aviso:
                v.texto(tela, "!", rect.center, 2, (255, 203, 112))
        for r, vento in jogo.ventos:
            for n in range(5):
                x = int(r.x - camera + (jogo.tempo_fase * vento + n * 55) % r.w)
                y = 235 + n * 43
                if -20 < x < 1020:
                    pygame.draw.line(
                        tela, (120, 157, 191), (x, y), (x + (12 if vento > 0 else -12), y), 1
                    )
        for x, y in jogo.escudos:
            if -30 < x - camera < 1030:
                v.icone(tela, "escudo", (round(x - camera), y), 30)
        for x, y in jogo.coletaveis:
            if -25 < x - camera < 1025:
                v.icone(
                    tela,
                    "moeda",
                    (round(x - camera), round(y + math.sin(jogo.tempo * 4 + x) * 3)),
                    22,
                )
        for robo in jogo.robos:
            if robo.vivo and -60 < robo.x - camera < 1060:
                v.icone(
                    tela,
                    "besouro_" + str(int(jogo.tempo * 7) % 2),
                    (round(robo.x - camera + 17), 533),
                    40,
                    34,
                )
        # Interpolacao de apresentacao; simulacao e colisoes permanecem em passos fixos.
        alpha = min(1.0, jogo.acumulador * 120)
        px = jogo.anterior[0] + (jogo.x - jogo.anterior[0]) * alpha
        py = jogo.anterior[1] + (jogo.y - jogo.anterior[1]) * alpha
        nome = pose_aventura(jogo)
        img = self.herois[nome, jogo.direcao]
        destino = img.get_rect(midbottom=(round(px - camera + 17), round(py + 54)))
        if not (jogo.invulneravel > 0 and int(jogo.invulneravel * 12) % 2):
            tela.blit(img, destino)
        if jogo.escudo:
            pygame.draw.rect(tela, AZUL, destino.inflate(8, 6), 1)
        gx = round(jogo.comprimento - 110 - camera)
        pygame.draw.rect(tela, AZUL, (gx, 370, 8, 180))
        pygame.draw.polygon(tela, ROXO, ((gx + 8, 370), (gx + 88, 390), (gx + 8, 415)))
        v.texto(tela, "DIPLOMA" if jogo.periodo == 10 else "APROVADO", (gx + 40, 350), 1)
        pygame.draw.rect(tela, (6, 13, 32), (0, 0, 1000, 95))
        v.texto(tela, f"{jogo.periodo}/10 // {MATERIAS[jogo.periodo - 1]}", (285, 25), 2, AZUL)
        v.texto(tela, f"{jogo.pontos} PTS // {jogo.moedas} MOEDAS", (755, 25), 2)
        v.texto(tela, jogo.config.nome + " // " + FRASES[jogo.periodo - 1], (500, 61), 1, cor)
        v.texto(tela, "A/D OU SETAS: MOVER // ESPACO/W/CIMA: PULAR // ESC: PAUSA", (500, 619), 1)
        if jogo.contagem > 0:
            v.texto(tela, f"PERIODO {jogo.periodo} DESBLOQUEADO", (500, 220), 3, AZUL)
            v.texto(tela, str(max(1, math.ceil(jogo.contagem))), (500, 280), 5)
        if jogo.tempo_fase < 5:
            pygame.draw.rect(tela, (7, 16, 36), (65, 105, 870, 40))
            v.texto(tela, jogo.config.dica, (500, 125), 1, cor)
        if jogo.estado == "VITORIA":
            rect = pygame.Rect(110, 145, 780, 380)
            tela.blit(v.painel("painel", rect.size), rect)
            v.texto(tela, "MISSAO CONCLUIDA", (500, 209), 4, AZUL)
            v.texto(tela, "10 PERIODOS. AGORA SO FALTA O CREA!", (500, 278), 2, ROXO)
            v.texto(tela, f"{jogo.pontos} PONTOS // {jogo.moedas} MOEDAS", (500, 329), 2)
            v.icone(tela, "engrenagem" if "engrenagem" in v.sprites else "moeda", (500, 383), 46)
            for nome, rect in botoes_aventura("VITORIA").items():
                v.botao(
                    tela,
                    rect,
                    "JOGAR NOVAMENTE" if nome == "reiniciar" else "MENU PRINCIPAL",
                    mouse,
                )


def botoes_aventura(estado):
    if estado == "VITORIA":
        return {"reiniciar": pygame.Rect(210, 442, 280, 48), "menu": pygame.Rect(510, 442, 280, 48)}
    from games.city_visual import botoes

    return botoes(estado) if estado in ("PAUSADO", "GAMEOVER") else {}


def jogar_aventura(tela, relogio, visual, dados, som_ativo=True):
    from games.achievements import obter_conquistas
    from games.achievements_ui import Notificacoes

    conquistas = obter_conquistas()
    from games.session_stats import SessaoPartida

    sessao = SessaoPartida(conquistas, "city_aventura")
    sessao.iniciar()
    notificacoes = Notificacoes(conquistas)
    conquistas.evento("aventura_inicio")
    jogo, arte, sons, audio, recorde = (
        Aventura(),
        VisualAventura(visual),
        Sons(),
        AudioArcade(),
        Recorde(),
    )
    recorde.iniciar(dados.get("aventura_recorde", 0))
    logica = pygame.Surface((1000, 650))

    def registrar():
        sessao.finalizar(
            pontos=jogo.pontos,
            moedas=jogo.moedas,
            abates=jogo.eliminados,
            morte=jogo.estado == "GAMEOVER",
            vitoria=jogo.estado == "VITORIA",
        )
        if not jogo.registrado:
            conquistas.evento(
                "aventura_fim",
                moedas=jogo.moedas,
                eliminados=jogo.eliminados,
                vitoria=jogo.estado == "VITORIA",
            )
        jogo.registrar(dados)
        salvar_dados(dados)

    while True:
        dt = min(relogio.tick(60) / 1000.0, 0.1)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                registrar()
                return False
            if evento.type == pygame.VIDEORESIZE:
                tela = pygame.display.set_mode(
                    (max(400, evento.w), max(260, evento.h)), pygame.RESIZABLE
                )
            if evento.type == pygame.WINDOWFOCUSLOST and jogo.estado == "JOGANDO":
                jogo.estado = "PAUSADO"
            acao = None
            if evento.type == pygame.KEYDOWN:
                if evento.key in (pygame.K_ESCAPE, pygame.K_p):
                    acao = (
                        "continuar"
                        if jogo.estado == "PAUSADO"
                        else "pausar"
                        if jogo.estado == "JOGANDO"
                        else "menu"
                    )
                elif evento.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    jogo.pedir_pulo()
                elif evento.key == pygame.K_m:
                    som_ativo = not som_ativo
                    dados["som"] = som_ativo
                    salvar_dados(dados)
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                pos = mouse_logico(evento.pos, tela.get_size())
                acao = next(
                    (n for n, r in botoes_aventura(jogo.estado).items() if r.collidepoint(pos)),
                    None,
                )
            if acao == "menu":
                registrar()
                return True
            if acao == "reiniciar":
                registrar()
                jogo = Aventura()
                sessao.iniciar()
                conquistas.evento("aventura_inicio")
                recorde.iniciar(dados.get("aventura_recorde", 0))
            if acao in ("pausar", "continuar"):
                jogo.estado = "PAUSADO" if acao == "pausar" else "JOGANDO"
                jogo.acumulador = 0.0
        teclas = pygame.key.get_pressed()
        eixo = int(teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) - int(
            teclas[pygame.K_LEFT] or teclas[pygame.K_a]
        )
        jogo.atualizar(dt, eixo)
        conquistas.evento(
            "aventura",
            periodo=jogo.periodo,
            moedas=jogo.moedas,
            mecanicas=jogo.mecanicas_usadas,
            vitoria=jogo.estado == "VITORIA",
        )
        if jogo.estado in ("VITORIA", "GAMEOVER") and not jogo.registrado:
            registrar()
        sons.tocar(jogo.eventos, som_ativo)
        jogo.eventos.clear()
        audio.ativo = som_ativo
        recorde.atualizar(jogo.pontos, jogo.estado, dt, audio)
        arte.desenhar(logica, jogo, mouse_logico(pygame.mouse.get_pos(), tela.get_size()))
        recorde.desenhar(logica, jogo.estado, compacto=True)
        notificacoes.atualizar(dt, som_ativo)
        notificacoes.desenhar(logica)
        visual.apresentar(logica, tela)
        pygame.display.flip()
