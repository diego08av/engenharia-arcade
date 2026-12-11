import test_support
import unittest
import pygame
from games import snake
from games.snake_visual import caminho_cobra, VisualSnake, SKINS, botoes


class SkinsEMovimento(unittest.TestCase):
    def test_curva_interpolada_preserva_caminho_ortogonal(self):
        jogo = snake.nova_partida()
        jogo.update(estado="JOGANDO", comida=(1, 1))
        snake.solicitar_direcao(jogo, (0, -1))
        snake.mover(jogo)
        jogo["acumulador"] = 0.5 / jogo["velocidade"]
        pontos = caminho_cobra(jogo)
        self.assertEqual(pontos[0], (20, 10.5))
        self.assertEqual(pontos[-1], (18.5, 11))
        for a, b in zip(pontos, pontos[1:]):
            self.assertTrue(a[0] == b[0] or a[1] == b[1])
        snake.acao_interface(jogo, "pausar")
        antes = caminho_cobra(jogo)
        snake.atualizar(jogo, 1)
        self.assertEqual(caminho_cobra(jogo), antes)
        snake.acao_interface(jogo, "continuar")
        self.assertEqual(caminho_cobra(jogo), antes)

    def test_tela_e_skins_renderizam_em_todos_estados(self):
        pygame.init()
        pygame.display.set_mode((1000, 650))
        try:
            visual = VisualSnake()
            tela = pygame.Surface((1000, 650))
            jogo = snake.nova_partida()
            for skin in SKINS:
                for estado in ("INICIO", "SKINS", "JOGANDO", "PAUSADO", "GAMEOVER", "VITORIA"):
                    jogo["estado"] = estado
                    visual.desenhar(tela, jogo, {"recorde": 45, "moedas": 0, "skin": skin},
                                    0, (-1, -1), snake.FASES, snake.OBSTACULOS)
            self.assertEqual(len([k for k in botoes("SKINS") if k.startswith("skin_")]), len(SKINS))
            jogo = snake.acao_interface(jogo, "skins")
            self.assertEqual(jogo["estado"], "SKINS")
            self.assertEqual(snake.acao_interface(jogo, "voltar")["estado"], "INICIO")
        finally:
            pygame.quit()
