"""Conquistas persistentes e eventos sem dependencia da renderizacao."""

import json
import os
import shutil
from collections import deque
from datetime import datetime
from pathlib import Path

RARIDADES = {
    "Comum": (163, 174, 194),
    "Rara": (77, 183, 255),
    "Épica": (190, 128, 255),
    "Lendária": (255, 210, 91),
    "Secreta": (255, 120, 195),
}
CATALOGO = (
    (
        "city_diploma",
        "Formado",
        "Conclua o decimo periodo e conquiste o diploma.",
        "Lendária",
        "City Escape",
    ),
    (
        "city_metade",
        "Meio Engenheiro",
        "Alcance o sexto periodo na aventura.",
        "Rara",
        "City Escape",
    ),
    (
        "city_bolsa",
        "Bolsa de Estudos",
        "Consiga 50 moedas em uma unica aventura.",
        "Épica",
        "City Escape",
    ),
    (
        "city_inventor",
        "Engenharia Aplicada",
        "Use cinco mecanicas diferentes na mesma aventura.",
        "Épica",
        "City Escape",
    ),
    (
        "city_max",
        "Max Verstappen",
        "Atinja a velocidade máxima real do City Escape.",
        "Lendária",
        "City Escape",
    ),
    ("city_sonic", "Sonic", "Torne-se o Sonic uma vez.", "Épica", "City Escape"),
    ("city_planes", "Top Gun", "Desvie de 20 aviões em uma única corrida.", "Rara", "City Escape"),
    (
        "city_first",
        "Encanador Honorário",
        "Elimine seu primeiro inimigo com um pisão.",
        "Comum",
        "City Escape",
    ),
    (
        "city_kills",
        "O Exterminador",
        "Elimine 30 inimigos na mesma corrida.",
        "Épica",
        "City Escape",
    ),
    (
        "city_fast",
        "Preciso de um Freio!",
        "Sobreviva 60s a pelo menos 80% da velocidade máxima.",
        "Rara",
        "City Escape",
    ),
    (
        "city_time",
        "Sem Olhar para Trás",
        "Sobreviva por três minutos sem morrer.",
        "Rara",
        "City Escape",
    ),
    (
        "city_clean",
        "Intocável",
        "Encerre pelo menu uma corrida de três minutos sem colisões.",
        "Lendária",
        "City Escape",
    ),
    ("snake_first", "Primeira Mordida", "Colete sua primeira fruta ou item.", "Comum", "Snake"),
    (
        "snake_sp",
        "São Paulo Futebol Clube",
        "Colete o escudo do São Paulo no Snake.",
        "Épica",
        "Snake",
    ),
    (
        "snake_gears",
        "Engenheiro Mecânico",
        "Colete dez engrenagens na mesma partida.",
        "Rara",
        "Snake",
    ),
    ("snake_length", "Cobra Criada", "Alcance 15 segmentos de comprimento.", "Comum", "Snake"),
    ("snake_win", "Mestre das Serpentes", "Conclua as três fases do Snake.", "Épica", "Snake"),
    (
        "snake_perfect",
        "Sem Espaço para Errar",
        "Vença a terceira fase sem morrer nesta partida.",
        "Lendária",
        "Snake",
    ),
    ("snake_food", "Banquete Real", "Colete 30 alimentos na mesma partida.", "Rara", "Snake"),
    (
        "snake_skins",
        "Prenda-me se For Capaz",
        "Inicie partidas com todas as skins da cobra, incluindo as raras.",
        "Lendária",
        "Snake",
    ),
    (
        "flappy_skins",
        "Ronaldinho Gaúcho",
        "Inicie uma partida com cada skin disponível.",
        "Lendária",
        "Flappy Bird",
    ),
    ("flappy_first", "Aprendendo a Voar", "Passe pelo primeiro cano.", "Comum", "Flappy Bird"),
    (
        "flappy_25",
        "Passarinho Experiente",
        "Passe por 25 canos na mesma partida.",
        "Rara",
        "Flappy Bird",
    ),
    (
        "flappy_50",
        "Não Olhe para Baixo",
        "Passe por 50 canos na mesma partida.",
        "Épica",
        "Flappy Bird",
    ),
    (
        "flappy_runs",
        "Só Mais Uma Tentativa",
        "Acumule dez partidas iniciadas no Flappy.",
        "Comum",
        "Flappy Bird",
    ),
    ("thanks", "Obrigado!", "Abra a seção de créditos uma vez.", "Comum", "Geral"),
    (
        "future",
        "De Volta para o Futuro",
        "Interaja com o capacitor de fluxo do Snake.",
        "Secreta",
        "Geral",
    ),
    ("chosen", "O Escolhido", "Descubra a sequência escondida no menu.", "Secreta", "Geral"),
    (
        "multiverse",
        "Multiverso da Loucura",
        "Obtenha uma conquista em cada minijogo.",
        "Secreta",
        "Geral",
    ),
    ("complete", "100% Concluído", "Desbloqueie todas as outras conquistas.", "Lendária", "Geral"),
)
DEFINICOES = {
    r[0]: {
        "id": r[0],
        "nome": r[1],
        "descricao": r[2],
        "raridade": r[3],
        "jogo": r[4],
        "icone": f"{r[0]}.png",
    }
    for r in CATALOGO
}


