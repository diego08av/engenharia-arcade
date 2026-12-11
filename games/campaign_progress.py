"""Progresso da campanha em um campo versionado do save existente."""

from copy import deepcopy

from games.campaign_levels import FASES
from games.session_stats import numero


class ProgressoCampanha:
    def __init__(self, dados):
        self.dados = dados
        raiz = dados.get("campanha_v1")
        if not isinstance(raiz, dict):
            raiz = {}
            dados["campanha_v1"] = raiz
        self.raiz = raiz
        if not isinstance(raiz.get("periodos"), dict):
            raiz["periodos"] = {}
        raiz.setdefault("versao", 1)
        self.sujo = False

    def fase(self, n):
        chave = str(n)
        registro = self.raiz["periodos"].get(chave)
        if not isinstance(registro, dict):
            registro = {}
            self.raiz["periodos"][chave] = registro
        for campo in ("moedas", "especiais"):
            if not isinstance(registro.get(campo), list):
                registro[campo] = []
            registro[campo] = list(dict.fromkeys(v for v in registro[campo] if isinstance(v, str)))
        registro.setdefault("concluida", False)
        return registro

    def liberada(self, n):
        return n in FASES and (n == 1 or self.fase(n - 1)["concluida"] or self.fase(n)["concluida"])

    def coletar(self, n, tipo, ident):
        registro = self.fase(n)
        validos = {p[0] for p in (FASES[n].moedas if tipo == "moedas" else FASES[n].especiais)}
        if ident not in validos or ident in registro[tipo]:
            return False
        registro[tipo].append(ident)
        self.sujo = True
        return True

    def checkpoint(self, n, snapshot):
        self.fase(n)["checkpoint"] = deepcopy(snapshot)
        self.sujo = True

    def concluir(self, n, tempo, pontos):
        registro = self.fase(n)
        registro["concluida"] = True
        antigo = registro.get("melhor_tempo")
        registro["melhor_tempo"] = (
            min(float(antigo), tempo) if isinstance(antigo, (int, float)) and antigo > 0 else tempo
        )
        registro["recorde"] = max(numero(registro.get("recorde", 0)), numero(pontos))
        registro.pop("checkpoint", None)
        self.sujo = True

    def percentual(self, n):
        r = self.fase(n)
        return round(
            (
                len(set(r["moedas"]) & {p[0] for p in FASES[n].moedas})
                + len(set(r["especiais"]) & {p[0] for p in FASES[n].especiais})
            )
            * 100
            / 33
        )

    def estado(self, n):
        r = self.fase(n)
        if r["concluida"]:
            return "100%" if self.percentual(n) == 100 else "CONCLUIDO"
        return "LIBERADO" if self.liberada(n) else "BLOQUEADO"
