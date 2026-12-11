"""Autoteste do pacote distribuido, acionado com --self-test."""

import hashlib
import json
import sys
from pathlib import Path

import pygame


def autoteste():
    raiz = (
        Path(sys._MEIPASS)
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent.parent
    )
    relatorio = {
        "ok": False,
        "congelado": bool(getattr(sys, "frozen", False)),
        "recursos": 0,
        "imagens": 0,
        "sons": 0,
        "erros": [],
    }
    try:
        manifesto = json.loads((raiz / "assets/manifest_build.json").read_text(encoding="utf-8"))
        for entrada in manifesto["arquivos"]:
            arq = raiz / entrada["caminho"]
            if (
                not arq.is_file()
                or hashlib.sha256(arq.read_bytes()).hexdigest() != entrada["sha256"]
            ):
                relatorio["erros"].append(entrada["caminho"])
                continue
            relatorio["recursos"] += 1
            if arq.suffix.lower() == ".png":
                pygame.image.load(str(arq))
                relatorio["imagens"] += 1
            elif arq.suffix.lower() == ".wav":
                pygame.mixer.Sound(str(arq))
                relatorio["sons"] += 1
        from games import flappy
        from games.achievements_ui import Recursos
        from games.city_model import Mundo
        from games.city_visual import VisualCity
        from games.records import Recorde
        from games.snake import nova_partida
        from games.snake_visual import VisualSnake
        from games.statistics_ui import TelaEstatisticas

        VisualSnake()
        visual_city = VisualCity()
        from games.city_adventure import VisualAventura
        from games.city_adventure_model import Aventura

        VisualAventura(visual_city)
        Aventura()
        from games.campaign_model import Campanha
        from games.campaign_progress import ProgressoCampanha
        from games.campaign_visual import VisualCampanha

        campanha = VisualCampanha(visual_city)
        progresso = ProgressoCampanha({"moedas": 0})
        superficie = pygame.Surface((1000, 650))
        campanha.mapa(superficie, progresso, 1, (-1, -1))
        for numero in range(1, 11):
            jogo = Campanha(numero, progresso, retomar=False)
            campanha.desenhar(superficie, jogo, (-1, -1))
            jogo.estado = "RESULTADO"
            campanha.desenhar(superficie, jogo, (-1, -1))
        Recursos()
        Recorde()
        from types import SimpleNamespace

        estatisticas = TelaEstatisticas(SimpleNamespace(stats={}, obtidas={}, quantidade=0))
        estatisticas.atualizar_dados()
        estatisticas.desenhar(pygame.Surface((1000, 650)))
        nova_partida()
        Mundo(1)
        assert flappy.carregar_fundo_classico() is not None
        assert all(p is not None for p in flappy.carregar_paineis())
        relatorio["ok"] = not relatorio["erros"]
    except Exception as erro:
        relatorio["erros"].append(repr(erro))
    if "--self-test-report" in sys.argv:
        pos = sys.argv.index("--self-test-report") + 1
        Path(sys.argv[pos]).write_text(json.dumps(relatorio, indent=2), encoding="utf-8")
    pygame.quit()
    return 0 if relatorio["ok"] else 1
