"""Maquinas de estado dos dez puzzles; independencia da apresentacao e da fisica."""

from dataclasses import dataclass, field


@dataclass
class Puzzle:
    fase: int
    ativos: set = field(default_factory=set)
    sequencia: list = field(default_factory=list)
    segredo: bool = False
    resolvido: bool = False
    placas: set = field(default_factory=set)
    programa: list = field(default_factory=lambda: ["ESPERAR", "ATIVAR", "MOVER"])
    execucao: float = -1
    robo_x: float = 0
    turbinas: dict = field(default_factory=lambda: {"1": 0, "2": 0, "3": 0})
    boss_etapa: int = 0
    erro: str = ""
    espera: float = 1.2

    def acionar(self, ident):
        self.erro = ""
        self.ativos.add(ident)
        if self.fase == 1:
            self.resolvido = {"a", "b"} <= self.ativos
        elif self.fase == 2:
            self.resolvido = {0, 1} <= self.placas and "motor" in self.ativos
            if not self.resolvido:
                self.ativos.discard("motor")
                self.erro = "POSICIONE AS DUAS CAIXAS PRIMEIRO"
        elif self.fase == 3:
            self.sequencia = (self.sequencia + [ident])[-3:]
            if self.sequencia == ["1", "3", "2"]:
                self.segredo = True
            if self.sequencia == ["1", "2", "3"]:
                self.resolvido = True
        elif self.fase == 4:
            self.resolvido = {"1", "2", "3"} <= self.ativos
        elif self.fase == 5:
            self.resolvido = {"contrapeso", "rota", "carrinho"} <= self.ativos
        elif self.fase == 6:
            self._ordem(ident, ["entrada", "pressao", "saida"])
        elif self.fase == 7:
            self.erro = "ORGANIZE OS COMANDOS E EXECUTE COM ENTER"
        elif self.fase == 8:
            self.turbinas[ident] = (self.turbinas[ident] + 1) % 3
            self.resolvido = self.resolvido or self.turbinas == {"1": 1, "2": 2, "3": 1}
            self.segredo = self.segredo or self.turbinas == {"1": 2, "2": 2, "3": 2}
        elif self.fase == 9:
            self._ordem(ident, ["circuito", "bomba", "plataforma", "ventilacao", "seguranca"])
        elif self.fase == 10:
            preparacao = ["energia", "hidraulica", "mecanismo"]
            if ident in preparacao:
                self._ordem(ident, preparacao, concluir=False)

    def _ordem(self, ident, ordem, concluir=True):
        if self.sequencia == ordem:
            return
        if ident in self.sequencia:
            return
        esperado = ordem[len(self.sequencia)]
        if ident == esperado:
            self.sequencia.append(ident)
        else:
            self.ativos.discard(ident)
            self.erro = "OBSERVE A ORDEM DOS INDICADORES"
            return
        if concluir and self.sequencia == ordem:
            self.resolvido = True

    def executar(self):
        if self.fase != 7:
            return
        self.execucao = 0
        self.robo_x = 0
        self.erro = ""

    def atualizar(self, dt):
        if self.execucao < 0:
            return
        self.execucao += dt
        # O braco precisa mover a caixa, aguardar o sensor estabilizar e so entao ativar.
        etapa = 0 if self.execucao < 1.2 else 1 if self.execucao < 1.2 + self.espera else 2
        comando = self.programa[etapa]
        if comando == "MOVER":
            self.robo_x = min(1, self.robo_x + dt / 1.2)
        if self.execucao >= 2.4 + self.espera:
            sucesso = (
                self.programa == ["MOVER", "ESPERAR", "ATIVAR"]
                and self.robo_x > 0.9
                and self.espera >= 0.6
            )
            self.resolvido = self.resolvido or sucesso
            self.segredo = self.segredo or (sucesso and self.espera <= 0.65)
            if not sucesso:
                self.erro = "SENSOR EXIGE: MOVER, ESTABILIZAR, ATIVAR"
            self.execucao = -1

    def exportar(self):
        return {
            "ativos": sorted(self.ativos),
            "sequencia": list(self.sequencia),
            "segredo": self.segredo,
            "resolvido": self.resolvido,
            "placas": sorted(self.placas),
            "programa": list(self.programa),
            "turbinas": dict(self.turbinas),
            "boss_etapa": self.boss_etapa,
            "espera": self.espera,
        }

    def restaurar(self, dados):
        if not isinstance(dados, dict):
            return
        self.ativos = set(dados.get("ativos", []))
        self.sequencia = list(dados.get("sequencia", []))
        self.placas = set(dados.get("placas", []))
        self.programa = list(dados.get("programa", self.programa))
        self.segredo = bool(dados.get("segredo"))
        self.resolvido = bool(dados.get("resolvido"))
        self.turbinas = dict(dados.get("turbinas", self.turbinas))
        self.boss_etapa = int(dados.get("boss_etapa", 0))
        self.espera = float(dados.get("espera", 1.2))
