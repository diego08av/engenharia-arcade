import test_support
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import pygame

from games import city_model as city, snake
from games.achievements import Conquistas, DEFINICOES
from games.achievements_ui import TelaConquistas


class BlocosEFases(unittest.TestCase):
    def mundo(self, sonic=False):
        m = city.Mundo(1);m.estado = "JOGANDO";m.transformado = sonic
        m.diretor.espera = 100
        return m

    def test_cabecada_rebate_novo_e_usado_para_heroi_e_sonic(self):
        for sonic in (False,True):
            for usado in (False,True):
                m = self.mundo(sonic)
                b = city.Entidade("bloco",x=155);b.usado = usado
                m.entidades = [b]
                m.jogador.y = b.rect.bottom-3
                m.jogador.velocidade_y = -500
                m.jogador.no_chao = False
                m.atualizar(city.PASSO)
                self.assertTrue(b.usado)
                self.assertEqual(m.jogador.rect.top,b.rect.bottom)
                self.assertGreater(m.jogador.velocidade_y,0)
                self.assertEqual(m.bonus,0 if usado else 50)
                self.assertEqual(m.moedas,0 if usado else 5)
                self.assertEqual(m.estado,"JOGANDO")

    def test_mesmo_bloco_nao_duplica_recompensa_em_saltos_repetidos(self):
        m = self.mundo(True);b = city.Entidade("bloco",x=155);m.entidades = [b]
        for _ in range(5):
            b.x = 155
            m.jogador.y = b.rect.bottom-3
            m.jogador.velocidade_y = -500;m.jogador.no_chao = False
            m.atualizar(city.PASSO)
            self.assertEqual(m.jogador.rect.top,b.rect.bottom)
        self.assertEqual((m.bonus,m.moedas),(50,5))
        self.assertEqual(m.eventos.count(("bloco",)),1)

    def test_bloco_sustenta_por_cima_e_soltar_apoio_faz_cair(self):
        m = self.mundo(True);b = city.Entidade("bloco",x=155);b.usado=True
        m.entidades = [b]
        m.jogador.y = b.rect.top-71
        m.jogador.velocidade_y = 300;m.jogador.no_chao = False
        m.atualizar(city.PASSO)
        self.assertEqual(m.jogador.rect.bottom,b.rect.top)
        self.assertTrue(m.jogador.no_chao)
        m.jogador.pular();m.atualizar(city.PASSO)
        self.assertLess(m.jogador.velocidade_y,0)
        m.jogador.y = b.rect.top-70
        m.jogador.no_chao=True;m.jogador.velocidade_y=0
        b.x = -100
        m.atualizar(city.PASSO)
        self.assertFalse(m.jogador.no_chao)
        self.assertGreater(m.jogador.velocidade_y,0)

    def test_entrada_lateral_no_bloco_nao_atravessa(self):
        m = self.mundo(True);b = city.Entidade("bloco",x=182)
        m.entidades=[b];m.jogador.y=410
        m.jogador.no_chao=False;m.jogador.velocidade_y=-300
        m.atualizar(city.PASSO)
        self.assertFalse(m.jogador.rect.colliderect(b.rect))
        self.assertGreater(m.jogador.velocidade_y,0)
        self.assertFalse(b.usado)

    def test_caixa_no_chao_ainda_colide_com_sonic(self):
        m=self.mundo(True);m.entidades=[city.Entidade("caixa",x=155)]
        m.atualizar(city.PASSO)
        self.assertEqual(m.estado,"DANO")

    def test_transicoes_reposicionam_preservando_corpo_e_progresso(self):
        for pontos,fase,comprimento in ((9,0,12),(24,1,27)):
            j=snake.nova_partida()
            j.update(estado="JOGANDO",fase=fase,pontos=pontos,
                     engrenagens=4,sp_coletado=True,skin="agente")
            snake.reposicionar_inicio_fase(j)
            # Monta o comprimento real antes de coletar a fruta da transicao.
            esquerda=snake.FASES[fase]["limites"][0]+1
            corpo=[(x,11) for x in range(20,esquerda-1,-1)]
            corpo += [(x,12) for x in range(esquerda,38)]
            j["cobra"]=[(x+1,y) for x,y in corpo[:comprimento]]
            j["comida"]=(22,11)
            j["comida_tipo"]="fruta"
            snake.mover(j)
            self.assertEqual(j["fase"],fase+1)
            self.assertEqual(j["cobra"][0],(20,11))
            self.assertEqual(j["direcao"],(1,0))
            self.assertEqual(len(j["cobra"]),comprimento+1)
            self.assertEqual(len(set(j["cobra"])),len(j["cobra"]))
            self.assertEqual((j["pontos"],j["engrenagens"],j["sp_coletado"],j["skin"]),
                             (pontos+1,4,True,"agente"))
            self.assertTrue(all(snake.dentro(p,snake.FASES[fase+1]["limites"]) for p in j["cobra"]))
            self.assertFalse(set(j["cobra"]) & snake.OBSTACULOS[fase+1])
            self.assertNotIn(j["comida"],j["cobra"])
            snake.atualizar(j,3)
            self.assertEqual(j["cobra"][0],(20,11))


