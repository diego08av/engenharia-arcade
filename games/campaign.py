"""Navegacao da campanha, retomada de checkpoints e integracao com o arcade."""

import pygame

from games.achievements import obter_conquistas
from games.achievements_ui import Notificacoes
from games.audio import AudioArcade
from games.campaign_levels import FASES
from games.campaign_model import Campanha
from games.campaign_progress import ProgressoCampanha
from games.campaign_visual import VisualCampanha, areas_mapa
from games.city_model import salvar_dados
from games.city_visual import ASSETS, Sons, mouse_logico
from games.session_stats import SessaoPartida


def jogar_campanha(tela, relogio, visual, dados, som_ativo=True):
    progresso = ProgressoCampanha(dados)
    arte = VisualCampanha(visual)
    conquistas = obter_conquistas()
    avisos = Notificacoes(conquistas)
    audio = AudioArcade()
    sons = Sons()
    sessao = SessaoPartida(conquistas, "city_aventura")
    logica = pygame.Surface((1000, 650))
    jogo = None
    estado = "MAPA"
    selecionado = 1
    canal = pygame.mixer.Channel(1) if pygame.mixer.get_init() else None
    if canal:
        pygame.mixer.set_reserved(3)
    musica = None

    def salvar():
        if progresso.sujo:
            salvar_dados(dados)
            progresso.sujo = False

    def encerrar():
        if jogo is None or jogo.registrado:
            return
        jogo.registrado = True
        if jogo.estado == "GAMEOVER":
            registro = progresso.fase(jogo.periodo)
            registro["mortes"] = int(registro.get("mortes", 0)) + 1
        sessao.finalizar(
            pontos=jogo.pontos,
            moedas=jogo.moedas,
            abates=jogo.eliminados,
            morte=jogo.estado == "GAMEOVER",
            vitoria=jogo.estado == "RESULTADO" and jogo.periodo == 10,
        )
        dados["campanha_recorde"] = max(int(dados.get("campanha_recorde", 0)), jogo.pontos)
        progresso.sujo = True
        salvar()

    def iniciar(n):
        nonlocal jogo, estado, selecionado, musica
        if not progresso.liberada(n):
            audio.tocar("voltar")
            return
        encerrar()
        selecionado = n
        jogo = Campanha(n, progresso)
        estado = "JOGO"
        sessao.iniciar()
        conquistas.evento("aventura_inicio")
        if canal:
            try:
                musica = pygame.mixer.Sound(str(ASSETS / f"audio/campanha_{n:02d}.wav"))
                canal.set_volume(0.12)
                if som_ativo:
                    canal.play(musica, loops=-1)
            except pygame.error:
                musica = None

    try:
        while True:
            dt = min(relogio.tick(60) / 1000.0, 0.1)
            arte.atualizar(dt)
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    encerrar()
                    salvar()
                    return False
                if evento.type == pygame.VIDEORESIZE:
                    tela = pygame.display.set_mode(
                        (max(400, evento.w), max(260, evento.h)), pygame.RESIZABLE
                    )
                if evento.type == pygame.KEYDOWN and evento.key == pygame.K_m:
                    som_ativo = not som_ativo
                    dados["som"] = som_ativo
                    progresso.sujo = True
                    if canal:
                        canal.stop()
                        if som_ativo and musica:
                            canal.play(musica, loops=-1)
                    continue
                if estado == "MAPA":
                    if evento.type == pygame.KEYDOWN:
                        if evento.key == pygame.K_ESCAPE:
                            salvar()
                            return True
                        if evento.key in (pygame.K_LEFT, pygame.K_a):
                            selecionado = max(1, selecionado - 1)
                        elif evento.key in (pygame.K_RIGHT, pygame.K_d):
                            selecionado = min(10, selecionado + 1)
                        elif evento.key in (pygame.K_UP, pygame.K_w):
                            selecionado = max(1, selecionado - 5)
                        elif evento.key in (pygame.K_DOWN, pygame.K_s):
                            selecionado = min(10, selecionado + 5)
                        elif evento.key == pygame.K_RETURN:
                            iniciar(selecionado)
                    if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                        pos = mouse_logico(evento.pos, tela.get_size())
                        if pygame.Rect(550, 551, 350, 46).collidepoint(pos):
                            salvar()
                            return True
                        if pygame.Rect(100, 551, 350, 46).collidepoint(pos):
                            from games.city_adventure import jogar_aventura

                            if canal:
                                canal.stop()
                            if not jogar_aventura(tela, relogio, visual, dados, som_ativo):
                                return False
                        for n, r in areas_mapa().items():
                            if r.collidepoint(pos):
                                selecionado = n
                                iniciar(n)
                                break
                    continue
                if jogo.painel_aberto and evento.type == pygame.KEYDOWN:
                    jogo.programa_tecla(evento.key)
                    continue
                acao = None
                if evento.type == pygame.WINDOWFOCUSLOST and jogo.estado == "JOGANDO":
                    acao = "pausar"
                if evento.type == pygame.KEYDOWN:
                    if evento.key in (pygame.K_ESCAPE, pygame.K_p):
                        acao = (
                            "continuar"
                            if jogo.estado == "PAUSADO"
                            else "pausar"
                            if jogo.estado == "JOGANDO"
                            else "mapa"
                        )
                    elif evento.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                        jogo.pedir_pulo()
                    elif evento.key == pygame.K_e:
                        jogo.interagir()
                    elif evento.key == pygame.K_r and jogo.estado == "JOGANDO":
                        acao = "reiniciar"
                    elif evento.key == pygame.K_RETURN and jogo.estado == "RESULTADO":
                        acao = "proximo"
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    pos = mouse_logico(evento.pos, tela.get_size())
                    if jogo.estado == "RESULTADO":
                        if pygame.Rect(190, 427, 290, 50).collidepoint(pos):
                            acao = "proximo"
                        elif pygame.Rect(520, 427, 290, 50).collidepoint(pos):
                            acao = "mapa"
                    elif jogo.estado in ("PAUSADO", "GAMEOVER"):
                        from games.city_visual import botoes

                        acao = next(
                            (n for n, r in botoes(jogo.estado).items() if r.collidepoint(pos)), None
                        )
                        if acao == "menu":
                            acao = "mapa"
                if acao in ("mapa", "proximo", "reiniciar"):
                    encerrar()
                    if acao == "reiniciar":
                        iniciar(jogo.periodo)
                    elif acao == "proximo" and jogo.periodo < 10:
                        iniciar(jogo.periodo + 1)
                    else:
                        if jogo.estado not in ("GAMEOVER", "RESULTADO"):
                            jogo.salvar_checkpoint()
                        salvar()
                        estado = "MAPA"
                        if canal:
                            canal.stop()
                elif acao in ("pausar", "continuar"):
                    jogo.estado = "PAUSADO" if acao == "pausar" else "JOGANDO"
                    jogo.acumulador = 0.0
            if estado == "MAPA":
                arte.mapa(
                    logica,
                    progresso,
                    selecionado,
                    mouse_logico(pygame.mouse.get_pos(), tela.get_size()),
                )
            else:
                teclas = pygame.key.get_pressed()
                jogo.correr = bool(teclas[pygame.K_LSHIFT] or teclas[pygame.K_RSHIFT])
                jogo.saltar_seguro = bool(
                    teclas[pygame.K_SPACE] or teclas[pygame.K_w] or teclas[pygame.K_UP]
                )
                eixo = int(teclas[pygame.K_RIGHT] or teclas[pygame.K_d]) - int(
                    teclas[pygame.K_LEFT] or teclas[pygame.K_a]
                )
                jogo.atualizar(dt, eixo)
                if jogo.estado == "RESULTADO":
                    jogo.tempo_festa = getattr(jogo, "tempo_festa", 0) + dt
                conquistas.evento(
                    "aventura",
                    periodo=jogo.periodo,
                    moedas=sum(len(progresso.fase(n)["moedas"]) for n in FASES),
                    mecanicas=jogo.mecanicas_usadas,
                    vitoria=jogo.estado == "RESULTADO" and jogo.periodo == 10,
                )
                if jogo.estado in ("GAMEOVER", "RESULTADO"):
                    encerrar()
                sons.tocar(jogo.eventos, som_ativo)
                jogo.eventos.clear()
                arte.desenhar(logica, jogo, mouse_logico(pygame.mouse.get_pos(), tela.get_size()))
                if canal:
                    if jogo.estado == "PAUSADO" or jogo.painel_aberto:
                        canal.pause()
                    else:
                        canal.unpause()
            salvar()
            avisos.atualizar(dt, som_ativo)
            avisos.desenhar(logica)
            visual.apresentar(logica, tela)
            pygame.display.flip()
    finally:
        if canal:
            canal.stop()
            pygame.mixer.set_reserved(0)
