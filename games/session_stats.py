"""Contadores por partida no arquivo de conquistas, com encerramento idempotente."""

IDS = ("flappy", "snake", "city_corrida", "city_aventura")
CAMPOS = ("partidas", "mortes", "abates", "moedas_ganhas", "recorde", "vitorias")


def numero(valor):
    try:
        return max(0, int(valor))
    except (TypeError, ValueError, OverflowError):
        return 0


def contadores(servico, jogo):
    grupos = servico.stats.get("minijogos", {})
    grupo = grupos.get(jogo, {}) if isinstance(grupos, dict) else {}
    if not isinstance(grupo, dict):
        grupo = {}
    saida = {k: numero(grupo.get(k)) for k in CAMPOS}
    legado = {"flappy": "flappy_partidas", "city_aventura": "aventura_partidas"}.get(jogo)
    if legado:
        saida["partidas"] = max(saida["partidas"], numero(servico.stats.get(legado)))
    return saida


class SessaoPartida:
    def __init__(self, servico, jogo):
        if jogo not in IDS:
            raise ValueError(jogo)
        self.servico, self.jogo, self.ativa = servico, jogo, False

    def grupo(self):
        grupos = self.servico.stats.get("minijogos")
        if not isinstance(grupos, dict):
            grupos = {}
            self.servico.stats["minijogos"] = grupos
        if not isinstance(grupos.get(self.jogo), dict):
            grupos[self.jogo] = contadores(self.servico, self.jogo)
        return grupos[self.jogo]

    def iniciar(self):
        if self.ativa:
            raise RuntimeError("Encerre a partida antes de reiniciar.")
        grupo = self.grupo()
        grupo["partidas"] = numero(grupo.get("partidas")) + 1
        self.ativa = True
        self.servico.salvar()

    def finalizar(self, pontos=0, moedas=0, abates=0, morte=False, vitoria=False):
        if not self.ativa:
            return False
        grupo = self.grupo()
        grupo["mortes"] = numero(grupo.get("mortes")) + int(bool(morte))
        grupo["vitorias"] = numero(grupo.get("vitorias")) + int(bool(vitoria))
        for chave, valor in (("moedas_ganhas", moedas), ("abates", abates)):
            grupo[chave] = numero(grupo.get(chave)) + numero(valor)
        grupo["recorde"] = max(numero(grupo.get("recorde")), numero(pontos))
        self.ativa = False
        self.servico.salvar()
        return True
