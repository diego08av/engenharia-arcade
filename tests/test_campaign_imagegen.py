"""Confere que a arte solicitada e usada pelo jogo, alem de existir no disco."""
import test_support
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import unittest
from unittest.mock import patch
import pygame
from games.campaign_art import ArteCampanha,PASTA
from games.campaign_visual import VisualCampanha,areas_mapa
from games.campaign_model import Campanha
from games.campaign_progress import ProgressoCampanha
from games.city_visual import VisualCity


class ArteImagegenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.tela=pygame.display.set_mode((1000,650))
        cls.visual=VisualCampanha(VisualCity())

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def jogo(self,n):
        j=Campanha(n,ProgressoCampanha({"moedas":0}),False)
        j.contagem=0
        return j

    def test_dez_apresentacoes_artisticas_distintas(self):
        hashes=set()
        for n in range(1,11):
            imagem=self.visual.intros[n]
            self.assertEqual(imagem.get_size(),(720,468))
            hashes.add(pygame.image.tostring(imagem,"RGB"))
        self.assertEqual(len(hashes),10)

    def test_contagem_real_tres_dois_um_e_fisica_congelada(self):
        j=Campanha(1,ProgressoCampanha({"moedas":0}),False)
        inicio=(j.x,j.y,j.tempo_fase)
        self.assertEqual(j.numero_contagem,3)
        numeros=[]
        for _ in range(3):
            numeros.append(j.numero_contagem)
            for _ in range(120):j.atualizar(1/120,1)
        self.assertEqual(numeros,[3,2,1])
        self.assertEqual(j.numero_contagem,0)
        self.assertAlmostEqual(j.x,inicio[0])
        self.assertAlmostEqual(j.tempo_fase,0)
        j.atualizar(1/120,1)
        self.assertGreater(j.x,inicio[0])

    def test_contagem_bloqueia_pulo_e_interacao_e_respeita_pausa(self):
        j=Campanha(1,ProgressoCampanha({"moedas":0}),False)
        j.pedir_pulo();self.assertEqual(j.buffer,0)
        self.assertFalse(j.interagir())
        j.estado="PAUSADO"
        j.atualizar(.2,1)
        self.assertEqual(j.numero_contagem,3)
        for numero in (1,2,3):self.assertIn(f"contagem_{numero}",self.visual.arte.originais)

    def test_contagem_independe_da_taxa_de_quadros(self):
        for fps in (30,60,144):
            j=Campanha(1,ProgressoCampanha({"moedas":0}),False)
            for _ in range(fps*2):j.atualizar(1/fps,0)
            self.assertEqual(j.numero_contagem,1)
            self.assertAlmostEqual(j.tempo_fase,0)

    def test_atlas_extraidos_com_transparencia_real(self):
        for nome in ("portal","chave","moeda","engrenagem","gelo","terminal","nucleo_0","esteira_0"):
            img=self.visual.arte.originais[nome]
            self.assertTrue(img.get_flags() & pygame.SRCALPHA,nome)
            self.assertEqual(img.get_at((0,0)).a,0,nome)
            self.assertIsNotNone(img.get_bounding_rect(min_alpha=128),nome)

    def test_animacoes_possuem_quatro_quadros_diferentes(self):
        for nome in ("lava","agua","esteira","nucleo","moeda","engrenagem"):
            imagens=[self.visual.arte.originais[f"{nome}_{n}"] for n in range(4)]
            self.assertGreaterEqual(len({pygame.image.tostring(i,"RGBA") for i in imagens}),3,nome)

    def test_paineis_e_botoes_desenhados_com_imagens(self):
        with patch.object(pygame.draw,"rect",side_effect=AssertionError("Retangulo em vez de PNG")),patch.object(pygame.draw,"lines",side_effect=AssertionError("Linha em vez de PNG")):
            self.visual.painel_pixel(self.tela,pygame.Rect(20,20,300,60))
            self.visual.botao(self.tela,pygame.Rect(30,100,300,50),"TESTE",(-1,-1))
            self.visual.mapa(self.tela,ProgressoCampanha({}),1,(-1,-1))

    def test_sprites_do_nucleo_mesmo_retangulo_da_colisao(self):
        for n in range(4):
            img=self.visual.arte.imagem(f"nucleo_{n}",(180,220))
            self.assertEqual(img.get_rect(topleft=(5540,330)),pygame.Rect(5540,330,180,220))

    def test_recursos_integrados_em_todas_as_fases_sem_io_por_frame(self):
        for n in range(1,11):
            jogo=self.jogo(n)
            self.visual.desenhar(self.tela,jogo,(-1,-1))
            jogo.contagem=1
            self.visual.desenhar(self.tela,jogo,(-1,-1))
            jogo.estado="RESULTADO"
            self.visual.desenhar(self.tela,jogo,(-1,-1))
        with patch.object(pygame.image,"load",side_effect=AssertionError("Leitura por frame")),patch.object(pygame.transform,"scale",side_effect=AssertionError("Escala repetida")):
            for n in range(1,11):self.visual.desenhar(self.tela,self.jogo(n),(-1,-1))

    def test_novos_materiais_efetivamente_usados(self):
        for n,nome in ((2,"lava"),(4,"gelo"),(6,"agua"),(7,"circuito"),(10,"nucleo")):
            j=self.jogo(n)
            with patch.object(self.visual.arte,"imagem",wraps=self.visual.arte.imagem) as imagens,patch.object(self.visual.arte,"faixa",wraps=self.visual.arte.faixa) as faixas:
                self.visual.desenhar(self.tela,j,(-1,-1))
                nomes=[c.args[0] for c in imagens.call_args_list+faixas.call_args_list]
                self.assertTrue(any(k.startswith(nome) for k in nomes),(n,nome,nomes))
