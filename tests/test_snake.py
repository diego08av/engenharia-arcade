import test_support  # Persistencia isolada dos dados do usuario.
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import sys
import unittest
from unittest.mock import patch
import pygame
from games import snake as s
from games.snake_visual import VisualSnake, botoes, mouse_logico, viewport


class RegrasSnake(unittest.TestCase):
    def test_metas_e_vitoria(self):
        for pontos, antes, depois in ((9, 0, 1), (24, 1, 2), (44, 2, 2)):
            j = s.nova_partida()
            j.update(pontos=pontos, fase=antes, estado="JOGANDO", comida=(21, 11))
            s.mover(j)
            self.assertEqual((j["pontos"], j["fase"]), (pontos + 1, depois))
            self.assertEqual(j["estado"], "VITORIA" if pontos == 44 else "TRANSICAO")

    def test_contagem_nao_move_cobra_e_pausa_congela(self):
        j = s.nova_partida()
        j.update(pontos=9, estado="JOGANDO", comida=(21, 11))
        s.mover(j)
        cobra = list(j["cobra"])
        s.atualizar(j, 1)
        self.assertEqual(j["contagem"], 2)
        self.assertEqual(j["cobra"], cobra)
        j = s.acao_interface(j, "pausar")
        s.atualizar(j, 4)
        self.assertEqual(j["contagem"], 2)
        j = s.acao_interface(j, "continuar")
        self.assertEqual(j["estado"], "TRANSICAO")
        s.atualizar(j, 2)
        self.assertEqual(j["estado"], "JOGANDO")
        self.assertEqual(j["cobra"], cobra)

    def test_limites_esperam_corpo_e_cabeca(self):
        casos = (((1,5),(1,0),[(0,5)]), ((38,5),(-1,0),[(39,5)]),
                 ((15,1),(0,1),[(15,0)]), ((15,20),(0,-1),[(15,21)]))
        for fase in (1, 2):
            for cabeca, direcao, corpo in casos:
                j = s.nova_partida()
                j.update(fase=fase, cobra=[cabeca]+corpo, direcao=direcao,
                         proxima_direcao=direcao)
                for _ in range(150):
                    s.atualizar_arena(j, 0.1)
                    self.assertTrue(all(s.dentro(p, j["limites"]) for p in j["cobra"]))
                    self.assertFalse(set(j["cobra"]) & j["obstaculos"])

    def test_obstaculo_espera_cobra_proxima(self):
        j = s.nova_partida()
        j.update(fase=1, cobra=[(11,7),(10,7),(9,7)])
        for _ in range(100):
            s.atualizar_arena(j, 0.1)
        self.assertNotIn((11,7), j["obstaculos"])
        self.assertNotIn((12,7), j["obstaculos"])

    def test_arena_converge_e_frutas_validas(self):
        for fase in (1,2):
            j = s.nova_partida()
            j.update(fase=fase, cobra=[(20,16),(19,16),(18,16)], comida=(24,16))
            for _ in range(120):
                s.atualizar_arena(j, 0.1)
            self.assertEqual(j["limites"], s.FASES[fase]["limites"])
            self.assertEqual(j["obstaculos"], set(s.OBSTACULOS[fase]))
            for _ in range(100):
                comida = s.nova_comida(j)
                self.assertTrue(s.dentro(comida, j["limites"]))
                self.assertNotIn(comida, j["cobra"])
                self.assertNotIn(comida, j["obstaculos"])

    def test_corredores_conectados(self):
        for fase in range(3):
            l = s.FASES[fase]["limites"]
            livres = {(x,y) for x in range(l[0],l[2]) for y in range(l[1],l[3])}
            livres -= s.OBSTACULOS[fase]
            vistos = {next(iter(livres))}
            pilha = list(vistos)
            while pilha:
                x,y = pilha.pop()
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    pos = (x+dx,y+dy)
                    if pos in livres and pos not in vistos:
                        vistos.add(pos)
                        pilha.append(pos)
            self.assertEqual(vistos, livres)

    def test_reversao_e_multiplas_teclas(self):
        j = s.acao_interface(s.nova_partida(), "jogar")
        s.solicitar_direcao(j, (-1,0))
        self.assertEqual(j["proxima_direcao"], (1,0))
        s.solicitar_direcao(j, (0,-1))
        s.solicitar_direcao(j, (-1,0))
        self.assertEqual(j["proxima_direcao"], (0,-1))

    def test_colisao_cauda_que_sai_e_obstaculo(self):
        j = s.acao_interface(s.nova_partida(), "jogar")
        j.update(cobra=[(5,5),(5,6),(4,6),(4,5)], direcao=(-1,0),
                 proxima_direcao=(-1,0), comida=(8,8))
        s.mover(j)
        self.assertEqual(j["estado"], "JOGANDO")
        j["obstaculos"].add((3,5))
        s.mover(j)
        self.assertEqual(j["estado"], "GAMEOVER")

    def test_pontuacao_e_moedas_uma_unica_vez(self):
        with patch.object(s, "salvar_dados") as salvar:
            j = s.nova_partida()
            j["pontos"] = 25
            dados = {"recorde": 10, "moedas": 8}
            s.finalizar(j, dados)
            s.finalizar(j, dados)
            self.assertEqual(dados, {"recorde": 25, "moedas": 33})
            self.assertEqual(salvar.call_count, 1)

    def test_movimento_independente_do_fps(self):
        posicoes = []
        for fps in (30,60,120):
            j = s.acao_interface(s.nova_partida(), "jogar")
            j["comida"] = (0,0)
            for _ in range(fps):
                s.atualizar(j, 1/fps)
            posicoes.append(j["cobra"][0])
        self.assertEqual(len(set(posicoes)), 1)

    def test_reinicio_limpa_partida(self):
        j = s.nova_partida()
        j.update(fase=2, pontos=42, estado="VITORIA", obstaculos={(11,7)})
        j = s.acao_interface(j, "reiniciar")
        self.assertEqual((j["fase"], j["pontos"], j["estado"]), (0,0,"JOGANDO"))
        self.assertFalse(j["obstaculos"])


