import test_support
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import unittest
from unittest.mock import patch
import pygame
from games.city_adventure_model import Aventura, Robo, PASSO


class AventuraTest(unittest.TestCase):
    def test_movimento_duas_direcoes_e_fps(self):
        posicoes = []
        for fps in (30,60,144):
            j = Aventura()
            for _ in range(fps): j.atualizar(1/fps,1)
            posicoes.append(j.x)
            for _ in range(fps): j.atualizar(1/fps,-1)
            self.assertAlmostEqual(j.x,80,places=5)
        self.assertLess(max(posicoes)-min(posicoes),.001)

    def test_salto_maior_e_sem_pulo_infinito(self):
        j = Aventura()
        j.pedir_pulo()
        menor = j.y
        for _ in range(55):
            j.atualizar(PASSO)
            menor = min(menor,j.y)
        self.assertGreater(496-menor,170)
        vy = j.vy
        j.pedir_pulo()
        j.atualizar(PASSO)
        self.assertGreater(j.vy,vy)

    def test_moedas_nao_duplicam(self):
        j = Aventura()
        j.x = 250
        j.atualizar(PASSO)
        self.assertEqual(j.moedas,1)
        for _ in range(50): j.atualizar(PASSO)
        self.assertEqual(j.moedas,1)

    def test_blocos_solidos_recompensa_unica(self):
        j = Aventura()
        j.periodo=2
        j.carregar_periodo()
        j.contagem=0
        i = next(iter(j.blocos))
        r = j.solidos[i]
        for _ in range(2):
            j.x,j.y,j.vy,j.no_chao = float(r.x+20),float(r.bottom+1),-300.0,False
            j.atualizar(PASSO)
            self.assertGreaterEqual(j.rect.top,r.bottom)
            self.assertEqual(j.vy,0)
        self.assertEqual(j.moedas,3)

    def test_pisao_e_lateral(self):
        j = Aventura()
        j.robos = [Robo(300,250,350,0)]
        j.x,j.y,j.vy,j.no_chao = 300.,461.,200.,False
        j.atualizar(PASSO)
        self.assertFalse(j.robos[0].vivo)
        self.assertLess(j.vy,0)
        self.assertEqual(j.eliminados,1)
        j = Aventura()
        j.robos = [Robo(80,40,120,0)]
        j.atualizar(PASSO)
        self.assertEqual(j.estado,"GAMEOVER")

    def test_dez_periodos_vitoria_e_geometria(self):
        j = Aventura()
        for periodo in range(1,11):
            self.assertEqual(j.periodo,periodo)
            # Todas as alturas e intervalos cabem no arco de salto configurado.
            self.assertTrue(all(550-r.top < 210 for r in j.solidos[1::2]))
            j.contagem=0
            j.x=j.comprimento-129
            j.atualizar(PASSO)
        self.assertEqual(j.estado,"VITORIA")

    def test_rota_completa_com_robo_sem_invulnerabilidade(self):
        j = Aventura()
        for _ in range(120*160):
            ameaças = [r for r in j.robos if r.vivo and 0 < r.x-j.x < 165]
            laser = any(-10 < r.x-j.x < 100 for r,_ in j.lasers)
            if (ameaças or laser) and j.no_chao:
                j.pedir_pulo()
            j.atualizar(PASSO,1)
            self.assertNotEqual(j.estado,"GAMEOVER",(j.periodo,j.x))
            if j.estado=="VITORIA": break
        self.assertEqual(j.estado,"VITORIA")

    def test_pose_parada_parede_e_contagem(self):
        from games.city_adventure import pose_aventura
        j=Aventura()
        j.atualizar(.1,1)
        self.assertTrue(j.andando)
        self.assertIn("passo",pose_aventura(j))
        j.atualizar(.1,0)
        self.assertFalse(j.andando)
        self.assertEqual(pose_aventura(j),"heroi_parado")
        for _ in range(480):
            j.atualizar(PASSO,0)
            self.assertTrue(j.no_chao)
            self.assertEqual(pose_aventura(j),"heroi_parado")
        j.x=0
        j.atualizar(.1,-1)
        self.assertEqual(pose_aventura(j),"heroi_parado")
        j.contagem=1
        j.andando=True
        self.assertEqual(pose_aventura(j),"heroi_parado")

    def test_mapas_unicos_progressao_e_mecanicas(self):
        from games.city_adventure_levels import PERIODOS
        self.assertEqual(len(set(c.nome for c in PERIODOS)),10)
        self.assertEqual(sorted(c.robos for c in PERIODOS),[c.robos for c in PERIODOS])
        geometrias=set()
        for n in range(1,11):
            j=Aventura();j.periodo=n;j.carregar_periodo()
            geometrias.add(tuple(tuple(r) for r in j.solidos))
        self.assertEqual(len(geometrias),10)
        self.assertEqual(PERIODOS[0].mecanicas,())
        self.assertIn("vento",PERIODOS[-1].mecanicas)

    def test_plataforma_movel_transporta_e_nao_anima_parado(self):
        j=Aventura();j.periodo=3;j.carregar_periodo();j.contagem=0
        i=next(iter(j.moveis));r=j.solidos[i]
        j.x,j.y,j.suporte,j.no_chao=float(r.x+30),float(r.top-j.altura),i,True
        inicial=j.x
        j.atualizar(.1,0)
        self.assertNotEqual(j.x,inicial)
        self.assertTrue(j.no_chao)
        self.assertFalse(j.andando)
        self.assertEqual(j.suporte,i)

    def test_mola_impulsiona_e_esteira_desloca(self):
        j=Aventura();j.periodo=4;j.carregar_periodo();j.contagem=0
        j.x=float(j.molas[0].x)
        j.atualizar(PASSO)
        self.assertLess(j.vy,j.salto)
        j=Aventura();j.periodo=7;j.carregar_periodo();j.contagem=0
        j.x=float(j.esteiras[0][0].x+20)
        x=j.x
        j.atualizar(.1)
        self.assertNotEqual(j.x,x)
        self.assertFalse(j.andando)

    def test_laser_sinal_ciclo_e_escudo(self):
        j=Aventura();j.periodo=5;j.carregar_periodo();j.contagem=0
        laser,offset=j.lasers[0]
        j.x=float(laser.x)
        j.tempo_fase=3.2-offset+.2
        j.atualizar(PASSO)
        self.assertEqual(j.estado,"JOGANDO")
        j.tempo_fase=3.2-offset+2
        j.atualizar(PASSO)
        self.assertEqual(j.estado,"GAMEOVER")
        j.estado="JOGANDO";j.escudo=True
        j.atualizar(PASSO)
        self.assertEqual(j.estado,"JOGANDO")
        self.assertFalse(j.escudo)
        self.assertGreater(j.invulneravel,0)

    def test_fragil_cai_e_reaparece(self):
        j=Aventura();j.periodo=6;j.carregar_periodo();j.contagem=0
        i=next(iter(j.frageis));r=j.solidos[i]
        j.x,j.y,j.no_chao,j.suporte=float(r.x+30),float(r.top-j.altura),True,i
        j.robos=[];j.lasers=[]
        for _ in range(85):j.atualizar(PASSO)
        self.assertLess(j.frageis[i],0)
        self.assertGreater(j.y,r.top-j.altura)
        for _ in range(300):j.atualizar(PASSO)
        self.assertEqual(j.frageis[i],0)

    def test_vento_apenas_no_ar_e_escudo_coletavel(self):
        j=Aventura();j.periodo=9;j.carregar_periodo();j.contagem=0
        r,vento=j.ventos[0]
        j.x=float(r.x+80);j.y=300.;j.no_chao=False
        x=j.x
        j.atualizar(PASSO)
        self.assertAlmostEqual(j.x-x,vento*PASSO)
        escudo=next(iter(j.escudos))
        j.x,j.y,j.vy,j.no_chao=float(escudo[0]),496.,0.,True
        j.molas=[];j.robos=[]
        j.atualizar(PASSO)
        self.assertTrue(j.escudo)
        self.assertNotIn(escudo,j.escudos)

    def test_pausa_e_persistencia_idempotente(self):
        j = Aventura()
        j.estado="PAUSADO"
        j.atualizar(.1,1)
        self.assertEqual(j.x,80)
        dados={"recorde":9876,"moedas":5,"desconhecido":"preservar"}
        j.moedas=3
        j.registrar(dados)
        j.registrar(dados)
        self.assertEqual(dados["moedas"],8)
        self.assertEqual(dados["recorde"],9876)
        self.assertEqual(dados["desconhecido"],"preservar")

    def test_render_assets_e_navegacao(self):
        pygame.init()
        pygame.display.set_mode((1000,650))
        from games.city_visual import VisualCity
        from games.city_adventure import VisualAventura, jogar_aventura
        visual=VisualCity()
        arte=VisualAventura(visual)
        j=Aventura()
        fundos=set()
        for n in range(1,11):
            j.periodo=n;j.carregar_periodo()
            arte.desenhar(pygame.display.get_surface(),j,(-1,-1))
            fundos.add(pygame.image.tobytes(arte.fundos[n-1],"RGB"))
        self.assertEqual(len(fundos),10)
        with patch.object(pygame.transform,"scale",side_effect=AssertionError("Escala por quadro")):
            for n in range(1,11):
                j.periodo=n;j.carregar_periodo()
                arte.desenhar(pygame.display.get_surface(),j,(-1,-1))
        for estado in ("JOGANDO","PAUSADO","GAMEOVER","VITORIA"):
            j.estado=estado
            arte.desenhar(pygame.display.get_surface(),j,(-1,-1))
        eventos = iter([
            [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)],
            [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(500,440))]])
        with patch.object(pygame.event,"get",side_effect=lambda:next(eventos)),patch("games.city_adventure.salvar_dados"):
            self.assertTrue(jogar_aventura(pygame.display.get_surface(),pygame.time.Clock(),visual,{"recorde":0,"moedas":0},False))
        pygame.quit()
