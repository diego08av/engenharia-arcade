"""City Escape: corredor de plataforma com inimigos, avioes e progressao."""

import pygame

from games.city_model import (
    ALTURA,
    LARGURA,
    PASSO,
    Mundo,
    carregar_dados,
    dificuldade,
    salvar_dados,
)


def jogar_city_escape(tela, relogio):
    """Contrato do arcade: True volta ao menu, False encerra o aplicativo."""
    tamanho_original, flags_originais = tela.get_size(), tela.get_flags()
    try:
        tela = pygame.display.set_mode(tamanho_original, pygame.RESIZABLE)
        return _executar(tela, relogio)
    finally:
        pygame.display.set_mode(tamanho_original, flags_originais)


def _executar(tela, relogio):
    from games.achievements import obter_conquistas
    from games.achievements_ui import Notificacoes
    from games.audio import AudioArcade
    from games.city_model import VELOCIDADE_MAXIMA
    from games.city_visual import Sons, VisualCity, botoes, mouse_logico
    from games.records import Recorde

    conquistas = obter_conquistas()
    from games.session_stats import SessaoPartida

    sessao = SessaoPartida(conquistas, "city_corrida")
    notificacoes = Notificacoes(conquistas)
    dados = carregar_dados()
    mundo = Mundo()
    visual, sons = VisualCity(), Sons()
    recorde, audio_recorde = Recorde(), AudioArcade()
    logica = pygame.Surface((LARGURA, ALTURA))
    acumulador, dt = 0.0, 1 / 60
    antes_pausa = "JOGANDO"
    som_ativo = dados.get("som", True) is not False

    def registrar():
        sessao.finalizar(
            pontos=mundo.pontos,
            moedas=mundo.moedas,
            abates=mundo.eliminados,
            morte=mundo.estado in ("DANO", "GAMEOVER"),
        )
        if mundo.tempo > 0:
            mundo.registrar(dados)

    def acao(nome):
        nonlocal mundo, acumulador, antes_pausa
        if nome in ("jogar", "reiniciar"):
            registrar()
            mundo = Mundo()
            mundo.estado = "JOGANDO"
            sessao.iniciar()
            recorde.iniciar(dados["recorde"])
            acumulador = 0.0
        elif nome == "ajuda":
            mundo.estado = "AJUDA"
        elif nome == "voltar":
            mundo.estado = "INICIO"
        elif nome == "pausar" and mundo.estado in ("JOGANDO", "TRANSFORMACAO"):
            antes_pausa = mundo.estado
            mundo.estado = "PAUSADO"
            acumulador = 0.0
        elif nome == "continuar" and mundo.estado == "PAUSADO":
            mundo.estado = antes_pausa
            acumulador = 0.0
        elif nome == "menu":
            conquistas.evento("city_fim", motivo="menu", tempo=mundo.tempo, colisoes=mundo.colisoes)
            registrar()
            mundo = Mundo()
            acumulador = 0.0

    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                registrar()
                salvar_dados(dados)
                return False
            if evento.type == pygame.VIDEORESIZE:
                tela = pygame.display.set_mode(
                    (max(400, evento.w), max(260, evento.h)), pygame.RESIZABLE
                )
                continue
            if evento.type == pygame.WINDOWFOCUSLOST:
                acao("pausar")
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                pos = mouse_logico(evento.pos, tela.get_size())
                for nome, rect in botoes(mundo.estado).items():
                    if rect.collidepoint(pos):
                        if nome == "arcade":
                            registrar()
                            salvar_dados(dados)
                            return True
                        if nome == "aventura":
                            from games.campaign import jogar_campanha

                            if not jogar_campanha(tela, relogio, visual, dados, som_ativo):
                                return False
                            dt, acumulador = 0.0, 0.0
                            break
                        acao(nome)
                        break
            if evento.type != pygame.KEYDOWN:
                continue
            estado = mundo.estado
            if evento.key == pygame.K_m:
                som_ativo = not som_ativo
                dados["som"] = som_ativo
                salvar_dados(dados)
                if not som_ativo and pygame.mixer.get_init():
                    pygame.mixer.stop()
            elif evento.key in (pygame.K_ESCAPE, pygame.K_p):
                if estado in ("JOGANDO", "TRANSFORMACAO"):
                    acao("pausar")
                elif estado == "PAUSADO":
                    acao("continuar")
                elif evento.key == pygame.K_ESCAPE:
                    if estado == "INICIO":
                        salvar_dados(dados)
                        return True
                    elif estado in ("AJUDA", "GAMEOVER"):
                        acao("menu")
            elif evento.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w, pygame.K_RETURN):
                if estado in ("INICIO", "GAMEOVER"):
                    acao("jogar")
                elif estado == "PAUSADO":
                    acao("continuar")
                elif estado == "JOGANDO":
                    mundo.jogador.pular()

        if mundo.estado in ("JOGANDO", "DANO", "TRANSFORMACAO"):
            acumulador += dt
            while acumulador >= PASSO:
                pulo = mundo.jogador.buffer_pulo > 0 and mundo.jogador.no_chao
                mundo.atualizar(PASSO)
                if pulo and not mundo.jogador.no_chao:
                    mundo.eventos.append(("pulo",))
                acumulador -= PASSO
                if mundo.estado == "GAMEOVER":
                    acumulador = 0
                    break
        audio_recorde.ativo = som_ativo
        recorde.atualizar(mundo.pontos, mundo.estado, dt, audio_recorde)
        if mundo.estado == "GAMEOVER":
            registrar()
        conquistas.evento(
            "city",
            velocidade=dificuldade(mundo.tempo)["velocidade"],
            maxima=VELOCIDADE_MAXIMA,
            sonic=mundo.transformado,
            avioes=mundo.avioes_evitados,
            eliminados=mundo.eliminados,
            alta_velocidade=mundo.tempo_alta_velocidade,
            tempo=mundo.tempo,
        )
        sons.tocar(mundo.eventos, som_ativo)
        mundo.eventos.clear()
        mouse = mouse_logico(pygame.mouse.get_pos(), tela.get_size())
        visual.desenhar(logica, mundo, dados, mouse)
        recorde.desenhar(logica, mundo.estado, compacto=True)
        notificacoes.atualizar(dt, som_ativo)
        notificacoes.desenhar(logica)
        visual.apresentar(logica, tela)
        pygame.display.flip()
        # Evita recuperar segundos inteiros em um frame ao arrastar a janela.
        dt = min(max(relogio.tick(60) / 1000.0, 0.0), 0.1)
