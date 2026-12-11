import test_support  # Persistencia isolada dos dados do usuario.
import os
os.environ.setdefault("SDL_VIDEODRIVER","dummy")
os.environ.setdefault("SDL_AUDIODRIVER","dummy")
import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch, Mock
import pygame
from games import flappy_model as f
from games import audio


class ProgressaoFlappy(unittest.TestCase):
    def test_progressao_continua_com_limites(self):
        anterior=f.dificuldade(0,0)
        for n in range(1,1000):
            cfg=f.dificuldade(n,n*2)
            self.assertGreaterEqual(cfg["velocidade"],anterior["velocidade"])
            self.assertLessEqual(cfg["velocidade"],7.4)
            self.assertLessEqual(cfg["abertura"],anterior["abertura"])
            self.assertGreaterEqual(cfg["abertura"],160)
            self.assertLessEqual(cfg["intervalo"],anterior["intervalo"])
            self.assertGreaterEqual(cfg["intervalo"],1.3)
            anterior=cfg

    def test_fisica_independe_do_fps(self):
        resultados=[]
        for fps in (30,60,120):
            j=f.novo_jogo()
            j["velocidade_y"]=f.IMPULSO
            for _ in range(fps//2):
                f.atualizar(j,1/fps,random.Random(1))
            resultados.append((j["y"],j["velocidade_y"],j["tempo_partida"]))
        for resultado in resultados[1:]:
            for a,b in zip(resultados[0],resultado):
                self.assertAlmostEqual(a,b,places=8)

    def test_morte_emite_evento_uma_vez(self):
        j=f.novo_jogo()
        j["y"]=700
        self.assertIn("derrota",f.atualizar(j,.02))
        self.assertEqual(f.atualizar(j,.5),[])
        self.assertTrue(j["morto"])

    def test_acabamento_visivel_tem_colisao(self):
        c={"x":300.0,"altura":200,"abertura":180,"pontuou":False}
        canto=pygame.Rect(295,180,4,15)
        self.assertFalse(canto.colliderect(pygame.Rect(300,0,85,200)))
        self.assertTrue(any(canto.colliderect(r) for r in f.retangulos_cano(c)))

    def test_pontua_so_depois_de_passar_inteiro_e_uma_vez(self):
        j=f.novo_jogo()
        j["canos"]=[{"x":100.0,"altura":180,"abertura":220,"pontuou":False}]
        self.assertIn("ponto",f.atualizar(j,.02))
        self.assertEqual(j["pontos"],1)
        self.assertNotIn("ponto",f.atualizar(j,.02))

    def test_nao_pontua_depois_de_morrer(self):
        j=f.novo_jogo()
        j["y"]=700
        j["canos"]=[{"x":100.0,"altura":180,"abertura":220,"pontuou":False}]
        f.atualizar(j,.02)
        self.assertEqual(j["pontos"],0)

    def test_abertura_existente_nao_encolhe_e_variacao_e_limitada(self):
        rng=random.Random(14)
        j=f.novo_jogo()
        for pontos in range(150):
            j["pontos"]=pontos
            j["tempo_partida"]=pontos*2
            anterior=j["centro_anterior"]
            cano=f.novo_cano(j,rng)
            cfg=f.dificuldade(pontos,pontos*2)
            centro=cano["altura"]+cano["abertura"]/2
            self.assertLessEqual(abs(centro-anterior),cfg["variacao"]+1)
            self.assertGreaterEqual(cano["altura"],74)
            self.assertLessEqual(cano["altura"]+cano["abertura"],576)
        cano=f.novo_cano(f.novo_jogo(),rng)
        abertura=cano["abertura"]
        j=f.novo_jogo()
        j.update(pontos=100,canos=[cano])
        f.atualizar(j,.05,rng)
        self.assertEqual(cano["abertura"],abertura)

    def test_medalha_de_nivel_a_cada_dez_pontos(self):
        j=f.novo_jogo()
        j["pontos"]=9
        j["canos"]=[{"x":100.0,"altura":180,"abertura":220,"pontuou":False}]
        self.assertIn("fase",f.atualizar(j,.02))
        self.assertNotIn("fase",f.atualizar(j,.02))


class AudioEProgresso(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1000,650))

    def tearDown(self):
        pygame.quit()

    def test_wavs_carregam_e_mudo_persiste_sem_apagar_config(self):
        with tempfile.TemporaryDirectory() as pasta:
            config=Path(pasta)/"audio.json"
            config.write_text(json.dumps({"ativo":True,"personalizado":"preservar"}))
            with patch.object(audio,"ARQUIVO_CONFIG",config):
                a=audio.AudioArcade()
                self.assertGreaterEqual(len(a.sons),15)
                for nome in ("comida","pulo","derrota","vitoria","fase","compra"):
                    self.assertIn(nome,a.sons)
                a.alternar()
                self.assertFalse(a.ativo)
                novo=audio.AudioArcade()
                self.assertFalse(novo.ativo)
                self.assertEqual(json.loads(config.read_text())["personalizado"],"preservar")
                canal=Mock()
                novo.canais[1]=canal
                novo.tocar("pulo")
                canal.play.assert_not_called()
                novo.alternar()
                novo.tocar("pulo")
                canal.play.assert_called_once()

    def test_m_funciona_no_flappy_e_no_snake_e_compartilha_preferencia(self):
        from games import flappy,snake
        with tempfile.TemporaryDirectory() as pasta:
            config=Path(pasta)/"audio.json"
            with patch.object(audio,"ARQUIVO_CONFIG",config):
                for jogo,salvar,esperado in ((flappy.jogar_flappy,flappy,False),
                                             (snake.jogar_snake,snake,True)):
                    eventos=iter(([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_m)],
                                  [pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)]))
                    with patch.object(pygame.event,"get",side_effect=lambda:next(eventos)),                          patch.object(salvar,"salvar_dados"):
                        self.assertTrue(jogo(pygame.display.get_surface(),pygame.time.Clock()))
                    self.assertEqual(json.loads(config.read_text())["ativo"],esperado)

    def test_sem_dispositivo_nao_trava(self):
        pygame.mixer.quit()
        with patch.object(pygame.mixer,"init",side_effect=pygame.error("sem dispositivo")):
            a=audio.AudioArcade()
            self.assertFalse(a.canais)
            a.tocar("pulo")

    def test_flappy_recupera_dados_e_preserva_campos_extras(self):
        from games import flappy
        with tempfile.TemporaryDirectory() as pasta:
            arquivo=Path(pasta)/"progresso.json"
            arquivo.write_text(json.dumps({"recorde":"42","moedas":-8,"selecionado":["invalido"],
                                          "desbloqueados":["ROBO",{},4],"extra":"preservar"}))
            with patch.object(flappy,"ARQUIVO_DADOS",arquivo):
                dados=flappy.carregar_dados()
                self.assertEqual(dados["recorde"],42)
                self.assertEqual(dados["moedas"],0)
                self.assertEqual(dados["selecionado"],"CLASSICO")
                self.assertIn("ROBO",dados["desbloqueados"])
                flappy.salvar_dados(dados)
                self.assertEqual(json.loads(arquivo.read_text())["extra"],"preservar")

    def test_snake_preserva_dados_extras(self):
        from games import snake
        with tempfile.TemporaryDirectory() as pasta:
            arquivo=Path(pasta)/"snake.json"
            arquivo.write_text(json.dumps({"recorde":50,"moedas":80,"extra":"preservar"}))
            with patch.object(snake,"ARQUIVO",arquivo):
                dados=snake.carregar_dados()
                snake.salvar_dados(dados)
                self.assertEqual(json.loads(arquivo.read_text()),dados)
                self.assertEqual(dados["extra"],"preservar")


if __name__=="__main__":
    unittest.main()
