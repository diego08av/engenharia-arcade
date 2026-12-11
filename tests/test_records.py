import test_support
import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock
from unittest.mock import patch
from contextlib import ExitStack
import sys

import pygame
from games.records import Recorde
from games.achievements import Conquistas
from games.snake_skins import SKINS, METAS_RARAS, disponivel, selecionada


class RecordesESkins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1000, 650))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_recorde_avisa_uma_vez_com_som_e_finaliza_uma_vez(self):
        for estado in ("GAMEOVER", "VITORIA"):
            aviso, audio = Recorde(), Mock()
            aviso.iniciar(10)
            aviso.atualizar(10, "JOGANDO", .1, audio)
            audio.tocar.assert_not_called()
            aviso.atualizar(11, "JOGANDO", .1, audio)
            aviso.atualizar(12, "JOGANDO", .1, audio)
            self.assertEqual(audio.tocar.call_args_list, [(("recorde_plim",),)])
            aviso.atualizar(12, estado, .1, audio)
            aviso.atualizar(12, estado, 3, audio)
            self.assertEqual(audio.tocar.call_count, 2)
            audio.tocar.assert_called_with("recorde_final")
            aviso.desenhar(pygame.Surface((1000,650)), estado)
            aviso.iniciar(12)
            self.assertFalse(aviso.finalizado)
            aviso.atualizar(12, estado, .1, audio)
            self.assertFalse(aviso.quebrado)
            self.assertEqual(audio.tocar.call_count, 2)

    def test_primeiro_recorde_pausa_e_expiracao(self):
        aviso, audio = Recorde(), Mock()
        aviso.atualizar(0, "JOGANDO", .1, audio)
        self.assertFalse(aviso.quebrado)
        aviso.atualizar(1, "JOGANDO", .1, audio)
        antes = aviso.tempo
        aviso.atualizar(1, "PAUSADO", 10, audio)
        self.assertEqual(aviso.tempo, antes)
        for size in ((1000,650), (640,480)):
            aviso.desenhar(pygame.Surface(size), "JOGANDO")
        aviso.atualizar(2, "JOGANDO", 3, audio)
        self.assertEqual(aviso.tempo, 0)
        self.assertEqual(audio.tocar.call_count, 1)

    def test_raras_dependem_do_recorde_e_selecao_invalida_tem_fallback(self):
        for skin, meta in METAS_RARAS.items():
            self.assertFalse(disponivel(skin, meta-1))
            self.assertTrue(disponivel(skin, meta))
            self.assertEqual(selecionada({"skin":skin,"recorde":meta}), skin)
            self.assertEqual(selecionada({"skin":skin,"recorde":0}), "ciano")
        self.assertEqual(selecionada({"skin":"inexistente"}), "ciano")

    def test_conquista_exige_iniciar_com_todas_e_preserva_progresso(self):
        with tempfile.TemporaryDirectory() as pasta:
            arq = Path(pasta) / "conquistas.json"
            servico = Conquistas(arq)
            servico.evento("creditos")
            anteriores = dict(servico.obtidas)
            for skin in list(SKINS)[:-1]:
                servico.evento("snake_inicio", skin=skin, disponiveis=list(SKINS))
            self.assertNotIn("snake_skins",servico.obtidas)
            servico = Conquistas(arq)
            servico.evento("snake_inicio", skin=list(SKINS)[-1], disponiveis=list(SKINS))
            self.assertIn("snake_skins",servico.obtidas)
            self.assertEqual(servico.obtidas["thanks"],anteriores["thanks"])
            servico.evento("snake_inicio", skin=list(SKINS)[-1], disponiveis=list(SKINS))
            self.assertEqual(list(servico.fila).count("snake_skins"),1)

    def test_tres_controllers_detectam_recorde_antes_de_salvar_e_reiniciam(self):
        from games import snake, city_escape, city_model, flappy
        for nome, modulo, executar in (("snake",snake,snake.jogar_snake),
                                       ("city",city_escape,city_escape.jogar_city_escape),
                                       ("flappy",flappy,flappy.jogar_flappy)):
            class FimTeste(Exception):
                pass
            class Relogio:
                frame = 0
                etapa = 0

                def tick(relogio, fps):
                    ctx = sys._getframe(1).f_locals
                    estado = (ctx["jogo"]["estado"] if nome == "snake" else
                              ctx["mundo"].estado if nome == "city" else ctx["estado"])
                    recorde = ctx["recorde"]
                    if estado == "JOGANDO":
                        if relogio.etapa == 0:
                            self.assertEqual(recorde.anterior,5)
                            if nome == "city":
                                ctx["mundo"].bonus = 6
                            else:
                                ctx["jogo"]["pontos"] = 6
                            relogio.etapa = 1
                        elif relogio.etapa == 1:
                            self.assertTrue(recorde.quebrado)
                            if nome == "city":
                                ctx["mundo"].estado = "GAMEOVER"
                            elif nome == "snake":
                                ctx["jogo"]["estado"] = "GAMEOVER"
                            else:
                                ctx["jogo"]["y"] = 700
                            relogio.etapa = 2
                        elif relogio.etapa == 3:
                            self.assertFalse(recorde.quebrado)
                            self.assertFalse(recorde.finalizado)
                            self.assertGreaterEqual(recorde.anterior,6)
                            raise FimTeste()
                    elif estado == "GAMEOVER":
                        self.assertTrue(recorde.finalizado)
                        self.assertGreaterEqual(ctx["dados"]["recorde"],6)
                        relogio.etapa = 3
                    relogio.frame += 1
                    if relogio.frame > 12:
                        raise AssertionError("Fluxo nao terminou")
                    return 17

            relogio = Relogio()
            def eventos():
                if relogio.etapa == 3 or (nome != "flappy" and relogio.frame == 0):
                    return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE)]
                if nome == "flappy" and relogio.frame < 2:
                    return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,
                                               pos=(500,380) if relogio.frame == 0 else (500,515))]
                return []

            dados = {"recorde":5,"moedas":0,"som":False,"selecionado":"CLASSICO",
                     "desbloqueados":["CLASSICO"]}
            with ExitStack() as pilha:
                pilha.enter_context(patch.object(modulo,"carregar_dados",return_value=dados))
                pilha.enter_context(patch.object(modulo,"salvar_dados"))
                pilha.enter_context(patch.object(city_model,"salvar_dados"))
                pilha.enter_context(patch.object(pygame.event,"get",eventos))
                with self.assertRaises(FimTeste):
                    executar(pygame.display.get_surface(),relogio)
