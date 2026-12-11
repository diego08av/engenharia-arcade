import test_support
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import pygame
from games.achievements import Conquistas
from games.statistics_ui import coletar_estatisticas,TelaEstatisticas


class EstatisticasTest(unittest.TestCase):
    def setUp(self):
        pygame.init();pygame.display.set_mode((1000,650))
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.servico=Conquistas(Path(self.tmp.name)/"conquistas.json")

    def tearDown(self):pygame.quit()

    def test_formado_exige_vitoria_e_periodo_dez(self):
        self.servico.evento("aventura",periodo=10,vitoria=False)
        self.servico.evento("aventura",periodo=9,vitoria=True)
        self.assertNotIn("city_diploma",self.servico.obtidas)
        self.servico.evento("aventura",periodo=10,vitoria=True)
        self.assertIn("city_diploma",self.servico.obtidas)
        self.servico.fila.clear()
        self.servico.evento("aventura",periodo=10,vitoria=True)
        self.assertFalse(self.servico.fila)
        self.assertIn("city_diploma",Conquistas(self.servico.caminho).obtidas)

    def test_novas_conquistas_mecanicas_distintas_e_limites(self):
        self.servico.evento("aventura",periodo=5,moedas=49,mecanicas=["molas"]*5)
        self.assertFalse(self.servico.obtidas)
        self.servico.evento("aventura",periodo=6,moedas=50,mecanicas=("molas","moveis","vento","blocos","laser"))
        self.assertEqual(set(self.servico.obtidas),{"city_metade","city_bolsa","city_inventor"})

    def test_contagens_novas_preservam_dados_anteriores(self):
        # Simula uma conquista de conclusao existente antes da ampliacao do catalogo.
        self.servico.obtidas["complete"]={"obtida_em":"2026-01-01T00:00:00+00:00"}
        self.servico.stats["campo_futuro"]=42
        self.servico.evento("aventura_inicio")
        self.servico.evento("aventura_fim",moedas=12,eliminados=3,vitoria=True)
        outro=Conquistas(self.servico.caminho)
        self.assertEqual(outro.stats["aventura_partidas"],1)
        self.assertEqual(outro.stats["aventura_vitorias"],1)
        self.assertEqual(outro.stats["aventura_moedas"],12)
        self.assertEqual(outro.stats["campo_futuro"],42)
        self.assertIn("complete",outro.obtidas)

    def test_vitoria_real_da_aventura_desbloqueia_formado_uma_vez(self):
        from games.city_adventure_model import Aventura
        from games.city_adventure import jogar_aventura,botoes_aventura
        from games.city_visual import VisualCity
        j=Aventura();j.periodo=10;j.carregar_periodo();j.contagem=0
        j.x=j.comprimento-129
        class Relogio:
            def tick(self,fps):return 17
        eventos=iter([[],[pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=botoes_aventura("VITORIA")["menu"].center)]])
        dados={"recorde":123,"moedas":4}
        with patch("games.city_adventure.Aventura",return_value=j),patch("games.achievements.obter_conquistas",return_value=self.servico),patch.object(pygame.event,"get",side_effect=lambda:next(eventos)),patch("games.city_adventure.salvar_dados"):
            self.assertTrue(jogar_aventura(pygame.display.get_surface(),Relogio(),VisualCity(),dados,False))
        self.assertEqual(j.estado,"VITORIA")
        self.assertIn("city_diploma",self.servico.obtidas)
        self.assertEqual(self.servico.stats["aventura_vitorias"],1)
        self.assertEqual(dados["recorde"],123)

    def test_menu_arte_preservada_e_seis_areas_separadas(self):
        import main
        with patch.object(main,"tela",pygame.display.get_surface()),patch.object(pygame.mouse,"get_pos",return_value=(-1,-1)):
            main.desenhar_menu()
            for pos in ((200,270),(500,320),(750,300),(940,70)):
                self.assertEqual(main.tela.get_at(pos),main.fundo_menu.get_at(pos))
        areas=[j["rect"] for j in main.jogos]+[main.CONQUISTAS_RECT,main.ESTATISTICAS_RECT,main.CREDITOS_RECT]
        for i,r in enumerate(areas):
            self.assertTrue(pygame.Rect(0,0,1000,650).contains(r))
            self.assertFalse(any(r.colliderect(outro) for outro in areas[i+1:]))

    def test_contadores_por_jogo_morte_zero_pontos_e_sem_duplicacao(self):
        from games.session_stats import SessaoPartida,contadores,IDS
        for jogo in IDS:
            sessao=SessaoPartida(self.servico,jogo)
            self.assertFalse(sessao.finalizar(morte=True))
            sessao.iniciar()
            sessao.finalizar(pontos=0,morte=True)
            sessao.finalizar(pontos=9999,moedas=9999,morte=True)
            sessao.iniciar()
            sessao.finalizar(pontos=100,moedas=8,abates=3)
            sessao.iniciar()
            sessao.finalizar(pontos=50,moedas=2,abates=1,vitoria=True)
            self.assertEqual(contadores(self.servico,jogo),{"partidas":3,"mortes":1,"recorde":100,"moedas_ganhas":10,"abates":4,"vitorias":1})
        reaberto=Conquistas(self.servico.caminho)
        self.assertEqual(contadores(reaberto,"snake")["mortes"],1)

    def test_partidas_legadas_preservadas_e_registros_independentes(self):
        from games.session_stats import SessaoPartida,contadores
        self.servico.stats["flappy_partidas"]=17
        self.servico.stats["aventura_partidas"]=5
        for jogo in ("flappy","city_aventura"):
            sessao=SessaoPartida(self.servico,jogo);sessao.iniciar();sessao.finalizar(pontos=5)
        self.assertEqual(contadores(self.servico,"flappy")["partidas"],18)
        self.assertEqual(contadores(self.servico,"city_aventura")["partidas"],6)
        self.assertEqual(contadores(self.servico,"city_corrida")["recorde"],0)

    def test_fechar_city_durante_animacao_fatal_conta_morte(self):
        from games import city_escape
        from games.session_stats import contadores
        import sys
        class Relogio:
            def tick(self,fps):
                sys._getframe(1).f_locals["mundo"].estado="DANO"
                return 17
        eventos=iter([[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)],[pygame.event.Event(pygame.QUIT)]])
        with patch("games.achievements.obter_conquistas",return_value=self.servico),patch.object(pygame.event,"get",side_effect=lambda:next(eventos)),patch.object(city_escape,"salvar_dados"),patch("games.city_model.salvar_dados"):
            self.assertFalse(city_escape.jogar_city_escape(pygame.display.get_surface(),Relogio()))
        self.assertEqual(contadores(self.servico,"city_corrida")["partidas"],1)
        self.assertEqual(contadores(self.servico,"city_corrida")["mortes"],1)

    def test_estatisticas_somente_leitura_sem_duplicar_moedas(self):
        self.servico.evento("creditos")
        antes=self.servico.caminho.read_bytes()
        self.servico.stats["flappy_partidas"]=7
        with patch("games.flappy.carregar_dados",return_value={"recorde":20,"moedas":10}),patch("games.snake.carregar_dados",return_value={"recorde":30,"moedas":20}),patch("games.city_model.carregar_dados",return_value={"recorde":1000,"moedas":40,"aventura_recorde":2000,"aventura_periodo":8}):
            resumo,cartoes=coletar_estatisticas(self.servico)
        self.assertEqual(resumo["moedas"],70)
        self.assertEqual(dict(cartoes[0][2])["PARTIDAS REGISTRADAS"],"7")
        self.assertEqual(dict(cartoes[3][2])["MELHOR PERIODO"],"8 / 10")
        self.assertEqual(antes,self.servico.caminho.read_bytes())

    def test_render_cache_e_voltar(self):
        tela=TelaEstatisticas(self.servico)
        with patch("games.statistics_ui.coletar_estatisticas",return_value=({"moedas":0,"conquistas":0,"total":30},())) as carregar:
            tela.atualizar_dados()
            for _ in range(10):tela.desenhar(pygame.display.get_surface())
            carregar.assert_called_once()
        self.assertEqual(tela.evento(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)),"voltar")
        self.assertEqual(tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=tela.VOLTAR.center)),"voltar")

    def test_menu_estatisticas_mouse_teclado_e_retorno(self):
        import main,sys
        class Relogio:
            frame=0
            def tick(self,fps):
                estado=sys._getframe(1).f_locals["estado"]
                esperado=("ESTATISTICAS","MENU","ESTATISTICAS","MENU")
                if estado!=esperado[self.frame]:raise AssertionError((self.frame,estado))
                self.frame+=1
                return 17
        r=Relogio()
        def eventos():
            if r.frame==0:return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=main.ESTATISTICAS_RECT.center)]
            if r.frame==4:return [pygame.event.Event(pygame.QUIT)]
            return [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_s if r.frame==2 else pygame.K_ESCAPE)]
        with patch.object(main,"tela",pygame.display.get_surface()),patch.object(main,"relogio",r),patch.object(pygame.event,"get",eventos):
            main.main()