class ConquistasScroll(unittest.TestCase):
    def setUp(self):
        pygame.init();pygame.display.set_mode((1000,650))
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.servico=Conquistas(Path(self.tmp.name)/"c.json")
        self.p=TelaConquistas(self.servico)

    def tearDown(self):
        pygame.quit()

    def tecla(self,key,tipo=pygame.KEYDOWN):
        self.p.evento(pygame.event.Event(tipo,key=key))

    def test_setas_roda_home_end_e_limites(self):
        self.tecla(pygame.K_DOWN)
        self.assertEqual(self.p.rolagem,105)
        self.tecla(pygame.K_DOWN,pygame.KEYUP)
        self.p.evento(pygame.event.Event(pygame.MOUSEWHEEL,y=-1))
        self.assertEqual(self.p.rolagem,181)
        self.tecla(pygame.K_END)
        self.assertEqual(self.p.rolagem,self.p.limite())
        self.tecla(pygame.K_RIGHT)
        self.assertEqual(self.p.rolagem,self.p.limite())
        self.tecla(pygame.K_HOME)
        self.tecla(pygame.K_UP)
        self.assertEqual(self.p.rolagem,0)

    def test_segurando_seta_rola_com_delta_time_e_para_ao_soltar(self):
        resultados=[]
        for fps in (30,60,120):
            self.p.rolagem=0;self.p.teclas.clear()
            self.tecla(pygame.K_DOWN)
            for _ in range(fps):self.p.atualizar(1/fps)
            resultados.append(self.p.rolagem)
            self.tecla(pygame.K_DOWN,pygame.KEYUP)
            antes=self.p.rolagem;self.p.atualizar(1)
            self.assertEqual(self.p.rolagem,antes)
        for r in resultados:self.assertAlmostEqual(r,535)

    def test_filtros_reiniciam_lista_e_esc_para_movimento(self):
        self.tecla(pygame.K_END)
        self.p.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=self.p.areas["jogo"].center))
        self.assertEqual(self.p.rolagem,0)
        self.assertEqual(len(self.p.filtradas()),12)
        self.tecla(pygame.K_DOWN)
        self.assertEqual(self.p.evento(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)),"voltar")
        self.assertFalse(self.p.teclas)

    def test_ultima_conquista_alcancavel_sem_cortar_cabecalho_e_sem_paginas(self):
        self.tecla(pygame.K_END)
        tela=pygame.Surface((1000,650));clip=tela.get_clip()
        with patch.object(self.servico,"estado",wraps=self.servico.estado) as estado, \
                patch.object(self.p.recursos,"titulo",wraps=self.p.recursos.titulo) as titulo:
            self.p.desenhar(tela)
            self.assertIn("complete",[a.args[0] for a in estado.call_args_list])
            self.assertLessEqual(estado.call_count,6)
            self.assertTrue(any(f"/{len(DEFINICOES)}" in str(a.args) for a in titulo.call_args_list))
        self.assertEqual(tela.get_clip(),clip)
        self.assertNotIn("proxima",self.p.areas)
        self.assertNotIn("anterior",self.p.areas)

    def test_barra_arrastavel_e_perda_de_foco(self):
        self.p.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(973,570)))
        self.assertGreater(self.p.rolagem,0)
        self.p.evento(pygame.event.Event(pygame.MOUSEMOTION,pos=(973,152)))
        self.assertEqual(self.p.rolagem,0)
        self.tecla(pygame.K_DOWN)
        self.p.evento(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.assertFalse(self.p.teclas)
        self.assertFalse(self.p.arrastando)
