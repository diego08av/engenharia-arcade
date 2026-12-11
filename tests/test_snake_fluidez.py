import test_support
import math
import statistics
import sys
import time
import unittest
from unittest.mock import patch

import pygame
from games import snake as s
from games.snake_visual import VisualSnake, caminho_cobra, amostrar_caminho


def partida(fase=0):
    j = s.acao_interface(s.nova_partida(), "jogar")
    j.update(fase=fase, velocidade=s.FASES[fase]["velocidade"],
             limites=s.FASES[fase]["limites"], obstaculos=set(s.OBSTACULOS[fase]),
             cobra=[(10,5),(9,5),(8,5)], comida=(5,3))
    return j


class MovimentoEComandos(unittest.TestCase):
    def test_fila_duas_curvas_sem_descartar_a_primeira(self):
        j = partida()
        self.assertTrue(s.solicitar_direcao(j,(0,-1)))
        self.assertTrue(s.solicitar_direcao(j,(-1,0)))
        self.assertFalse(s.solicitar_direcao(j,(0,1)))
        self.assertEqual(list(j["fila_direcoes"]),[(0,-1),(-1,0)])
        s.atualizar(j,1/6)
        self.assertEqual(j["cobra"][0],(10,4))
        s.atualizar(j,1/6)
        self.assertEqual(j["cobra"][0],(9,4))

    def test_reversoes_duplicatas_e_direcoes_invalidas(self):
        j = partida()
        for d in ((-1,0),(1,0),(1,1),(0,0),(2,0),None):
            self.assertFalse(s.solicitar_direcao(j,d))
        self.assertTrue(s.solicitar_direcao(j,(0,-1)))
        self.assertFalse(s.solicitar_direcao(j,(0,1)))
        self.assertFalse(s.solicitar_direcao(j,(0,-1)))
        self.assertEqual(list(j["fila_direcoes"]),[(0,-1)])

    def test_novo_comando_nao_teleporta_passo_em_andamento(self):
        j = partida()
        s.atualizar(j,1/12)
        antes = caminho_cobra(j)
        self.assertTrue(s.solicitar_direcao(j,(0,-1)))
        self.assertEqual(caminho_cobra(j),antes)
        s.atualizar(j,1/12)
        self.assertEqual(j["cobra"][0],(11,5))
        s.atualizar(j,1/12)
        self.assertEqual(caminho_cobra(j)[0],(11,4.5))

    def test_velocidades_exatas_nas_tres_fases_e_cinco_fps(self):
        for fase in range(3):
            resultados = []
            for fps in (15,30,60,120,144):
                j = partida(fase)
                for _ in range(fps*2):
                    s.atualizar(j,1/fps)
                resultados.append(j["cobra"])
                self.assertEqual(j["cobra"][0],(10+2*s.FASES[fase]["velocidade"],5))
                self.assertEqual(j["estado"],"JOGANDO")
            self.assertTrue(all(c == resultados[0] for c in resultados))

    def test_rampa_e_frames_irregulares_equivalem_a_tempo_fixo(self):
        resultados = []
        for fps in (15,30,60,120):
            j = partida(2)
            j["velocidade"] = 6
            for _ in range(fps*2):
                s.atualizar(j,1/fps)
            resultados.append((j["cobra"],round(j["velocidade"],9)))
        self.assertTrue(all(r == resultados[0] for r in resultados))
        j = partida(2); j["velocidade"] = 6
        restante = 2
        while restante > 1e-10:
            for dt in (.011,.027,.004,.052):
                passo = min(restante,dt)
                s.atualizar(j,passo)
                restante -= passo
        self.assertEqual((j["cobra"],round(j["velocidade"],9)),resultados[0])

    def test_interpolacao_anda_desde_primeiro_frame_sem_atrasar_uma_celula(self):
        j = partida()
        for frame in range(120):
            s.atualizar(j,1/120)
            self.assertAlmostEqual(caminho_cobra(j)[0][0],10+(frame+1)*6/120)
            self.assertEqual(caminho_cobra(j)[0][1],5)
        self.assertEqual(j["cobra"][0],(16,5))

    def test_curvas_continuas_ortogonais_e_sem_mutar_colisoes(self):
        j = partida()
        s.solicitar_direcao(j,(0,-1))
        s.solicitar_direcao(j,(-1,0))
        for _ in range(40):
            s.atualizar(j,1/120)
            original = list(j["cobra"])
            pontos = caminho_cobra(j)
            for a,b in zip(pontos,pontos[1:]):
                self.assertTrue(a[0] == b[0] or a[1] == b[1])
            self.assertEqual(j["cobra"],original)
            self.assertTrue(all(isinstance(x,int) and isinstance(y,int) for x,y in j["cobra"]))

    def test_crescimento_nao_arrasta_cauda_antes_da_coleta(self):
        j = partida(); j["comida"] = (11,5)
        s.atualizar(j,1/12)
        self.assertEqual((j["pontos"],len(j["cobra"])),(0,3))
        self.assertEqual(caminho_cobra(j)[-1],(8,5))
        s.atualizar(j,1/12)
        self.assertEqual((j["pontos"],len(j["cobra"])),(1,4))
        self.assertEqual(caminho_cobra(j)[-1],(8,5))

    def test_pausa_preserva_fracao_fila_e_reinicio_limpa_tudo(self):
        j = partida(); s.atualizar(j,.073)
        s.solicitar_direcao(j,(0,-1))
        antes = caminho_cobra(j)
        s.acao_interface(j,"pausar")
        s.atualizar(j,20)
        self.assertFalse(s.solicitar_direcao(j,(-1,0)))
        self.assertEqual(caminho_cobra(j),antes)
        self.assertEqual(list(j["fila_direcoes"]),[(0,-1)])
        s.acao_interface(j,"continuar")
        self.assertEqual(caminho_cobra(j),antes)
        j = s.acao_interface(j,"reiniciar")
        self.assertFalse(j["fila_direcoes"])
        self.assertNotIn("direcao_passo",j)
        self.assertEqual(j["tempo_simulacao"],0)

    def test_colisoes_parede_corpo_e_bloco_so_no_passo_logico(self):
        for tipo in ("parede","corpo","bloco"):
            j = partida()
            if tipo == "parede":
                j["cobra"] = [(39,5),(38,5),(37,5)]
            elif tipo == "corpo":
                j["cobra"] = [(10,5),(10,6),(11,6),(11,5),(12,5)]
            else:
                j["obstaculos"].add((11,5))
            s.atualizar(j,1/12)
            self.assertEqual(j["estado"],"JOGANDO")
            antes = list(j["cobra"])
            s.atualizar(j,1/12)
            self.assertEqual(j["estado"],"GAMEOVER")
            self.assertEqual(j["cobra"],antes)

    def test_transicao_descarta_curvas_antigas_e_nao_rebobina_interpolacao(self):
        j = partida(); j.update(pontos=9,comida=(10,4))
        s.solicitar_direcao(j,(0,-1));s.solicitar_direcao(j,(-1,0))
        s.atualizar(j,1/6)
        self.assertEqual(j["estado"],"TRANSICAO")
        self.assertEqual(j["fase"],1)
        self.assertFalse(j["fila_direcoes"])
        self.assertFalse(s.solicitar_direcao(j,(-1,0)))
        s.atualizar(j,3)
        self.assertEqual(j["estado"],"JOGANDO")
        self.assertEqual(caminho_cobra(j),j["cobra"])
        self.assertEqual(j["velocidade"],6)
        s.atualizar(j,1/120)
        self.assertEqual(j["cobra"][0],(20,11))
        self.assertEqual(j["direcao"],(1,0))
        self.assertGreater(caminho_cobra(j)[0][0],j["cobra"][0][0])

    def test_tempos_invalidos_nao_modificam_partida(self):
        j = partida()
        for dt in (-1,0,float("inf"),float("nan")):
            s.atualizar(j,dt)
        self.assertEqual(j["cobra"][0],(10,5))
        self.assertEqual(j["tempo_simulacao"],0)

    def test_frame_que_entra_em_transicao_preserva_tempo_restante(self):
        j = partida();j.update(pontos=9,comida=(11,5))
        s.atualizar(j,1)
        self.assertEqual(j["estado"],"TRANSICAO")
        self.assertAlmostEqual(j["contagem"],3-(1-1/6))
        self.assertEqual(j["velocidade"],6)