class InterfaceSnake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1000,650))
        cls.visual = VisualSnake()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_telas_fases_e_recursos(self):
        tela = pygame.Surface((1000,650))
        j = s.nova_partida()
        dados = {"recorde": 45, "moedas": 120}
        for fase in range(3):
            j.update(fase=fase, limites=s.FASES[fase]["limites"],
                     obstaculos=set(s.OBSTACULOS[fase]), contagem=2)
            for estado in ("INICIO","AJUDA","JOGANDO","PAUSADO","TRANSICAO","GAMEOVER","VITORIA"):
                j["estado"] = estado
                self.visual.desenhar(tela,j,dados,14,(-1,-1),s.FASES,s.OBSTACULOS)
        for img in self.visual.sprites.values():
            self.assertNotEqual(img.get_masks()[3], 0)

    def test_mouse_e_proporcao(self):
        for tamanho in ((1000,650),(1280,720),(800,600),(1920,1080),(650,1000)):
            r = viewport(tamanho)
            self.assertLess(abs(r.w/r.h - 1000/650), 0.005)
            for estado in ("INICIO","AJUDA","PAUSADO","GAMEOVER","VITORIA"):
                for btn in botoes(estado).values():
                    real = (r.x+btn.centerx*r.w/1000,r.y+btn.centery*r.h/650)
                    self.assertTrue(btn.collidepoint(mouse_logico(real,tamanho)))
            self.visual.apresentar(pygame.Surface((1000,650)),pygame.Surface(tamanho))
        self.assertEqual(mouse_logico((0,0),(1280,720)),(-100,-100))

    def test_fonte_acentos_e_legibilidade(self):
        sem = self.visual.fonte.render("VOCE MORREU", 3)
        com = self.visual.fonte.render("VOC? MORREU", 3)
        self.assertNotEqual(pygame.image.tostring(sem,"RGBA"),pygame.image.tostring(com,"RGBA"))
        self.assertLess(self.visual.fonte.render("MISS?O CONCLU?DA",5).get_width(),800)

    def test_loop_cliques_esc_e_restauracao_janela(self):
        class FimTeste(Exception): pass
        class Relogio:
            frame = 0
            def tick(self, fps):
                ctx = sys._getframe(1).f_locals
                estados = {0:"AJUDA",1:"INICIO",2:"JOGANDO",3:"PAUSADO",
                           4:"JOGANDO",5:"PAUSADO",6:"INICIO"}
                if ctx["jogo"]["estado"] != estados[self.frame]:
                    raise AssertionError((self.frame,ctx["jogo"]["estado"]))
                self.frame += 1
                if self.frame == 7: raise FimTeste()
                return 17
        r = Relogio()
        def eventos():
            if r.frame in (1,3,4,5):
                return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)]
            pos = {0:botoes("INICIO")["ajuda"].center,
                   2:botoes("INICIO")["jogar"].center,
                   6:botoes("PAUSADO")["menu"].center}[r.frame]
            return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)]
        with patch.object(pygame.event,"get",eventos),patch.object(s,"salvar_dados"):
            with self.assertRaises(FimTeste):
                s.jogar_snake(pygame.display.get_surface(),r)
        self.assertEqual(pygame.display.get_surface().get_size(),(1000,650))


if __name__ == "__main__":
    unittest.main()
