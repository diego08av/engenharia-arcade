"""Importacao nao destrutiva de dados legados ao iniciar o executavel."""

import json
import os
import shutil
import sys
from pathlib import Path

ARQUIVOS = (
    "progresso.json",
    "snake_progresso.json",
    "city_escape_progresso.json",
    "configuracoes_audio.json",
)


def migrar_legados(origens=None, destino=None):
    if origens is None:
        if not getattr(sys, "frozen", False):
            return []
        pasta_exe = Path(sys.executable).resolve().parent
        origens = [pasta_exe / "dados"]
        if pasta_exe.name.lower() == "dist" and (pasta_exe.parent / "main.py").is_file():
            origens.append(pasta_exe.parent / "dados")
    destino = (
        Path(destino)
        if destino
        else (
            Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
            / "EngenhariaArcade/dados"
        )
    )
    copiados = []
    for nome in ARQUIVOS:
        alvo = destino / nome
        if alvo.exists():
            continue
        for origem in origens:
            fonte = Path(origem) / nome
            try:
                dados = json.loads(fonte.read_text(encoding="utf-8"))
                if not isinstance(dados, dict):
                    continue
                destino.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(fonte, alvo)
                copiados.append(nome)
                break
            except (OSError, ValueError):
                continue
    return copiados
