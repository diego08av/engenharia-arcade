"""Efeitos compartilhados do arcade, carregados uma vez por tela."""

import json
import os
import sys
from pathlib import Path

import pygame

RAIZ = (
    Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
)
DADOS = (
    Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "EngenhariaArcade"
    if getattr(sys, "frozen", False)
    else RAIZ
) / "dados"
ARQUIVO_CONFIG = DADOS / "configuracoes_audio.json"


class AudioArcade:
    def __init__(self):
        self.sons = {}
        self.canais = {}
        self.recarregar()
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_num_channels(max(8, pygame.mixer.get_num_channels()))
            self.canais = {i: pygame.mixer.Channel(i + 4) for i in range(4)}
            for arquivo in (RAIZ / "assets/audio").glob("*.wav"):
                try:
                    som = pygame.mixer.Sound(str(arquivo))
                    som.set_volume(0.24)
                    self.sons[arquivo.stem] = som
                except (OSError, pygame.error):
                    continue
        except pygame.error:
            # Audio indisponivel nao pode impedir a partida.
            self.canais = {}

    def recarregar(self):
        try:
            dados = json.loads(ARQUIVO_CONFIG.read_text(encoding="utf-8"))
            self.config = dados if isinstance(dados, dict) else {}
        except (OSError, ValueError):
            self.config = {}
        self.ativo = self.config.get("ativo", True) is not False

    def alternar(self):
        self.ativo = not self.ativo
        self.config["ativo"] = self.ativo
        if not self.ativo:
            for canal in self.canais.values():
                canal.stop()
        try:
            ARQUIVO_CONFIG.parent.mkdir(parents=True, exist_ok=True)
            temporario = ARQUIVO_CONFIG.with_suffix(".tmp")
            temporario.write_text(json.dumps(self.config, indent=2), encoding="utf-8")
            temporario.replace(ARQUIVO_CONFIG)
        except OSError as erro:
            print("Nao foi possivel salvar a preferencia de audio:", erro)
        if self.ativo:
            self.tocar("clique")

    def tocar(self, nome):
        if not self.ativo or nome not in self.sons or not pygame.mixer.get_init():
            return
        grupo = (
            3
            if nome in ("derrota", "vitoria", "fase", "conquista")
            else 2
            if nome in ("ponto", "comida", "recorde", "compra", "recorde_plim", "recorde_final")
            else 1
            if nome == "pulo"
            else 0
        )
        canal = self.canais.get(grupo)
        if canal:
            canal.play(self.sons[nome])

    @property
    def legenda(self):
        return "M: SOM ON" if self.ativo else "M: SOM OFF"
