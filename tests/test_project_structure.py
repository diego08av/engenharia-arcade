"""Verificacoes da estrutura distribuida e da selecao de recursos."""
import ast
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_release

RAIZ = Path(__file__).resolve().parent.parent


class EstruturaProjetoTest(unittest.TestCase):
    def test_links_locais_do_readme_existem(self):
        texto = (RAIZ / "README.md").read_text(encoding="utf-8-sig")
        for destino in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", texto):
            if "://" not in destino and not destino.startswith("#"):
                self.assertTrue((RAIZ / destino.split("#", 1)[0]).is_file(), destino)

    def test_assets_nao_dependem_de_prompts_ou_originais(self):
        for arquivo in (RAIZ / "assets").rglob("*"):
            self.assertNotIn("originais", arquivo.parts)
            self.assertNotIn("previews", arquivo.parts)
            self.assertNotIn("prompt", arquivo.name.lower())

    def test_fontes_do_jogo_nao_contem_caminhos_locais_fixos(self):
        for arquivo in [RAIZ / "main.py", *(RAIZ / "games").glob("*.py")]:
            arvore = ast.parse(arquivo.read_text(encoding="utf-8-sig"))
            for no in ast.walk(arvore):
                if isinstance(no, ast.Constant) and isinstance(no.value, str):
                    self.assertIsNone(re.match(r"^[A-Za-z]:[\\/]", no.value), str(arquivo))
                    self.assertFalse(no.value.startswith(("/Users/", "/home/")), str(arquivo))

    def test_build_seleciona_recursos_e_ignora_arquivos_de_trabalho(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            nomes = (
                "assets/jogo.png", "assets/som.wav", "assets/fonte.json",
                "assets/manifest_build.json", "assets/notas.md",
                "assets/originais/atlas.png", "assets/previews/tela.png",
            )
            for nome in nomes:
                arquivo = raiz / nome
                arquivo.parent.mkdir(parents=True, exist_ok=True)
                arquivo.write_bytes(b"teste")
            with patch.object(build_release, "RAIZ", raiz):
                selecionados = {p.relative_to(raiz).as_posix() for p in build_release.recursos()}
            self.assertEqual(selecionados, {"assets/jogo.png", "assets/som.wav", "assets/fonte.json"})


if __name__ == "__main__":
    unittest.main()
