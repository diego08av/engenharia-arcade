import test_support
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import copy
import json
import math
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import pygame
from games.campaign_levels import FASES
from games.campaign_progress import ProgressoCampanha
from games.campaign_puzzles import Puzzle
from games.campaign_model import Campanha
from games.city_adventure_model import PASSO


def mundo(n=1):
    j=Campanha(n,ProgressoCampanha({"moedas":0}));j.contagem=0
    return j


class CampanhaTest(unittest.TestCase):
    def test_percurso_real_tcc_e_chefe_sem_invulnerabilidade(self):
        from campaign_driver import ir,acionar
        j=mundo(10)
        ir(j,1620,450);acionar(j);ir(j,2400);ir(j,2860,450);acionar(j)
        ir(j,3080,340);ir(j,3290,230);acionar(j);ir(j,4300);ir(j,4750)
        def esperar_nucleo():
            for _ in range(1000):
                if j.boss_exposto:return
                if j.no_chao and j.puzzle.boss_etapa>=2 and 2.0<j.boss_tempo<2.3:j.pedir_pulo()
                j.atualizar(PASSO)
                self.assertNotEqual(j.estado,"GAMEOVER",(j.puzzle.boss_etapa,j.boss_tempo))
            self.fail("O nucleo nao abriu")
        esperar_nucleo();acionar(j)
        ir(j,4750,390);ir(j,4950,350);esperar_nucleo();acionar(j)
        ir(j,5350);esperar_nucleo();acionar(j);ir(j,5890)
        self.assertEqual(j.estado,"RESULTADO")
        self.assertEqual(j.puzzle.boss_etapa,3)

    def test_percursos_reais_das_tres_primeiras_fases(self):
        from campaign_driver import ir,acionar
        j=mundo(1)
        for x,piso in ((520,550),(1100,550),(1190,450),(1390,345),(1540,550),(2890,550)):ir(j,x,piso)
        self.assertEqual(j.estado,"RESULTADO")

        j=mundo(2)
        for x,piso in ((1310,550),(1600,550),(1710,450),(1850,355),(1950,270)):ir(j,x,piso)
        acionar(j);ir(j,2130,550);ir(j,3290,550)
        self.assertEqual(j.estado,"RESULTADO")
        j=mundo(3)
        ir(j,670);acionar(j)
        for x,piso in ((1290,550),(1430,450),(1630,340)):ir(j,x,piso)
        acionar(j);ir(j,1750);ir(j,2470);acionar(j);ir(j,3490)
        self.assertEqual(j.estado,"RESULTADO")

    def test_percursos_reais_dos_periodos_quatro_a_seis(self):
        from campaign_driver import ir,acionar
        j=mundo(4)
        ir(j,560,450);acionar(j)
        for x,piso in ((1080,550),(1400,450),(1580,340)):ir(j,x,piso)
        acionar(j)
        for x,piso in ((2120,550),(2360,450),(2550,340)):ir(j,x,piso)
        acionar(j);ir(j,3390)
        self.assertEqual(j.estado,"RESULTADO")
        j=mundo(5)
        ir(j,1290);acionar(j);ir(j,2020);acionar(j);ir(j,2450);ir(j,3690)
        self.assertEqual(j.estado,"RESULTADO")
        j=mundo(6)
        ir(j,600);acionar(j);ir(j,1500,450);ir(j,1710,340);acionar(j)
        ir(j,2150);ir(j,2810);acionar(j);ir(j,3590)
        self.assertEqual(j.estado,"RESULTADO")

    def test_percursos_reais_dos_periodos_sete_a_nove(self):
        from campaign_driver import ir,acionar
        j=mundo(7)
        ir(j,1680);acionar(j)
        for alvo in ("MOVER","ESPERAR","ATIVAR"):
            while j.puzzle.programa[j.cursor_programa]!=alvo:j.programa_tecla(pygame.K_UP)
            j.programa_tecla(pygame.K_RIGHT)
        j.programa_tecla(pygame.K_TAB);j.programa_tecla(pygame.K_RETURN)
        for _ in range(400):j.atualizar(PASSO)
        ir(j,3790);self.assertEqual(j.estado,"RESULTADO")
        j=mundo(8)
        ir(j,600);acionar(j);ir(j,1510,450);ir(j,1720,340);acionar(j);acionar(j)
        ir(j,2050);acionar(j);ir(j,2790);ir(j,4090)
        self.assertEqual(j.estado,"RESULTADO")
        j=mundo(9)
        ir(j,620);acionar(j);ir(j,1580,450);ir(j,1790,340);acionar(j)
        ir(j,2240);ir(j,2370,450);ir(j,2550,340);ir(j,2720,230);acionar(j)
        ir(j,2960);ir(j,3130,450);ir(j,3330,340);acionar(j)
        ir(j,3760);ir(j,4010);acionar(j);ir(j,4490)
        self.assertEqual(j.estado,"RESULTADO")
    def test_dez_definicoes_distintas_colecionaveis_estaveis(self):
        self.assertEqual(set(FASES),set(range(1,11)))
        self.assertEqual(len(set(f.plataformas for f in FASES.values())),10)
        for f in FASES.values():
            self.assertEqual(len(f.moedas),30)
            self.assertEqual(len({p[0] for p in f.moedas}),30)
            self.assertEqual(len(f.especiais),3)
            self.assertGreaterEqual(len(f.checkpoints),3)
            self.assertTrue(all(0<x<f.largura for _,x,y in f.moedas+f.especiais))

    def test_portao_nao_permite_vitoria_sem_puzzle_em_nenhuma_fase(self):
        for n in FASES:
            j=mundo(n);j.x=j.comprimento-120;j.atualizar(PASSO)
            self.assertNotEqual(j.estado,"RESULTADO",n)
            j.puzzle.resolvido=True;j.sincronizar_mecanismos();j.atualizar(PASSO)
            self.assertEqual(j.estado,"RESULTADO",n)
            self.assertTrue(j.progresso.fase(n)["concluida"])

    def test_progresso_desbloqueio_repeticao_e_100_porcento(self):
        dados={"recorde":999,"moedas":50,"futuro":{"x":1}}
        p=ProgressoCampanha(dados)
        self.assertTrue(p.liberada(1));self.assertFalse(p.liberada(2))
        for ident,_,_ in FASES[1].moedas:self.assertTrue(p.coletar(1,"moedas",ident))
        for ident,_,_ in FASES[1].especiais:p.coletar(1,"especiais",ident)
        p.concluir(1,30,600)
        self.assertEqual(p.estado(1),"100%")
        self.assertTrue(p.liberada(2))
        self.assertFalse(p.coletar(1,"especiais","e1"))
        self.assertFalse(p.coletar(1,"moedas","invalida"))
        outro=ProgressoCampanha(json.loads(json.dumps(dados)))
        self.assertEqual(outro.percentual(1),100)
        self.assertEqual(dados["recorde"],999);self.assertEqual(dados["futuro"],{"x":1})

    def test_moedas_reaparecem_e_creditam_ao_entrar_novamente(self):
        j=mundo();j.x=210;j.atualizar(PASSO)
        self.assertEqual(j.moedas,1);self.assertEqual(j.progresso.dados["moedas"],1)
        j2=Campanha(1,j.progresso);j2.contagem=0;j2.x=210;j2.atualizar(PASSO)
        self.assertEqual(j2.moedas,1);self.assertEqual(j2.progresso.dados["moedas"],2)
        self.assertEqual(j2.pontos,20)
        for _ in range(10):j2.atualizar(PASSO)
        self.assertEqual(j2.moedas,1)
        self.assertEqual(j2.progresso.dados["moedas"],2)
        self.assertEqual(j2.progresso.fase(1)["moedas"],["m00"])

    def test_reinicia_coleta_das_dez_fases_sem_apagar_progresso(self):
        p=ProgressoCampanha({"moedas":99,"recorde":1234})
        for n in FASES:
            for ident,_,_ in FASES[n].moedas:p.coletar(n,"moedas",ident)
            for ident,_,_ in FASES[n].especiais:p.coletar(n,"especiais",ident)
            p.concluir(n,42,900)
            j=Campanha(n,p)
            self.assertEqual(j.coleta,{"moedas":set(),"especiais":set()})
            self.assertEqual(j.pontos,0)
            self.assertEqual(p.percentual(n),100)
            self.assertTrue(p.fase(n)["concluida"])
            self.assertEqual(p.fase(n)["recorde"],900)
        self.assertEqual(p.dados["moedas"],99)
        self.assertEqual(p.dados["recorde"],1234)

    def test_exploracao_real_tres_moedas_especiais_calouro(self):
        from campaign_driver import ir
        j=mundo(1)
        for x,piso in ((750,450),(890,340),(990,235),(1290,550),(1700,435),(2050,550),(2250,450),(2380,340),(2510,230)):
            ir(j,x,piso)
        self.assertEqual(set(j.progresso.fase(1)["especiais"]),{"e1","e2","e3"})

    def test_retoma_checkpoint_sem_perder_coleta_ou_recompensar_duas_vezes(self):
        j=mundo(1);j.x=210;j.atualizar(PASSO);j.x=1040;j.atualizar(PASSO)
        j.sofrer_dano();self.assertEqual(j.estado,"GAMEOVER")
        retomada=Campanha(1,j.progresso);retomada.contagem=0
        self.assertEqual(retomada.x,1040)
        self.assertIn("m00",retomada.progresso.fase(1)["moedas"])
        self.assertEqual(retomada.progresso.dados["moedas"],1)

    def test_checkpoint_restabelece_mundo_puzzle_e_caixas(self):
        j=mundo(2);j.x=950;j.atualizar(PASSO)
        self.assertEqual(j.checkpoint_atual,950)
        j.caixas[0].x=1259;j.caixas[0].travada=True;j.puzzle.placas.add(0)
        j.salvar_checkpoint()
        outro=Campanha(2,j.progresso)
        self.assertEqual(outro.x,950);self.assertEqual(outro.caixas[0].x,1259)
        self.assertIn(0,outro.puzzle.placas)

    def test_fase_um_botoes_exigem_contato(self):
        j=mundo(1)
        self.assertFalse(j.interagir());self.assertFalse(j.puzzle.resolvido)
        j.x=505;j.atualizar(PASSO)
        self.assertIn("a",j.puzzle.ativos)
        j.x,j.y,j.vy=1365.,291.,0.
        j.atualizar(PASSO)
        self.assertTrue(j.puzzle.resolvido)
        self.assertEqual(j.solidos[j.indice_portao].y,800)

    def test_fase_dois_empurrar_caixas_ativa_plataforma_e_alavanca(self):
        j=mundo(2);j.robos=[]
        self.assertEqual(j.solidos[5].y,800)
        for i in range(2):
            j.x=j.caixas[i].x-j.largura
            for _ in range(240):j.atualizar(PASSO,1)
            self.assertIn(i,j.puzzle.placas)
        self.assertEqual(j.solidos[5].y,355)
        j.x,j.y=1923.,216.
        self.assertTrue(j.interagir())
        self.assertTrue(j.puzzle.resolvido)

    def test_fase_tres_sequencia_portas_e_sala_secreta(self):
        p=Puzzle(3)
        for c in ("3","1","2"):p.acionar(c)
        self.assertFalse(p.resolvido)
        p.acionar("3");self.assertTrue(p.resolvido)
        for c in ("1","3","2"):p.acionar(c)
        self.assertTrue(p.segredo)

    def test_termo_valvulas_gelo_e_ponte_segura(self):
        j=mundo(4)
        self.assertTrue(j.frageis)
        for c in ("1","2","3"):j.puzzle.acionar(c)
        j.sincronizar_mecanismos()
        self.assertTrue(j.puzzle.resolvido);self.assertFalse(j.frageis)
        j.x=1000;j.atualizar(.1,1)
        self.assertTrue(0<j.vx<j.velocidade)

    def test_resistencia_sobrecarga_recompoe_carrinho(self):
        j=mundo(5);j.caixas[0].x=2150
        j.mover_caixas(PASSO,0)
        self.assertEqual(j.caixas[0].x,1480)
        j.puzzle.acionar("contrapeso");j.puzzle.acionar("rota")
        j.caixas[0].x=2270;j.mover_caixas(PASSO,0)
        self.assertTrue(j.puzzle.resolvido)

    def test_agua_nadar_corrente_e_ordem_valvulas(self):
        j=mundo(6);j.x=1200;j.saltar_seguro=True
        j.atualizar(.1)
        self.assertLess(j.y,496);self.assertEqual(j.gravidade,430)
        self.assertNotEqual(j.x,1200)
        j.puzzle.acionar("saida");self.assertFalse(j.puzzle.resolvido)
        for c in ("entrada","pressao","saida"):j.puzzle.acionar(c)
        self.assertTrue(j.puzzle.resolvido)

    def test_programacao_erro_recuperavel_e_solucao_eficiente(self):
        p=Puzzle(7);p.executar()
        for _ in range(500):p.atualizar(PASSO)
        self.assertFalse(p.resolvido);self.assertTrue(p.erro)
        p.programa=["MOVER","ESPERAR","ATIVAR"];p.espera=.6;p.executar()
        for _ in range(400):p.atualizar(PASSO)
        self.assertTrue(p.resolvido);self.assertTrue(p.segredo)

    def test_painel_programacao_totalmente_por_teclado(self):
        j=mundo(7);j.x=1665
        j.interagir();self.assertTrue(j.painel_aberto)
        for alvo in ("MOVER","ESPERAR","ATIVAR"):
            while j.puzzle.programa[j.cursor_programa]!=alvo:j.programa_tecla(pygame.K_UP)
            j.programa_tecla(pygame.K_RIGHT)
        j.programa_tecla(pygame.K_TAB);j.programa_tecla(pygame.K_RETURN)
        self.assertFalse(j.painel_aberto)
        for _ in range(500):j.atualizar(PASSO)
        self.assertTrue(j.puzzle.resolvido)

    def test_aerodinamica_turbinas_abismo_planagem(self):
        j=mundo(8)
        for c in ("1","2","2","3"):j.puzzle.acionar(c)
        self.assertTrue(j.puzzle.resolvido)
        j.robos=[];j.x=2190;j.y=420;j.vy=-400;j.no_chao=False;j.saltar_seguro=True
        for _ in range(220):
            j.atualizar(PASSO,1)
            self.assertNotEqual(j.estado,"GAMEOVER")
        self.assertGreater(j.x,2720)

    def test_projeto_final_requer_cinco_sistemas(self):
        p=Puzzle(9)
        p.acionar("seguranca");self.assertFalse(p.resolvido)
        for c in ("circuito","bomba","plataforma","ventilacao","seguranca"):p.acionar(c)
        self.assertTrue(p.resolvido)

    def test_boss_nao_ataca_sem_aviso_e_exige_tres_etapas(self):
        j=mundo(10);j.robos=[]
        for c in ("energia","hidraulica","mecanismo"):j.puzzle.acionar(c)
        j.x=4450;j.tempo_fase=100.7;j.atualizar_boss()
        self.assertEqual(j.estado,"JOGANDO");self.assertFalse(j.boss_exposto)
        for etapa,(ident,x,y,tipo) in enumerate(j.definicao.controles[3:]):
            j.x=float(x-17);j.y=float(y-27);j.boss_inicio=j.tempo_fase
            j.interagir();self.assertEqual(j.puzzle.boss_etapa,etapa)
            j.tempo_fase+=4.6;j.interagir()
            self.assertEqual(j.puzzle.boss_etapa,etapa+1)
        self.assertTrue(j.puzzle.resolvido)

    def test_fps_e_repouso_preservados(self):
        pos=[]
        for fps in (30,60,144):
            j=mundo(1)
            for _ in range(fps):j.atualizar(1/fps,1)
            pos.append(j.x)
            for _ in range(240):j.atualizar(PASSO,0);self.assertTrue(j.no_chao)
            self.assertFalse(j.andando)
        self.assertLess(max(pos)-min(pos),.001)

    def test_render_dez_fases_mapa_resultado_e_cache(self):
        pygame.init();t=pygame.display.set_mode((1000,650))
        from games.city_visual import VisualCity
        from games.campaign_visual import VisualCampanha
        arte=VisualCampanha(VisualCity());progresso=ProgressoCampanha({})
        arte.mapa(t,progresso,1,(-1,-1))
        for n in FASES:
            j=mundo(n);arte.desenhar(t,j,(-1,-1))
            j.estado="RESULTADO";arte.desenhar(t,j,(-1,-1))
        with patch.object(pygame.transform,"scale",side_effect=AssertionError("Escala por frame")):
            for n in FASES:arte.desenhar(t,mundo(n),(-1,-1))
        pygame.quit()


