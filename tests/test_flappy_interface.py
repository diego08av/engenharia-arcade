import test_support
import sys
import unittest
from unittest.mock import patch

import pygame
from games import flappy as f


class FimInterface(Exception):
    pass


class InterfaceFlappy(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1000,650))
        self.dados = {'recorde':0,'moedas':10,'selecionado':'CLASSICO','desbloqueados':['CLASSICO']}

    def tearDown(self):
        pygame.quit()

    def executar(self, eventos, conferir):
        class Relogio:
            frame = 0
            def tick(relogio,fps):
                contexto = sys._getframe(1).f_locals
                conferir(relogio.frame,contexto)
                relogio.frame += 1
                if relogio.frame > 10:
                    raise AssertionError('Navegacao nao terminou')
                return 17
        relogio = Relogio()
        with patch.object(pygame.event,'get',side_effect=lambda:eventos(relogio.frame)), \
                patch.object(f,'carregar_dados',return_value=self.dados),patch.object(f,'salvar_dados'):
            with self.assertRaises(FimInterface):
                f.jogar_flappy(pygame.display.get_surface(),relogio)

    @staticmethod
    def clique(rect):
        return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(rect.right-3,rect.bottom-3))]

    def test_mapas_preservam_pixels_das_duas_imagens_e_dos_rotulos(self):
        painel = f.carregar_paineis()[4]
        tela = pygame.Surface((1000,650))
        interiores = f.mapear_areas((1536,1024),{
            'ceu':(200,245,510,350),'cidade':(820,245,500,350),
            'rotulo_ceu':(250,625,420,56),'rotulo_cidade':(865,625,420,56)})
        for nome in ('CLASSICO','NOVA_YORK'):
            with patch.object(pygame.transform,'scale',wraps=pygame.transform.scale) as escala:
                f.desenhar_painel_mapas(tela,painel,nome)
                escala.assert_not_called()
            for rect in interiores.values():
                self.assertEqual(pygame.image.tostring(tela.subsurface(rect),'RGB'),
                                 pygame.image.tostring(painel.subsurface(rect),'RGB'))

    def test_coordenadas_compartilham_encaixe_da_arte(self):
        for tamanho in ((1536,1024),(1555,1011),(1672,940)):
            destino = f.encaixe_imagem(tamanho)
            self.assertLessEqual(destino.right,1000)
            self.assertLessEqual(destino.bottom,650)
            self.assertAlmostEqual(destino.w/destino.h,tamanho[0]/tamanho[1],delta=.003)
            centro = f.mapear_areas(tamanho,{'botao':(200,300,400,100)})['botao'].center
            self.assertLessEqual(abs(centro[0]-(destino.x+400*destino.w/tamanho[0])),1)
            self.assertLessEqual(abs(centro[1]-(destino.y+350*destino.h/tamanho[1])),1)
        areas = f.areas_selecao_mapas()
        self.assertFalse(areas['CLASSICO'].colliderect(areas['NOVA_YORK']))
        self.assertFalse(areas['jogar'].colliderect(areas['voltar']))

    def test_cliques_em_rotulos_escolhem_ambos_mapas_sem_renderizar_previas(self):
        for mapa in ('CLASSICO','NOVA_YORK'):
            areas = f.areas_selecao_mapas()
            def eventos(frame):
                return self.clique({0:f.areas_menu_flappy()['jogar'],1:areas[mapa],2:areas['jogar']}[frame])
            with patch.object(f,'desenhar_ambiente_urbano',wraps=f.desenhar_ambiente_urbano) as urbano:
                def conferir(frame,ctx):
                    self.assertEqual(ctx['estado'],'MAPAS' if frame < 2 else 'JOGANDO')
                    if frame < 2:
                        self.assertEqual(urbano.call_count,0)
                        self.assertIsNone(ctx['superficie_previa'])
                    if frame == 2:
                        self.assertEqual(ctx['mapa_atual'],mapa)
                        raise FimInterface()
                self.executar(eventos,conferir)

    def test_teclado_escolhe_mapa_e_inicia_partida(self):
        for tecla,mapa in ((pygame.K_LEFT,'CLASSICO'),(pygame.K_RIGHT,'NOVA_YORK'),
                           (pygame.K_1,'CLASSICO'),(pygame.K_2,'NOVA_YORK')):
            def eventos(frame):
                return [pygame.event.Event(pygame.KEYDOWN,key=tecla if frame == 1 else pygame.K_RETURN)]
            def conferir(frame,ctx):
                self.assertEqual(ctx['estado'],'MAPAS' if frame < 2 else 'JOGANDO')
                if frame == 2:
                    self.assertEqual(ctx['mapa_atual'],mapa)
                    raise FimInterface()
            self.executar(eventos,conferir)

    def test_clique_na_borda_inferior_dos_botoes_menu_e_voltar_mapa(self):
        for acao,estado in (('jogar','MAPAS'),('loja','LOJA')):
            def conferir(frame,ctx):
                self.assertEqual(ctx['estado'],estado)
                raise FimInterface()
            self.executar(lambda frame:self.clique(f.areas_menu_flappy()[acao]),conferir)
        def conferir(frame,ctx):
            self.assertEqual(ctx['estado'],'MAPAS' if frame == 0 else 'INICIO')
            if frame == 1:raise FimInterface()
        self.executar(lambda frame:self.clique(f.areas_menu_flappy()['jogar'] if frame == 0
                                               else f.areas_selecao_mapas()['voltar']),conferir)

    def test_loja_preserva_compra_e_selecao_sem_cobrar_duas_vezes(self):
        areas = f.areas_loja_flappy()
        def eventos(frame):
            return self.clique({0:f.areas_menu_flappy()['loja'],1:areas['estado_robo'],
                                2:areas['estado_robo'],3:areas['voltar']}[frame])
        def conferir(frame,ctx):
            self.assertEqual(ctx['estado'],'INICIO' if frame == 3 else 'LOJA')
            if frame >= 1:
                self.assertEqual(ctx['dados']['moedas'],5)
                self.assertEqual(ctx['personagem_atual'],'ROBO')
                self.assertEqual(ctx['dados']['desbloqueados'].count('ROBO'),1)
            if frame == 3:raise FimInterface()
        self.executar(eventos,conferir)
