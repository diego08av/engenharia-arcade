import test_support  # Persistencia isolada dos dados do usuario.
import os
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import pygame
from games import city_model as c


class RegrasCity(unittest.TestCase):
    def test_dificuldade_continua_limitada(self):
        anterior = c.dificuldade(0)
        for i in range(1, 10001):
            cfg = c.dificuldade(i / 10)
            self.assertGreaterEqual(cfg["velocidade"], anterior["velocidade"])
            self.assertLessEqual(cfg["velocidade"], 620)
            self.assertLessEqual(cfg["intervalo"], anterior["intervalo"])
            anterior = cfg
        for t in (30, 60, 120):
            self.assertLess(abs(c.dificuldade(t-.001)["velocidade"] -
                                c.dificuldade(t+.001)["velocidade"]), .02)
        self.assertEqual([c.dificuldade(t)["fase"] for t in (0,30,60,120)], [0,1,2,3])

    def test_pisao_descendente_elimina_e_rebate(self):
        for tipo in c.TIPOS:
            m = c.Mundo(4)
            m.estado = "JOGANDO"
            e = c.Entidade(tipo, x=159)
            m.entidades = [e]
            m.jogador.y = e.y - 71
            m.jogador.velocidade_y = 320
            m.jogador.no_chao = False
            m.atualizar(c.PASSO)
            self.assertEqual(m.estado, "JOGANDO", tipo)
            self.assertFalse(e.vivo, tipo)
            self.assertLess(m.jogador.velocidade_y, 0, tipo)
            self.assertEqual(m.bonus, c.TIPOS[tipo][3])
            self.assertIn(("pisao",), m.eventos)

    def test_lateral_nao_elimina(self):
        for tipo in c.TIPOS:
            m = c.Mundo(1)
            m.estado = "JOGANDO"
            e = c.Entidade(tipo, x=159)
            m.entidades = [e]
            m.atualizar(c.PASSO)
            self.assertEqual(m.estado, "DANO", tipo)
            self.assertTrue(e.vivo)
            self.assertEqual(m.eliminados, 0)

    def test_subindo_nao_e_pisao(self):
        p = c.Jogador(y=450,velocidade_y=-200,no_chao=False)
        e = c.Entidade("besouro", x=159)
        self.assertFalse(c.pisao(p, p.rect.move(0,3), e))

    def test_sem_pisao_fora_da_largura(self):
        p = c.Jogador(y=443,velocidade_y=200,no_chao=False)
        e = c.Entidade("besouro",x=900)
        self.assertFalse(c.pisao(p,p.rect.move(0,-5),e))

    def test_aviao_seguro_no_chao_e_perigoso_no_ar(self):
        for tipo in ("aviao_ciano","aviao_rubro","aviao_raro"):
            m = c.Mundo(1)
            m.estado = "JOGANDO"
            m.entidades = [c.Entidade(tipo,x=150)]
            m.atualizar(c.PASSO)
            self.assertEqual(m.estado,"JOGANDO")
            m = c.Mundo(1)
            m.estado = "JOGANDO"
            m.jogador.y = 391
            m.jogador.no_chao = False
            m.entidades = [c.Entidade(tipo,x=150)]
            m.atualizar(c.PASSO)
            self.assertEqual(m.estado,"DANO")

    def test_aviao_tem_aviso_inicial_e_nunca_antes_de_12s(self):
        m = c.Mundo(3)
        self.assertTrue(all(not m.diretor.escolher(11.99).startswith("aviao") for _ in range(300)))
        self.assertTrue(m.diretor.escolher(12).startswith("aviao"))
        m.tempo = 40
        m.estado = "JOGANDO"
        m.diretor.espera = 0
        with patch.object(m.diretor, "escolher", return_value="aviao_ciano"):
            m.diretor.atualizar(m,.01)
        self.assertEqual(m.diretor.pendente,"aviao_ciano")
        self.assertFalse(m.entidades)
        self.assertIn(("alerta",),m.eventos)
        m.diretor.atualizar(m,.5)
        self.assertFalse(m.entidades)
        m.diretor.atualizar(m,.51)
        self.assertTrue(m.entidades[0].aviao)

    def test_aviso_so_no_primeiro_aviao_da_partida(self):
        m=c.Mundo(1)
        m.tempo=20
        d=m.diretor
        for vez in range(2):
            d.espera=0
            with patch.object(d,"escolher",return_value="aviao_ciano"):
                d.atualizar(m,.01)
            self.assertEqual(("alerta",) in m.eventos, vez==0)
            d.atualizar(m,1)
            m.entidades.clear()
            m.eventos.clear()
        self.assertTrue(d.avisou_avioes)

    def test_aviao_seguido_por_boss_sem_sobreposicao(self):
        m=c.Mundo(1)
        m.tempo=40
        d=m.diretor
        d.espera=0
        with patch.object(d,"escolher",return_value="aviao_rubro"):
            d.atualizar(m,.01)
        d.atualizar(m,1)
        self.assertTrue(m.entidades[0].aviao)
        self.assertTrue(d.boss_proximo)
        d.atualizar(m,5)
        self.assertEqual(len(m.entidades),1)
        m.entidades.clear()
        d.atualizar(m,5)
        self.assertEqual(m.entidades[0].tipo,"boss")
        self.assertEqual(m.entidades[0].vida,3)

    def test_boss_requer_tres_pisoes_e_da_recompensa(self):
        m=c.Mundo(2)
        m.estado="JOGANDO"
        boss=c.Entidade("boss",x=159)
        m.entidades=[boss]
        for vida in (2,1,0):
            boss.x=159
            boss.imunidade=0
            boss.anterior=boss.rect
            m.jogador.y=boss.y-71
            m.jogador.velocidade_y=320
            m.jogador.no_chao=False
            m.atualizar(c.PASSO)
            self.assertEqual(boss.vida,vida)
            self.assertEqual(boss.vivo,vida>0)
            self.assertEqual(m.estado,"JOGANDO")
        self.assertEqual(m.bosses,1)
        self.assertEqual(m.bonus,280)

    def test_boss_retorna_se_for_apenas_desviado(self):
        boss=c.Entidade("boss",x=-100)
        boss.atualizar(c.PASSO,c.dificuldade(100))
        self.assertGreaterEqual(boss.x,900)
        self.assertTrue(boss.vivo)

    def test_escudo_absorve_apenas_um_impacto(self):
        m = c.Mundo(1)
        m.estado = "JOGANDO"
        m.jogador.escudo = True
        m.entidades = [c.Entidade("caixa",x=150)]
        m.atualizar(c.PASSO)
        self.assertEqual(m.estado,"JOGANDO")
        self.assertFalse(m.jogador.escudo)
        self.assertGreater(m.jogador.invulneravel,0)
        m.jogador.invulneravel = 0
        m.entidades = [c.Entidade("caixa",x=150)]
        m.atualizar(c.PASSO)
        self.assertEqual(m.estado,"DANO")

    def test_itens_e_bloco(self):
        for tipo, pontos in (("moeda",20),("escudo",50),("varinha",80)):
            m = c.Mundo(1)
            m.estado = "JOGANDO"
            m.entidades = [c.Entidade(tipo,x=155)]
            m.atualizar(c.PASSO)
            self.assertEqual(m.bonus,pontos)
            self.assertGreater(m.moedas,0)
        m = c.Mundo(1)
        m.estado = "JOGANDO"
        bloco = c.Entidade("bloco",x=155)
        m.entidades = [bloco]
        m.jogador.y = bloco.rect.bottom - 3
        m.jogador.velocidade_y = -500
        m.jogador.no_chao = False
        m.atualizar(c.PASSO)
        self.assertTrue(bloco.usado)
        self.assertEqual(m.bonus,50)
        self.assertGreater(m.jogador.velocidade_y,0)

    def test_sorteio_60_porcento_unico_aos_45s(self):
        for sorteio, esperado in ((.0,True),(.5999,True),(.6,False),(.99,False)):
            m = c.Mundo(1)
            m.estado = "JOGANDO"
            m.tempo = 45 - c.PASSO / 2
            with patch.object(m.rng,"random",return_value=sorteio) as rng:
                m.atualizar(c.PASSO)
                self.assertTrue(m.transformacao_sorteada)
                self.assertEqual(m.estado=="TRANSFORMACAO",esperado)
                self.assertEqual(rng.call_count,1)

    def test_transformacao_congela_cena_e_preserva_colisao(self):
        m = c.Mundo(1)
        m.estado = "TRANSFORMACAO"
        m.transformacao_em = .5
        e = c.Entidade("besouro",x=200)
        m.entidades = [e]
        original = m.jogador.rect
        while m.estado == "TRANSFORMACAO":
            m.atualizar(c.PASSO)
        self.assertTrue(m.transformado)
        self.assertEqual(e.x,200)
        self.assertEqual(m.tempo,0)
        self.assertEqual(m.jogador.rect.size,original.size)
        self.assertGreater(m.jogador.invulneravel,0)

    def test_transformacao_probabilidade_em_10000_sementes(self):
        sucessos=0
        for seed in range(10000):
            m=c.Mundo(seed)
            m.estado="JOGANDO"
            m.tempo=45-c.PASSO/2
            m.atualizar(c.PASSO)
            sucessos+=m.estado=="TRANSFORMACAO"
        self.assertTrue(5800 < sucessos < 6200,sucessos)

    def test_margem_de_reacao_e_altura_do_pulo(self):
        for t in (0, 30, 60, 120, 10000):
            cfg = c.dificuldade(t)
            maior_velocidade = max(cfg["velocidade"] + 140,
                                  cfg["velocidade"] + 65 * cfg["inimigo"])
            self.assertGreater((cfg["entrada"] - c.Jogador().rect.right) / maior_velocidade, 0.8)
        altura_maxima = c.IMPULSO ** 2 / (2 * c.GRAVIDADE)
        self.assertGreater(altura_maxima, max(d[2] for d in c.TIPOS.values()) + 12 + 25)

    def test_reinicio_limpo(self):
        m = c.Mundo(1)
        m.transformado = True
        m.bonus = 150
        m = c.Mundo(1)
        self.assertFalse(m.transformado)
        self.assertFalse(m.transformacao_sorteada)
        self.assertEqual(m.pontos,0)
        self.assertFalse(m.entidades)

    def test_pontuacao_e_recorde_sem_apagar_outros_dados(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo=Path(pasta)/"city_escape_progresso.json"
            arquivo.write_text(json.dumps({"recorde":9999,"moedas":10,"personalizado":"preservar"}))
            with patch.object(c,"ARQUIVO",arquivo):
                dados=c.carregar_dados()
                m=c.Mundo(1)
                m.tempo=20
                m.distancia=1500
                m.bonus=30
                m.moedas=5
                self.assertEqual(m.pontos,170)
                m.registrar(dados)
                m.registrar(dados)
                salvo=json.loads(arquivo.read_text())
                self.assertEqual(salvo["recorde"],9999)
                self.assertEqual(salvo["moedas"],15)
                self.assertEqual(salvo["personalizado"],"preservar")

    def test_dados_invalidos_tem_recuperacao(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo=Path(pasta)/"progresso.json"
            with patch.object(c,"ARQUIVO",arquivo):
                for conteudo in ("null","[]","{", '{"recorde":"abc","moedas":-3}'):
                    arquivo.write_text(conteudo)
                    dados=c.carregar_dados()
                    self.assertEqual(dados["recorde"],0)
                    self.assertEqual(dados["moedas"],0)

    def test_pausa_congela_simulacao(self):
        m=c.Mundo(1)
        m.estado="PAUSADO"
        m.atualizar(c.PASSO)
        self.assertEqual(m.tempo,0)
        self.assertEqual(m.distancia,0)

    def test_obstaculos_superaveis_em_partidas_longas(self):
        # Jogador automatizado simples: pula um unico desafio terrestre visivel
        # quando faltam 0.30s para contato, e fica no chao durante voos.
        tipos=set()
        for seed in range(8):
            m=c.Mundo(seed)
            m.estado="JOGANDO"
            for _ in range(300*120):
                cfg=c.dificuldade(m.tempo)
                ameacas=[e for e in m.entidades if e.vivo and (e.inimigo or e.aviao or e.tipo in ("caixa","bloco"))
                         and e.rect.right > m.jogador.rect.left-90]
                self.assertLessEqual(len(ameacas),1)
                tipos.update(e.tipo for e in ameacas)
                for e in ameacas:
                    if (e.inimigo or e.tipo=="caixa") and m.jogador.no_chao:
                        propria = 65 if e.tipo == "boss" else c.TIPOS[e.tipo][0] if e.inimigo else 0
                        v=cfg["velocidade"] + propria*cfg["inimigo"]*(1.2 if e.tipo == "rover" else 1)
                        t=(e.x-m.jogador.rect.right)/v
                        # Se ainda estiver aterrissando do rebote, prefere desviar
                        # e esperar a proxima investida em vez de um pisao tardio.
                        atacar = e.tipo == "boss" and .52 < t < .58
                        if atacar or 0 < t < .30:
                            m.jogador.pular()
                # Nao deixa escudos nem protecao da transformacao mascararem colisao.
                m.jogador.escudo = False
                m.jogador.invulneravel = 0
                m.atualizar(c.PASSO)
                m.eventos.clear()
                self.assertNotIn(m.estado,("DANO","GAMEOVER"),(seed,m.tempo,[(e.tipo,e.x) for e in ameacas]))
            self.assertGreater(m.tempo,290)
        self.assertTrue({"caixa","besouro","rover","saltador"} <= tipos)
        self.assertTrue(any(t.startswith("aviao") for t in tipos))
        self.assertIn("boss", tipos)


class VisualEIntegracaoCity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        pygame.display.set_mode((1000,650))
        from games.city_visual import VisualCity
        cls.visual=VisualCity()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_carrega_telas_sprites_fases_e_audio(self):
        from games.city_visual import Sons
        tela=pygame.Surface((1000,650))
        dados={"recorde":999,"moedas":50}
        for fase in range(4):
            m=c.Mundo(2)
            m.fase=fase
            m.tempo=(5,40,90,150)[fase]
            m.entidades=[c.Entidade(tipo,x=250+i*80) for i,tipo in enumerate(c.TIPOS)]
            m.transformacao_em=.8
            for e in m.entidades: e.idade=1
            for estado in ("INICIO","AJUDA","JOGANDO","PAUSADO","DANO","GAMEOVER","TRANSFORMACAO"):
                m.estado=estado
                self.visual.desenhar(tela,m,dados,(-1,-1))
            m.transformado=True
            m.estado="JOGANDO"
            self.visual.desenhar(tela,m,dados,(-1,-1))
        self.assertGreaterEqual(len(self.visual.sprites),39)
        som=Sons()
        self.assertIn("pisao",som.sons)
        self.assertIn("transformacao",som.sons)
        som.tocar([("pisao",),("transformacao",)],True)

    def test_proporcao_e_cliques(self):
        from games.city_visual import botoes,mouse_logico,viewport
        for tamanho in ((1000,650),(1280,720),(800,600),(650,1000)):
            area=viewport(tamanho)
            self.assertLess(abs(area.w/area.h - 1000/650),.005)
            for estado in ("INICIO","AJUDA","PAUSADO","GAMEOVER"):
                for r in botoes(estado).values():
                    pos=(area.x+r.centerx*area.w/1000,area.y+r.centery*area.h/650)
                    self.assertTrue(r.collidepoint(mouse_logico(pos,tamanho)))

    def test_loop_iniciar_pausar_reiniciar_e_voltar_ao_arcade(self):
        from games import city_escape as jogo
        from games.city_visual import botoes
        class Relogio:
            frame=0
            def tick(self,fps):
                ctx=sys._getframe(1).f_locals
                esperado={0:"AJUDA",1:"INICIO",2:"JOGANDO",3:"PAUSADO",4:"JOGANDO",
                          5:"PAUSADO",6:"JOGANDO",7:"PAUSADO",8:"INICIO"}
                if ctx["mundo"].estado != esperado[self.frame]:
                    raise AssertionError((self.frame,ctx["mundo"].estado))
                if self.frame==6 and ctx["mundo"].pontos!=0:
                    raise AssertionError("Reinicio nao limpou pontos")
                self.frame+=1
                return 17
        relogio=Relogio()
        def eventos():
            teclas={1:pygame.K_ESCAPE,3:pygame.K_ESCAPE,4:pygame.K_p,5:pygame.K_ESCAPE,7:pygame.K_ESCAPE}
            if relogio.frame in teclas:
                return [pygame.event.Event(pygame.KEYDOWN,key=teclas[relogio.frame])]
            pos={0:botoes("INICIO")["ajuda"].center,2:botoes("INICIO")["jogar"].center,
                 6:botoes("PAUSADO")["reiniciar"].center,8:botoes("PAUSADO")["menu"].center,
                 9:botoes("INICIO")["arcade"].center}[relogio.frame]
            return [pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)]
        with patch.object(pygame.event,"get",eventos),patch.object(c,"salvar_dados"),patch.object(jogo,"salvar_dados"):
            self.assertTrue(jogo.jogar_city_escape(pygame.display.get_surface(),relogio))
        self.assertEqual(pygame.display.get_surface().get_size(),(1000,650))

    def test_fechar_janela_retorna_false(self):
        from games import city_escape as jogo
        with patch.object(pygame.event,"get",return_value=[pygame.event.Event(pygame.QUIT)]),patch.object(jogo,"salvar_dados"):
            self.assertFalse(jogo.jogar_city_escape(pygame.display.get_surface(),pygame.time.Clock()))


if __name__=="__main__":
    unittest.main()