def caminho_padrao():
    override = os.environ.get("ARCADE_ACHIEVEMENTS_PATH")
    if override:
        return Path(override)
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    return base / "EngenhariaArcade" / "dados" / "conquistas.json"


class Conquistas:
    def __init__(self, caminho=None):
        self.caminho = Path(caminho) if caminho else caminho_padrao()
        self.fila = deque()
        self.dados = self._carregar()
        self.obtidas = self.dados.setdefault("desbloqueadas", {})
        self.stats = self.dados.setdefault("estatisticas", {})

    def _carregar(self):
        for caminho in (self.caminho, self.caminho.with_suffix(".bak")):
            try:
                dados = json.loads(caminho.read_text(encoding="utf-8"))
                if (
                    isinstance(dados, dict)
                    and isinstance(dados.get("desbloqueadas", {}), dict)
                    and isinstance(dados.get("estatisticas", {}), dict)
                ):
                    desbloqueadas = dados.get("desbloqueadas", {})
                    for ident in list(desbloqueadas):
                        registro = desbloqueadas[ident]
                        if ident in DEFINICOES and (
                            not isinstance(registro, dict)
                            or not isinstance(registro.get("obtida_em"), str)
                        ):
                            del desbloqueadas[ident]
                    return dados
            except (OSError, ValueError):
                continue
        return {"versao": 1, "desbloqueadas": {}, "estatisticas": {}}

    def salvar(self):
        try:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            if self.caminho.is_file():
                try:
                    anterior = json.loads(self.caminho.read_text(encoding="utf-8"))
                    if isinstance(anterior, dict):
                        shutil.copyfile(self.caminho, self.caminho.with_suffix(".bak"))
                except (OSError, ValueError):
                    pass
            temporario = self.caminho.with_suffix(".tmp")
            temporario.write_text(
                json.dumps(self.dados, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            temporario.replace(self.caminho)
        except OSError as erro:
            print("Não foi possível salvar conquistas:", erro)

    def desbloquear(self, ident):
        if ident not in DEFINICOES or ident in self.obtidas:
            return False
        if ident == "complete" and not all(
            i in self.obtidas for i in DEFINICOES if i != "complete"
        ):
            return False
        self.obtidas[ident] = {
            "obtida_em": datetime.now().astimezone().isoformat(timespec="seconds")
        }
        self.fila.append(ident)
        self._gerais()
        self.salvar()
        return True

    def _gerais(self):
        jogos = {DEFINICOES[i]["jogo"] for i in self.obtidas if i in DEFINICOES}
        if {"City Escape", "Snake", "Flappy Bird"} <= jogos and "multiverse" not in self.obtidas:
            self.obtidas["multiverse"] = {
                "obtida_em": datetime.now().astimezone().isoformat(timespec="seconds")
            }
            self.fila.append("multiverse")
        if (
            all(i in self.obtidas for i in DEFINICOES if i != "complete")
            and "complete" not in self.obtidas
        ):
            self.obtidas["complete"] = {
                "obtida_em": datetime.now().astimezone().isoformat(timespec="seconds")
            }
            self.fila.append("complete")

    def evento(self, nome, **d):
        if nome == "aventura_inicio":
            self.stats["aventura_partidas"] = self._numero_stat("aventura_partidas") + 1
            self.salvar()
        elif nome == "aventura_fim":
            for chave in ("moedas", "eliminados"):
                self.stats["aventura_" + chave] = self._numero_stat("aventura_" + chave) + max(
                    0, int(d.get(chave, 0))
                )
            if d.get("vitoria", False):
                self.stats["aventura_vitorias"] = self._numero_stat("aventura_vitorias") + 1
            self.salvar()
        elif nome == "aventura":
            regras = (
                (d.get("vitoria", False) and d.get("periodo", 0) == 10, "city_diploma"),
                (d.get("periodo", 0) >= 6, "city_metade"),
                (d.get("moedas", 0) >= 50, "city_bolsa"),
                (len(set(d.get("mecanicas", ()))) >= 5, "city_inventor"),
            )
            for condicao, ident in regras:
                if condicao:
                    self.desbloquear(ident)
        elif nome == "creditos":
            self.desbloquear("thanks")
        elif nome in ("future", "chosen"):
            self.desbloquear(nome)
        elif nome == "snake_inicio":
            lista = self.stats.get("snake_skins_usadas", [])
            usadas = {s for s in lista if isinstance(s, str)} if isinstance(lista, list) else set()
            usadas.add(d["skin"])
            self.stats["snake_skins_usadas"] = sorted(usadas)
            if d.get("disponiveis") and set(d["disponiveis"]) <= usadas:
                self.desbloquear("snake_skins")
            self.salvar()
        elif nome == "flappy_inicio":
            usadas = self.stats.get("skins_usadas", [])
            usadas = (
                set(s for s in usadas if isinstance(s, str)) if isinstance(usadas, list) else set()
            )
            usadas.add(d["skin"])
            self.stats["skins_usadas"] = sorted(usadas)
            try:
                partidas = max(0, int(self.stats.get("flappy_partidas", 0)))
            except (ValueError, TypeError):
                partidas = 0
            self.stats["flappy_partidas"] = partidas + 1
            if d.get("disponiveis") and set(d["disponiveis"]) <= usadas:
                self.desbloquear("flappy_skins")
            if partidas + 1 >= 10:
                self.desbloquear("flappy_runs")
            self.salvar()
        elif nome == "flappy":
            for limite, ident in ((1, "flappy_first"), (25, "flappy_25"), (50, "flappy_50")):
                if d.get("pontos", 0) >= limite:
                    self.desbloquear(ident)
        elif nome == "snake":
            regras = (
                (d.get("pontos", 0) >= 1, "snake_first"),
                (d.get("sp", False), "snake_sp"),
                (d.get("engrenagens", 0) >= 10, "snake_gears"),
                (d.get("comprimento", 0) >= 15, "snake_length"),
                (d.get("pontos", 0) >= 30, "snake_food"),
                (d.get("vitoria", False), "snake_win"),
                (d.get("vitoria", False) and d.get("fase", 0) == 2, "snake_perfect"),
            )
            for condicao, ident in regras:
                if condicao:
                    self.desbloquear(ident)
        elif nome == "city":
            regras = (
                (d.get("velocidade", 0) >= d.get("maxima", float("inf")), "city_max"),
                (d.get("sonic", False), "city_sonic"),
                (d.get("avioes", 0) >= 20, "city_planes"),
                (d.get("eliminados", 0) >= 1, "city_first"),
                (d.get("eliminados", 0) >= 30, "city_kills"),
                (d.get("alta_velocidade", 0) >= 60, "city_fast"),
                (d.get("tempo", 0) >= 180, "city_time"),
            )
            for condicao, ident in regras:
                if condicao:
                    self.desbloquear(ident)
        elif nome == "city_fim":
            if d.get("motivo") == "menu" and d.get("tempo", 0) >= 180 and d.get("colisoes", 1) == 0:
                self.desbloquear("city_clean")

    @property
    def quantidade(self):
        return sum(i in self.obtidas for i in DEFINICOES)

    def _numero_stat(self, chave):
        try:
            return max(0, int(self.stats.get(chave, 0)))
        except (ValueError, TypeError, OverflowError):
            return 0

    def estado(self, ident):
        definicao = dict(DEFINICOES[ident])
        definicao["desbloqueada"] = ident in self.obtidas
        definicao["obtida_em"] = self.obtidas.get(ident, {}).get("obtida_em")
        if definicao["raridade"] == "Secreta" and not definicao["desbloqueada"]:
            definicao.update(nome="Conquista secreta", descricao="???", icone="secreta.png")
        return definicao


_SERVICOS = {}


def obter_conquistas():
    caminho = caminho_padrao()
    if caminho not in _SERVICOS:
        _SERVICOS[caminho] = Conquistas(caminho)
    return _SERVICOS[caminho]
