import test_support
import os
import json
import random
import tempfile
from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import patch
import pygame
from games.achievements import Conquistas,CATALOGO,DEFINICOES,caminho_padrao
from games import snake,city_model as city


class ConquistasTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arquivo=Path(self.tmp.name)/"conquistas.json"
        self.s=Conquistas(self.arquivo)

    def test_catalogo_30_ids_e_categorias(self):
        self.assertEqual(len(DEFINICOES),30)
        self.assertEqual(Counter(r[4] for r in CATALOGO),
                         {"City Escape":12,"Snake":8,"Flappy Bird":5,"Geral":5})

    def test_desbloqueia_uma_vez_salva_data_e_reabre(self):
        self.s.evento("creditos")
        data=self.s.obtidas["thanks"]["obtida_em"]
        self.s.evento("creditos")
        self.assertEqual(list(self.s.fila),["thanks"])
        outro=Conquistas(self.arquivo)
        self.assertEqual(outro.obtidas["thanks"]["obtida_em"],data)
        self.assertFalse(outro.fila)

    def test_todas_condicoes_e_completa_por_ultimo(self):
        self.assertFalse(self.s.desbloquear("complete"))
        self.s.evento("city",velocidade=620,maxima=620,sonic=True,avioes=20,
                      eliminados=30,alta_velocidade=60,tempo=180)
        self.s.evento("city_fim",motivo="menu",tempo=180,colisoes=0)
        self.s.evento("snake",pontos=45,comprimento=48,engrenagens=10,sp=True,vitoria=True,fase=2)
        from games.snake_skins import SKINS
        for skin in SKINS:
            self.s.evento("snake_inicio", skin=skin, disponiveis=list(SKINS))
        for i in range(10):
            self.s.evento("flappy_inicio",skin=("CLASSICO","ROBO","HEROI")[i%3],
                          disponiveis=["CLASSICO","ROBO","HEROI"])
        self.s.evento("flappy",pontos=50)
        self.s.evento("creditos")
        self.s.evento("future")
        self.s.evento("chosen")
        self.s.evento("aventura",periodo=10,vitoria=True,moedas=50,mecanicas=("blocos","molas","moveis","vento","escudos"))
        self.assertEqual(self.s.quantidade,30)
        self.assertEqual(self.s.fila[-1],"complete")
        self.assertEqual(len(self.s.fila),30)

    def test_multiverso_nao_conta_conquistas_gerais(self):
        self.s.evento("creditos")
        self.s.evento("future")
        self.s.evento("chosen")
        self.assertNotIn("multiverse",self.s.obtidas)
        self.s.evento("snake",pontos=1)
        self.s.evento("flappy",pontos=1)
        self.assertNotIn("multiverse",self.s.obtidas)
        self.s.evento("city",eliminados=1)
        self.assertIn("multiverse",self.s.obtidas)

    def test_skins_dinamicas_so_contam_inicio(self):
        disponiveis=["CLASSICO","ROBO","HEROI","FUTURA"]
        for skin in disponiveis[:-1]:
            self.s.evento("flappy_inicio",skin=skin,disponiveis=disponiveis)
        self.assertNotIn("flappy_skins",self.s.obtidas)
        self.s.evento("flappy_inicio",skin="FUTURA",disponiveis=disponiveis)
        self.assertIn("flappy_skins",self.s.obtidas)
        self.assertEqual(Conquistas(self.arquivo).stats["flappy_partidas"],4)

    def test_secretas_ocultas_ate_desbloqueio(self):
        d=self.s.estado("future")
        self.assertEqual(d["descricao"],"???")
        self.assertNotEqual(d["nome"],DEFINICOES["future"]["nome"])
        self.s.evento("future")
        self.assertEqual(self.s.estado("future")["nome"],DEFINICOES["future"]["nome"])

    def test_intocavel_exige_fim_pelo_menu_e_sem_colisao(self):
        for motivo,tempo,colisoes in (("morte",200,0),("menu",179,0),("menu",200,1)):
            self.s.evento("city_fim",motivo=motivo,tempo=tempo,colisoes=colisoes)
        self.assertNotIn("city_clean",self.s.obtidas)
        self.s.evento("city_fim",motivo="menu",tempo=180,colisoes=0)
        self.assertIn("city_clean",self.s.obtidas)

    def test_corrupcao_backup_e_campos_futuros(self):
        self.s.dados["futuro"]="preservar"
        self.s.evento("creditos")
        self.s.evento("future")
        self.arquivo.write_text("{")
        recuperado=Conquistas(self.arquivo)
        self.assertIn("thanks",recuperado.obtidas)
        self.assertEqual(recuperado.dados["futuro"],"preservar")
        self.arquivo.with_suffix(".bak").unlink()
        self.arquivo.write_text('{"desbloqueadas":{"thanks":4},"estatisticas":[]}')
        self.assertFalse(Conquistas(self.arquivo).obtidas)

    def test_migracao_legada_nao_sobrescreve_progresso(self):
        from games.progress import migrar_legados
        origem=Path(self.tmp.name)/"legado"
        destino=Path(self.tmp.name)/"appdata"
        origem.mkdir();destino.mkdir()
        (origem/"progresso.json").write_text('{"recorde":88}')
        (origem/"snake_progresso.json").write_text('{"recorde":45}')
        (destino/"progresso.json").write_text('{"recorde":100}')
        migrar_legados([origem],destino)
        self.assertEqual(json.loads((destino/"progresso.json").read_text())["recorde"],100)
        self.assertEqual(json.loads((destino/"snake_progresso.json").read_text())["recorde"],45)

    def test_caminho_windows_appdata_fora_do_projeto(self):
        with patch.dict(os.environ,{"LOCALAPPDATA":self.tmp.name},clear=False):
            with patch.dict(os.environ):
                os.environ.pop("ARCADE_ACHIEVEMENTS_PATH",None)
                self.assertEqual(caminho_padrao(),Path(self.tmp.name)/"EngenhariaArcade/dados/conquistas.json")