class CampanhaInterfaceTest(unittest.TestCase):
    def setUp(self):
        pygame.init();pygame.display.set_mode((1000,650))
        from games.achievements import Conquistas
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.servico=Conquistas(Path(self.tmp.name)/"conquistas.json")

    def tearDown(self):pygame.quit()

    def executar(self,dados,eventos,fabrica=None):
        from games.campaign import jogar_campanha
        from games.city_visual import VisualCity
        class Relogio:
            def tick(self,fps):return 17
        sequencia=iter(eventos)
        contexto=patch("games.campaign.Campanha",side_effect=fabrica) if fabrica else patch("games.campaign.Campanha",wraps=Campanha)
        with patch("games.campaign.obter_conquistas",return_value=self.servico),patch.object(pygame.event,"get",side_effect=lambda:next(sequencia)),patch("games.campaign.salvar_dados") as salvar,contexto:
            resultado=jogar_campanha(pygame.display.get_surface(),Relogio(),VisualCity(),dados,False)
            return resultado,salvar.call_count

    def test_selecao_pausa_reinicio_checkpoint_e_voltar(self):
        def tecla(k):return pygame.event.Event(pygame.KEYDOWN,key=k)
        eventos=[[tecla(pygame.K_RETURN)],[tecla(pygame.K_ESCAPE)],[tecla(pygame.K_ESCAPE)],
                 [tecla(pygame.K_r)],[tecla(pygame.K_ESCAPE)],
                 [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(500,440))],[tecla(pygame.K_ESCAPE)]]
        dados={"recorde":987,"moedas":20}
        resultado,_=self.executar(dados,eventos)
        from games.session_stats import contadores
        self.assertTrue(resultado)
        self.assertEqual(contadores(self.servico,"city_aventura")["partidas"],2)
        self.assertEqual(contadores(self.servico,"city_aventura")["mortes"],0)
        self.assertEqual(dados["recorde"],987)
        self.assertIn("checkpoint",dados["campanha_v1"]["periodos"]["1"])

    def test_morte_nao_grava_em_todos_os_frames(self):
        def fabrica(n,p):
            j=Campanha(n,p);j.contagem=0;j.sofrer_dano();return j
        eventos=[[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)]]+[[] for _ in range(12)]+[[pygame.event.Event(pygame.QUIT)]]
        resultado,gravacoes=self.executar({"moedas":0},eventos,fabrica)
        from games.session_stats import contadores
        self.assertFalse(resultado);self.assertLessEqual(gravacoes,2)
        self.assertEqual(contadores(self.servico,"city_aventura")["mortes"],1)

    def test_vitoria_campanha_concede_formado_e_mantem_saves_antigos(self):
        dados={"recorde":9999,"aventura_recorde":8888,"moedas":42,"campo_futuro":123}
        p=ProgressoCampanha(dados)
        for n in range(1,10):p.concluir(n,20,100)
        def fabrica(n,progresso):
            j=Campanha(n,progresso);j.contagem=0;j.puzzle.resolvido=True
            j.x=j.comprimento-110;return j
        eventos=[[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RIGHT) for _ in range(9)]+[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)],
                 [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(650,450))],
                 [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)]]
        resultado,_=self.executar(dados,eventos,fabrica)
        self.assertTrue(resultado);self.assertIn("city_diploma",self.servico.obtidas)
        self.assertTrue(p.fase(10)["concluida"])
        self.assertEqual((dados["recorde"],dados["aventura_recorde"],dados["campo_futuro"]),(9999,8888,123))