class RenderizacaoEDiagnostico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init();pygame.display.set_mode((1000,650))
        cls.v = VisualSnake()
        cls.tela = pygame.Surface((1000,650))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_placas_seguem_distancia_sem_cortar_curva(self):
        pontos = amostrar_caminho([(0,0),(20,0),(20,20)],13)
        self.assertEqual(pontos,[(0,0),(13,0),(20,6),(20,19),(20,20)])

    def test_render_aquecido_nao_redimensiona_nem_recarrega_pngs(self):
        j = partida(); dados = {"recorde":45,"moedas":0,"skin":"ciano"}
        estados = ("JOGANDO","INICIO","PAUSADO","SKINS","TRANSICAO")
        for estado in estados:
            j["estado"] = estado
            self.v.desenhar(self.tela,j,dados,0,(-1,-1),s.FASES,s.OBSTACULOS)
        with patch.object(pygame.transform,"scale",wraps=pygame.transform.scale) as scale, \
                patch.object(pygame.image,"load",wraps=pygame.image.load) as load:
            for _ in range(10):
                for estado in estados:
                    j["estado"] = estado
                    self.v.desenhar(self.tela,j,dados,0,(-1,-1),s.FASES,s.OBSTACULOS)
            scale.assert_not_called();load.assert_not_called()

    def test_apresentacao_nativa_nao_escala_e_resize_reutiliza_destino(self):
        with patch.object(pygame.transform,"scale",wraps=pygame.transform.scale) as scale:
            self.v.apresentar(self.tela,pygame.Surface((1000,650)))
            scale.assert_not_called()
            saida = pygame.Surface((1280,720))
            self.v.apresentar(self.tela,saida)
            destino = scale.call_args.args[2]
            self.v.apresentar(self.tela,saida)
            self.assertIs(scale.call_args.args[2],destino)

    def test_orcamento_local_render_cobra_longa(self):
        j = partida()
        j["cobra"] = [(x,8) for x in range(30,5,-1)]+[(6,y) for y in range(9,18)]+[(x,17) for x in range(7,21)]
        dados = {"recorde":45,"moedas":0}
        tempos = []
        for frame in range(150):
            inicio = time.perf_counter()
            self.v.desenhar(self.tela,j,dados,frame/60,(-1,-1),s.FASES,s.OBSTACULOS)
            if frame >= 30:
                tempos.append(time.perf_counter()-inicio)
        # Diagnostico do renderer neste host; nao afirma FPS em outros PCs.
        self.assertLess(statistics.median(tempos),1/60)

    def test_f3_alterna_sem_pausar_nem_iniciar_partida(self):
        class Relogio:
            frame = 0
            def tick(relogio,fps):
                ctx = sys._getframe(1).f_locals
                self.assertEqual(ctx["mostrar_fps"],relogio.frame == 0)
                self.assertEqual(ctx["jogo"]["estado"],"INICIO")
                relogio.frame += 1
                return 17
        relogio = Relogio()
        def eventos():
            return ([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_F3)] if relogio.frame < 2
                    else [pygame.event.Event(pygame.QUIT)])
        with patch.object(pygame.event,"get",eventos),patch.object(s,"salvar_dados"):
            self.assertFalse(s.jogar_snake(pygame.display.get_surface(),relogio))

    def test_sonic_menor_com_mesma_ancora_e_sem_mudar_fisica(self):
        from games.city_visual import VisualCity
        from games.city_model import Mundo
        v = VisualCity();m = Mundo(1);m.estado = "JOGANDO"
        antes = m.jogador.rect.copy()
        with patch.object(v,"sprite",wraps=v.sprite) as sprite:
            v.jogador(self.tela,m)
            self.assertEqual(sprite.call_args.args[1:],(86,72))
            m.transformado = True
            v.jogador(self.tela,m)
            self.assertEqual(sprite.call_args.args[1:],(64,64))
        self.assertEqual(m.jogador.rect,antes)
        for pose in ("parado","correr_0","pular","cair","dano","derrota"):
            img = v.sprite("sonic_"+pose,64,64)
            self.assertLessEqual(img.get_width(),64)
            self.assertLessEqual(img.get_height(),64)
