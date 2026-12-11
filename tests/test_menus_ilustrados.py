import test_support
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
from unittest.mock import patch
import pygame


class MenusIlustradosTest(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1000,650))

    def tearDown(self):
        pygame.quit()

    def test_mapas_nao_alteram_regras_e_render_cache(self):
        from games.snake_visual import VisualSnake,botoes
        from games.snake import nova_partida,acao_interface,FASES,OBSTACULOS
        visual=VisualSnake()
        jogo=acao_interface(nova_partida(),"mapas")
        self.assertEqual(jogo["estado"],"MAPAS")
        tela=pygame.display.get_surface()
        dados={"recorde":45,"moedas":10,"skin":"ciano","mapa_visual":2}
        for estado in ("INICIO","MAPAS","SKINS","PAUSADO","GAMEOVER","JOGANDO"):
            jogo["estado"]=estado
            visual.desenhar(tela,jogo,dados,0,(-1,-1),FASES,OBSTACULOS)
        with patch.object(pygame.transform,"scale",side_effect=AssertionError("Escala repetida")):
            for estado in ("INICIO","MAPAS","SKINS","PAUSADO","GAMEOVER","JOGANDO"):
                jogo["estado"]=estado
                visual.desenhar(tela,jogo,dados,0,(-1,-1),FASES,OBSTACULOS)
        self.assertEqual(jogo["fase"],0)
        self.assertEqual(jogo["velocidade"],FASES[0]["velocidade"])
        self.assertEqual(jogo["mapa_visual"],2)
        self.assertEqual(len(botoes("MAPAS")),4)

    def test_city_paineis_abrem_modos_distintos(self):
        from games import city_escape
        from games.city_visual import botoes
        escolhas = botoes("INICIO")
        self.assertFalse(escolhas["jogar"].colliderect(escolhas["aventura"]))
        eventos = iter([
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=escolhas["aventura"].center)],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=escolhas["arcade"].center)]])
        with patch.object(pygame.event,"get",side_effect=lambda:next(eventos)),patch("games.campaign.jogar_campanha",return_value=True) as aventura,patch.object(city_escape,"salvar_dados"):
            self.assertTrue(city_escape.jogar_city_escape(pygame.display.get_surface(),pygame.time.Clock()))
            aventura.assert_called_once()

    def test_areas_clicaveis_separadas_e_arte_preservada(self):
        from games.menu_art import MenusIlustrados,AREAS
        menus=MenusIlustrados(tuple(AREAS))
        tela=pygame.display.get_surface()
        for nome,areas in menus.areas.items():
            menus.desenhar(tela,nome,(-1,-1))
            self.assertEqual(pygame.image.tobytes(tela,"RGB"),pygame.image.tobytes(menus.imagens[nome],"RGB"))
            rects=list(areas.values())
            for i,rect in enumerate(rects):
                self.assertTrue(tela.get_rect().contains(rect))
                self.assertFalse(any(rect.colliderect(outro) for outro in rects[i+1:]))