class CampanhaAtualizacaoVisualTest(unittest.TestCase):
    def test_mapa_dez_alvos_distintos_sem_sobreposicao(self):
        from games.campaign_visual import areas_mapa
        areas=areas_mapa()
        self.assertEqual(set(areas),set(range(1,11)))
        for n,r in areas.items():
            self.assertTrue(pygame.Rect(0,140,1000,320).contains(r))
            self.assertFalse(any(r.colliderect(b) for m,b in areas.items() if m!=n))

    def test_esteira_forte_mas_superavel_nos_dois_sentidos(self):
        from games.campaign_model import VELOCIDADE_ESTEIRA_CHAO,VELOCIDADE_ESTEIRA_ALTA
        self.assertGreater(VELOCIDADE_ESTEIRA_CHAO,100)
        self.assertLess(VELOCIDADE_ESTEIRA_ALTA,265)
        deslocamentos=[]
        for eixo in (-1,0,1):
            j=mundo(2);j.x=450;j.y=496;j.anterior=(j.x,j.y)
            j.atualizar(.1,eixo);deslocamentos.append(j.x-450)
        self.assertLess(deslocamentos[0],deslocamentos[1])
        self.assertLess(deslocamentos[1],-10)
        self.assertGreater(deslocamentos[2],0)

    def test_transporte_sem_comando_nao_atravessa_parede(self):
        j=mundo(2);j.x=450;j.y=496;j.anterior=(j.x,j.y)
        j.solidos.append(pygame.Rect(420,460,20,90))
        for _ in range(60):j.atualizar(1/120,0)
        self.assertGreaterEqual(j.x,440)

    def test_assets_pixelados_de_cada_periodo(self):
        from games.city_visual import ASSETS
        for n in FASES:
            img=pygame.image.load(str(ASSETS/f'campanha_ui/periodo_{n:02d}.png'))
            self.assertEqual(img.get_size(),(32,32))
            self.assertTrue(img.get_flags() & pygame.SRCALPHA)

class CampanhaTransicoesVisuaisTest(CampanhaInterfaceTest):
    # Reutiliza o isolamento de dados e o controlador real da interface.
    def test_botao_proximo_carrega_periodo_seguinte(self):
        carregados=[]
        def fabrica(n,p):
            carregados.append(n)
            j=Campanha(n,p);j.contagem=0;j.puzzle.resolvido=True;j.x=j.comprimento-110
            return j
        eventos=[[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)],
                 [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(330,450))],
                 [pygame.event.Event(pygame.QUIT)]]
        self.executar({'moedas':0},eventos,fabrica)
        self.assertEqual(carregados,[1,2])

    def test_click_periodo_bloqueado_nao_inicia(self):
        from games.campaign_visual import areas_mapa
        eventos=[[pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=areas_mapa()[10].center)],
                 [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)]]
        def proibido(n,p):raise AssertionError('Periodo bloqueado iniciou')
        resultado,_=self.executar({'moedas':0},eventos,proibido)
        self.assertTrue(resultado)