class EventosReais(unittest.TestCase):
    def test_sp_20_porcento_por_partida_e_no_maximo_um(self):
        total=0
        for seed in range(5000):
            j=snake.nova_partida(random.Random(seed))
            total+=j["comida_tipo"]=="spfc"
            for _ in range(12):
                snake.gerar_alimento(j)
                self.assertNotEqual(j["comida_tipo"],"spfc")
                self.assertNotIn(j["comida"],j["cobra"])
                self.assertTrue(snake.dentro(j["comida"],snake.FASES[j["fase"]]["limites"]))
        self.assertTrue(900<total<1100,total)

    def test_coleta_sp_e_engrenagens_valem_um_ponto(self):
        for tipo in ("spfc","engrenagem"):
            j=snake.nova_partida(random.Random(3))
            j.update(estado="JOGANDO",comida=(21,11),comida_tipo=tipo)
            snake.mover(j)
            self.assertEqual(j["pontos"],1)
            self.assertEqual(j["sp_coletado"],tipo=="spfc")
            self.assertEqual(j["engrenagens"],int(tipo=="engrenagem"))

    def test_velocidade_maxima_real_e_atingivel_sem_salto(self):
        self.assertEqual(city.dificuldade(180)["velocidade"],city.VELOCIDADE_MAXIMA)
        for t in (120,180):
            self.assertLess(abs(city.dificuldade(t-.001)["velocidade"]-
                                city.dificuldade(t+.001)["velocidade"]),.01)

    def test_aviao_so_conta_se_ultrapassado_sem_colidir(self):
        m=city.Mundo(1);m.estado="JOGANDO"
        aviao=city.Entidade("aviao_ciano",x=180)
        m.entidades=[aviao]
        m.atualizar(city.PASSO)
        self.assertEqual(m.avioes_evitados,0)
        aviao.x=40
        m.atualizar(city.PASSO)
        self.assertEqual(m.avioes_evitados,1)
        m.atualizar(city.PASSO)
        self.assertEqual(m.avioes_evitados,1)
        aviao=city.Entidade("aviao_ciano",x=40)
        aviao.atingiu_jogador=True
        m.entidades=[aviao]
        m.atualizar(city.PASSO)
        self.assertEqual(m.avioes_evitados,1)

    def test_colisao_com_escudo_tambem_invalida_intocavel(self):
        m=city.Mundo(1);m.estado="JOGANDO"
        m.jogador.escudo=True
        m.entidades=[city.Entidade("caixa",x=150)]
        m.atualizar(city.PASSO)
        self.assertEqual(m.colisoes,1)
        self.assertEqual(m.estado,"JOGANDO")


class InterfaceConquistas(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1000,650))
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.s=Conquistas(Path(self.tmp.name)/"c.json")

    def tearDown(self):
        pygame.quit()

    def test_icones_rolagem_filtros_e_datas(self):
        from games.achievements_ui import TelaConquistas,ASSETS
        self.s.evento("creditos")
        p=TelaConquistas(self.s)
        for ident,d in DEFINICOES.items():
            self.assertTrue((ASSETS/"icons"/d["icone"]).is_file(),ident)
        tela=pygame.Surface((1000,650))
        for fracao in (0,.2,.5,.8,1):
            p.rolagem=p.limite()*fracao
            p.desenhar(tela)
        p.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=p.areas["jogo"].center))
        self.assertEqual(len(p.filtradas()),12)
        self.assertEqual(p.evento(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)),"voltar")

    def test_fila_4_segundos_sem_repeticao_e_resolucao(self):
        from games.achievements_ui import Notificacoes
        n=Notificacoes(self.s)
        self.s.evento("creditos");self.s.evento("future")
        n.atualizar(0,False)
        self.assertEqual(n.atual,"thanks")
        for size in ((1000,650),(640,480),(1920,1080)):
            n.tempo=1
            n.desenhar(pygame.Surface(size))
        n.tempo=0
        n.atualizar(3.9,False)
        self.assertEqual(n.atual,"thanks")
        n.atualizar(.1,False)
        self.assertIsNone(n.atual)
        n.atualizar(0,False)
        self.assertEqual(n.atual,"future")

    def test_menu_abre_conquistas_e_creditos_desbloqueia_obrigado(self):
        import main,sys
        from games.achievements import obter_conquistas
        servico=obter_conquistas()
        class Relogio:
            frame=0
            def tick(self,fps):
                estado=sys._getframe(1).f_locals["estado"]
                esperado={0:"CONQUISTAS",1:"MENU",2:"CREDITOS",3:"MENU"}
                if estado!=esperado[self.frame]:raise AssertionError((estado,self.frame))
                self.frame+=1
                return 17
        r=Relogio()
        def eventos():
            if r.frame==0:return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=main.CONQUISTAS_RECT.center)]
            if r.frame==4:return [pygame.event.Event(pygame.QUIT)]
            return [pygame.event.Event(pygame.KEYDOWN,key={1:pygame.K_ESCAPE,2:pygame.K_c,3:pygame.K_ESCAPE}[r.frame])]
        with patch.object(main,"tela",pygame.display.get_surface()),patch.object(main,"relogio",r),patch.object(pygame.event,"get",eventos):
            main.main()
        self.assertIn("thanks",servico.obtidas)


if __name__=="__main__":
    unittest.main()
