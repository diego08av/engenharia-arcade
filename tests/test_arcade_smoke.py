import test_support  # Persistencia isolada dos dados do usuario.
"""Verificacoes de regressao dos minijogos e do menu principal."""
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import sys
import unittest
from unittest.mock import patch
import pygame


class ArcadeSmoke(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1000,650))

    def tearDown(self):
        pygame.quit()

    def test_flappy_dois_mapas_pausa_morte_reinicio(self):
        from games import flappy
        from games.achievements import obter_conquistas
        from games.session_stats import contadores
        class FimTeste(Exception): pass
        for mapa in ("CLASSICO","NOVA_YORK"):
            antes=contadores(obter_conquistas(),"flappy")
            class Relogio:
                frame=0
                def tick(self,fps):
                    contexto=sys._getframe(1).f_locals
                    esperados={0:"MAPAS",1:"MAPAS",2:"JOGANDO",3:"PAUSADO",4:"JOGANDO",
                               5:"GAMEOVER",6:"JOGANDO",7:"JOGANDO"}
                    if contexto["estado"]!=esperados[self.frame]:
                        raise AssertionError((mapa,self.frame,contexto["estado"]))
                    if self.frame==4:
                        contexto["jogo"]["y"]=700
                    self.frame+=1
                    if self.frame==8: raise FimTeste()
                    return 17
            r=Relogio()
            def eventos():
                if r.frame in (3,4):
                    return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_p)]
                if r.frame==6:
                    return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE)]
                pos={0:(500,380),1:((300,250) if mapa=="CLASSICO" else (690,250)),2:(500,515)}
                if r.frame in pos:
                    return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos[r.frame])]
                return []
            with patch.object(pygame.event,"get",eventos),patch.object(flappy,"salvar_dados"):
                with self.assertRaises(FimTeste):
                    flappy.jogar_flappy(pygame.display.get_surface(),r)
            depois=contadores(obter_conquistas(),"flappy")
            self.assertEqual(depois["partidas"],antes["partidas"]+2)
            self.assertEqual(depois["mortes"],antes["mortes"]+1)

    def test_main_abre_tres_jogos_e_retorna_ao_menu(self):
        import main
        from games import flappy,city_escape,city_model,snake
        escolhidos=[]
        class Relogio:
            def tick(self,fps): return 17
        def eventos():
            chamador=sys._getframe(1).f_code.co_name
            if chamador=="main":
                if len(escolhidos)<3:
                    tecla=(pygame.K_1,pygame.K_2,pygame.K_3)[len(escolhidos)]
                    escolhidos.append(tecla)
                    return [pygame.event.Event(pygame.KEYDOWN,key=tecla)]
                return [pygame.event.Event(pygame.QUIT)]
            return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)]
        with patch.object(pygame.event,"get",eventos),patch.object(main,"relogio",Relogio()),              patch.object(flappy,"salvar_dados"),patch.object(snake,"salvar_dados"),              patch.object(city_escape,"salvar_dados"),patch.object(city_model,"salvar_dados"):
            main.main()
        self.assertEqual(escolhidos,[pygame.K_1,pygame.K_2,pygame.K_3])


if __name__=="__main__":
    unittest.main()
