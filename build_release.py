"""Build onefile/windowed com verificacao de integridade dos recursos."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def recursos():
    for arquivo in sorted((RAIZ / "assets").rglob("*")):
        relativo = arquivo.relative_to(RAIZ)
        if not arquivo.is_file() or {"originais", "previews", "__pycache__"} & set(relativo.parts):
            continue
        if arquivo.suffix.lower() not in (".png", ".wav", ".json", ".ttf", ".otf"):
            continue
        if arquivo.name == "manifest_build.json":
            continue
        yield arquivo


def main():
    os.chdir(RAIZ)
    os.environ.setdefault("PYINSTALLER_CONFIG_DIR", str(RAIZ / "build/pyinstaller_cache"))
    if "--skip-tests" not in sys.argv:
        subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"], check=True
        )
    arquivos = list(recursos())
    manifesto = {
        "arquivos": [
            {
                "caminho": p.relative_to(RAIZ).as_posix(),
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            }
            for p in arquivos
        ]
    }
    (RAIZ / "assets/manifest_build.json").write_text(
        json.dumps(manifesto, indent=2), encoding="utf-8"
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            str(RAIZ / "EngenhariaArcade.spec"),
        ],
        check=True,
    )
    executavel = RAIZ / "dist/EngenhariaArcade.exe"
    relatorio = RAIZ / "dist/verificacao_recursos.json"
    resultado = subprocess.run(
        [str(executavel), "--self-test", "--self-test-report", str(relatorio)], timeout=180
    )
    if resultado.returncode or not relatorio.is_file():
        raise RuntimeError(
            "O autoteste do executavel falhou. Verifique dist/verificacao_recursos.json."
        )
    dados = json.loads(relatorio.read_text(encoding="utf-8"))
    if not dados["ok"] or not dados["congelado"]:
        raise RuntimeError(str(dados))
    print(f"Executavel validado: {executavel}")
    print(f"Recursos: {dados['recursos']}; imagens: {dados['imagens']}; sons: {dados['sons']}")


if __name__ == "__main__":
    main()
