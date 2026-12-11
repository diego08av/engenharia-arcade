import test_support  # Persistencia isolada dos dados do usuario.
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import sys
import unittest
from unittest.mock import patch
import pygame
from games.creditos import TelaCreditos, CONTEUDO, VELOCIDADE


class CreditosTest(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.tela=pygame.display.set_mode((1000,650))
        self.creditos=TelaCreditos()

    def tearDown(self):
        pygame.quit()

    def test_40_pixels_por_segundo_independente_do_fps(self):
        for fps in (30,60,120):
            c=TelaCreditos()
            for _ in range(fps):
                c.atualizar(1/fps)
            self.assertAlmostEqual(c.posicao_y,650-40,places=6)
        self.assertEqual(VELOCIDADE,40)

    def test_reinicia_so_depois_do_ultimo_elemento(self):
        c=self.creditos
        c.posicao_y=-c.altura_conteudo+2
        c.atualizar(.025)
        self.assertAlmostEqual(c.posicao_y+c.altura_conteudo,1)
        c.atualizar(.025)
        self.assertEqual(c.posicao_y,650)
        c.posicao_y=-c.altura_conteudo+1
        c.atualizar(.1)
        self.assertEqual(c.posicao_y,647)

    def test_frame_longo_preserva_loop(self):
        c=self.creditos
        periodo=c.altura+c.altura_conteudo
        c.atualizar((periodo*3+100)/VELOCIDADE)
        self.assertAlmostEqual(c.posicao_y,550)

    def test_textos_cabem_e_acentos_preservados(self):
        linhas=[linha[0] for linha in CONTEUDO]
        self.assertIn("PROJETO ACADÊMICO",linhas)
        self.assertIn("Curso de Engenharia Mecânica",linhas)
        self.assertIn("Programação para Engenharia Mecânica",linhas)
        self.assertIn("PROFESSOR RESPONSÁVEL",linhas)
        self.assertEqual(linhas.count("Prof. Dr. Wilson Luciano de Souza"),2)
        self.assertEqual(linhas[0],"ENGENHARIA ARCADE")
        self.assertEqual(linhas[-1],"ENGENHARIA ARCADE")
        for texto,img,rect in self.creditos.linhas:
            self.assertNotIn("?",texto)
            self.assertGreaterEqual(rect.left,0)
            self.assertLessEqual(rect.right,self.creditos.largura_texto)
        self.creditos.posicao_y=-150
        self.creditos.desenhar(self.tela)

    def test_botao_integrado_na_arte_sem_cobrir_os_jogos(self):
        import main
        self.assertTrue(self.tela.get_rect().contains(main.CREDITOS_RECT))
        self.assertTrue(main.CREDITOS_RECT.collidepoint((750,575)))
        self.assertEqual(main.CREDITOS_RECT.centery,main.ESTATISTICAS_RECT.centery)
        self.assertFalse(main.CREDITOS_RECT.colliderect(main.ESTATISTICAS_RECT))
        self.assertFalse(any(main.CREDITOS_RECT.colliderect(j["rect"]) for j in main.jogos))

    def test_menu_creditos_esc_e_teclas_dos_jogos_ignoradas(self):
        import main
        teste=self
        class Relogio:
            frame=0
            def tick(self,fps):
                contexto=sys._getframe(1).f_locals
                teste.assertEqual(contexto["estado"],
                                  {0:"CREDITOS",1:"CREDITOS",2:"MENU",3:"CREDITOS",4:"MENU"}[self.frame])
                self.frame+=1
                return 17
        r=Relogio()
        def eventos():
            if r.frame==0:
                return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_1),
                        pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=main.CREDITOS_RECT.center)]
            if r.frame==5:
                return [pygame.event.Event(pygame.QUIT)]
            key={1:pygame.K_1,2:pygame.K_ESCAPE,3:pygame.K_c,4:pygame.K_ESCAPE}[r.frame]
            return [pygame.event.Event(pygame.KEYDOWN,key=key)]
        with patch.object(main,"tela",self.tela),patch.object(main,"relogio",r),              patch.object(pygame.event,"get",eventos),              patch.object(main,"transicao_entrada",side_effect=AssertionError("Nao deve abrir jogo nos creditos")):
            main.main()

    def test_fechar_janela_durante_creditos(self):
        import main
        eventos=iter(([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_c)],
                      [pygame.event.Event(pygame.QUIT)]))
        class Relogio:
            def tick(self,fps): return 17
        with patch.object(main,"tela",self.tela),patch.object(main,"relogio",Relogio()),              patch.object(pygame.event,"get",side_effect=lambda:next(eventos)):
            main.main()


if __name__=="__main__":
    unittest.main()
