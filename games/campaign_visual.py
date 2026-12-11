"""Visual da campanha: mapa, mecanismos, exploracao e resultados em superficies reutilizadas."""

import math
from functools import lru_cache

import pygame

from games.campaign_art import ArteCampanha
from games.campaign_levels import FASES
from games.campaign_model import DURACAO_ENTRADA
from games.city_adventure import VisualAventura, pose_aventura
from games.city_visual import ASSETS, AZUL, ROXO


def areas_mapa():
    # Centros dos dez pedestais da imagem ilustrada, em coordenadas logicas.
    centros = (
        (100, 212),
        (307, 212),
        (500, 212),
        (696, 212),
        (899, 212),
        (899, 418),
        (681, 418),
        (500, 418),
        (307, 418),
        (103, 418),
    )
    return {i: pygame.Rect(x - 44, y - 42, 88, 84) for i, (x, y) in enumerate(centros, 1)}


class VisualCampanha:
    def __init__(self, visual):
        self.v = visual
        self.base = VisualAventura(visual)
        self.fundos = {n: self.base.fundos[f.fundo - 1] for n, f in FASES.items()}
        for n, nome in ((7, "automacao_campanha.png"), (8, "aerodinamica_campanha.png")):
            self.fundos[n] = pygame.transform.scale(
                pygame.image.load(str(ASSETS / "fundos" / nome)).convert(), (1000, 650)
            )
        self.agua = pygame.Surface((1000, 650), pygame.SRCALPHA)
        self.diploma = pygame.transform.scale(
            pygame.image.load(
                str(ASSETS.parent / "achievements/icons/city_diploma.png")
            ).convert_alpha(),
            (68, 68),
        )
        self.tempo_ui = 0.0
        self.clique_em = -1.0
        self.respingos = []
        self.submerso = False
        self.arte = ArteCampanha()
        self.arte.aquecer()
        for largura in (130, 360):
            for quadro in range(4):
                self.arte.faixa("esteira", (largura, 22), quadro, True)
        engrenagem = self.arte.imagem("engrenagem", (48, 48))
        self.engrenagens = [pygame.transform.rotate(engrenagem, i * 30) for i in range(12)]
        self.mapa_ilustrado = self.arte.imagem("mapa_periodos", (1000, 650))
        self.resultado_ilustrado = self.arte.imagem("periodo_concluido", (1000, 650))
        self.intros = {n: self.arte.imagem(f"entrada_{n:02d}", (720, 468)) for n in FASES}
        self.contadores = {n: self.arte.imagem(f"contagem_{n}", (96, 104)) for n in (1, 2, 3)}
        self.nos = {
            estado: self.arte.imagem("no_" + estado, (48, 48))
            for estado in ("liberado", "bloqueado", "concluido", "atual")
        }
        self.nos_pulso = [
            pygame.transform.scale(self.nos["atual"], (48 + i, 48 + i)) for i in range(9)
        ]
        self.fantasmas = {}
        for nome in ("moeda", "engrenagem"):
            img = self.arte.imagem(nome, (22, 22)).copy()
            img.set_alpha(65)
            self.fantasmas[nome] = img

    def atualizar(self, dt):
        self.tempo_ui += min(dt, 0.1)
        self.respingos = [
            (x, y - v * dt, v, vida - dt) for x, y, v, vida in self.respingos if vida > dt
        ]

    def painel_pixel(self, tela, r, cor=AZUL):
        nome = "painel_roxo" if cor == ROXO else "painel_laranja" if cor[0] > 220 else "painel_azul"
        self.arte.desenhar(tela, nome, r)

    @lru_cache(maxsize=120)
    def plataforma(self, tamanho, cor, material="metal"):
        nome = "gelo" if material == "gelo" else "circuito"
        return self.arte.faixa(nome, tamanho)

    def botao(self, tela, r, texto, mouse):
        hover = r.collidepoint(mouse)
        pressionado = hover and pygame.mouse.get_pressed()[0]
        r = r.move(0, 2 if pressionado else -2 if hover else 0)
        nome = "botao_pressionado" if pressionado else "botao_hover" if hover else "botao_normal"
        self.arte.desenhar(tela, nome, r)
        escala = 2 if len(texto) * 12 < r.w - 20 else 1
        self.v.texto(tela, texto, r.center, escala)

    def mapa(self, tela, progresso, selecionado, mouse):
        tela.blit(self.mapa_ilustrado, (0, 0))
        atual = next((n for n in FASES if not progresso.fase(n).get("concluida")), 10)
        for n, r in areas_mapa().items():
            registro = progresso.fase(n)
            livre = progresso.liberada(n)
            estado = (
                "bloqueado"
                if not livre
                else "concluido"
                if registro.get("concluida")
                else "atual"
                if n == atual
                else "liberado"
            )
            img = self.nos[estado]
            if estado == "atual":
                img = self.nos_pulso[int((math.sin(self.tempo_ui * 4) + 1) * 4)]
            centro = (r.centerx, r.centery - 8)
            tela.blit(img, img.get_rect(center=centro))
            if n == selecionado or r.collidepoint(mouse):
                chave = self.arte.imagem("chave", (22, 22))
                tela.blit(chave, (r.right - 8, r.top + 6))
            if progresso.percentual(n) == 100:
                self.v.texto(tela, "100%", (r.centerx + 40, r.y), 1, (255, 220, 119))
        registro = progresso.fase(selecionado)
        self.painel_pixel(tela, pygame.Rect(80, 481, 840, 59), FASES[selecionado].cor)
        self.v.texto(
            tela,
            f"{selecionado:02d} // {FASES[selecionado].nome} // {progresso.estado(selecionado)}",
            (500, 499),
            2,
            FASES[selecionado].cor,
        )
        self.v.texto(
            tela,
            f"{len(registro['moedas'])}/30 MOEDAS // {len(registro['especiais'])}/3 ENGRENAGENS // RECORDE {registro.get('recorde', 0)}",
            (500, 522),
            1,
        )
        self.botao(tela, pygame.Rect(100, 551, 350, 46), "AVENTURA ARCADE ANTERIOR", mouse)
        self.botao(tela, pygame.Rect(550, 551, 350, 46), "VOLTAR", mouse)
        self.v.texto(tela, "SETAS: ESCOLHER // ENTER: ENTRAR // ESC: VOLTAR", (500, 622), 1)

    def cenario(self, tela, j):
        camera = max(0.0, min(j.comprimento - 1000, j.x - 350))
        fundo = self.fundos[j.periodo]
        self.v.repetir(tela, fundo, j.x * 0.035, 0)
        for i, r in enumerate(j.solidos):
            if j.frageis.get(i, 0) < 0:
                continue
            rect = r.move(-round(camera), 0)
            if rect.right < 0 or rect.left > 1000 or rect.top > 650:
                continue
            if r.h >= 100 and i != j.indice_portao and i not in j.portas:
                pygame.draw.rect(tela, (9, 23, 42), rect)
                pygame.draw.line(tela, j.config.cor, rect.topleft, rect.topright, 3)
            else:
                material = (
                    ("madeira" if i % 2 else "pedra")
                    if j.periodo == 1
                    else "gelo"
                    if j.periodo == 4
                    else "madeira"
                    if i in j.frageis
                    else "metal"
                )
                tela.blit(self.plataforma(rect.size, j.config.cor, material), rect)
                if i in j.frageis:
                    self.v.texto(tela, "/ / /", rect.center, 1, (255, 125, 145))
        quadro = int(j.tempo_fase * 7) % 4
        if j.periodo in (6, 9, 10):
            drenada = (
                j.puzzle.resolvido
                if j.periodo == 6
                else ("bomba" if j.periodo == 9 else "hidraulica") in j.puzzle.ativos
            )
            superficie = (
                550 if drenada else 470 if j.periodo == 6 and len(j.puzzle.sequencia) > 1 else 365
            )
            inicio, fim = (
                (1050, 2200) if j.periodo == 6 else (1450, 2100) if j.periodo == 9 else (2500, 3100)
            )
            altura = 550 - superficie
            if altura:
                tile = self.arte.imagem(f"agua_{quadro}", (128, altura))
                self.agua.fill((0, 0, 0, 0))
                for x in range(round(inicio - camera), round(fim - camera), 128):
                    if x < 1000 and x + 128 > 0:
                        self.agua.blit(
                            tile,
                            (x, superficie),
                            pygame.Rect(0, 0, min(128, round(fim - camera) - x), altura),
                        )
                self.agua.set_alpha(145)
                tela.blit(self.agua, (0, 0))
            dentro = inicio < j.rect.centerx < fim and j.rect.bottom > superficie
            if dentro != self.submerso:
                self.respingos.append((j.rect.centerx, superficie, 20, 0.5))
            self.submerso = dentro
            for x, y, v, vida in self.respingos:
                img = self.arte.imagem("respingo", (40, 30))
                tela.blit(img, img.get_rect(midbottom=(round(x - camera), round(y))))
        if "gelo" in j.config.mecanicas:
            tela.blit(self.arte.faixa("gelo", (1300, 25)), (round(900 - camera), 548))
        if j.periodo == 2:
            tela.blit(self.arte.faixa("lava", (1000, 42), quadro), (0, 574))
        for r, vel in j.esteiras:
            rect = pygame.Rect(round(r.x - camera), r.y, r.w, 22)
            if rect.right < 0 or rect.left > 1000:
                continue
            tela.blit(self.arte.faixa("esteira", rect.size, quadro, vel < 0), rect)
        for r, off in j.lasers:
            rect = r.move(-round(camera), 0)
            pygame.draw.rect(tela, (255, 72, 121) if j.laser_ativo(off) else (124, 91, 71), rect)
            if not j.laser_ativo(off):
                self.v.texto(tela, "!", rect.center, 1)
        for r, vel in j.ventos:
            for i in range(12):
                x = round(r.x - camera + (j.tempo_fase * vel + i * 47) % r.w)
                y = max(160, r.top) + i % 4 * 65
                if 0 < x < 1000:
                    self.v.texto(tela, ">" if vel > 0 else "<", (x, y), 1, (109, 174, 210))
        if j.periodo == 8 and j.puzzle.segredo:
            for y in range(100, 500, 65):
                self.v.texto(tela, "^", (round(3340 - camera), y), 2, ROXO)
        return camera

    def mecanismos(self, tela, j, camera):
        for caixa in j.caixas:
            self.v.icone(tela, "caixa", (round(caixa.x - camera + 21), round(caixa.y + 21)), 42)
            if caixa.peso == 2:
                pygame.draw.circle(tela, (182, 196, 219), (round(caixa.x - camera + 8), 548), 6)
                pygame.draw.circle(tela, (182, 196, 219), (round(caixa.x - camera + 34), 548), 6)
        if j.periodo == 2:
            for i, x in enumerate((1280, 1550)):
                r = pygame.Rect(round(x - camera - 25), 540, 50, 10)
                tela.blit(self.arte.imagem("placa", (50, 14)), r.topleft)
                self.v.texto(tela, str(i + 1), (r.centerx, 522), 1)
            for i, (x, y) in enumerate(((1280, 485), (1550, 485), (1940, 215))):
                ligada = i in j.puzzle.placas if i < 2 else j.puzzle.resolvido
                img = self.engrenagens[int(j.tempo_fase * 7) % 12 if ligada else 0]
                tela.blit(img, img.get_rect(center=(round(x - camera), y)))
        for ident, x, y, tipo in j.definicao.controles:
            cx = round(x - camera)
            if not -50 < cx < 1050:
                continue
            ativo = ident in j.puzzle.ativos
            if j.periodo == 8:
                ativo = j.puzzle.turbinas[ident] == {"1": 1, "2": 2, "3": 1}[ident]
            cor = (101, 242, 165) if ativo else j.config.cor
            r = pygame.Rect(cx - 16, y, 32, 32 if tipo != "botao" else 12)
            nome = {
                "botao": "placa",
                "alavanca": "alavanca",
                "interruptor": "interruptor",
                "valvula": "valvula",
                "painel": "terminal",
                "turbina": "turbina",
            }[tipo]
            tamanho = {
                "placa": (50, 14),
                "alavanca": (38, 46),
                "interruptor": (36, 38),
                "valvula": (38, 42),
                "terminal": (48, 54),
                "turbina": (42, 42),
            }[nome]
            img = self.arte.imagem(nome, tamanho)
            tela.blit(img, img.get_rect(midbottom=(cx, r.bottom)))
            if ativo:
                self.v.texto(tela, "OK", (cx + 25, y + 8), 1, (101, 242, 165))
            if tipo == "turbina" and j.periodo == 8:
                self.v.texto(tela, ("<", ">", "^")[j.puzzle.turbinas[ident]], (cx, y + 8), 2)
            rotulo = (
                (
                    (
                        "VALVULA "
                        if tipo == "valvula"
                        else "CIRCUITO "
                        if tipo == "interruptor"
                        else "TURBINA "
                    )
                    + ident
                )
                if ident in ("1", "2", "3")
                else ident.upper()
            )
            largura = max(48, len(rotulo) * 7 + 12)
            self.painel_pixel(tela, pygame.Rect(cx - largura // 2, y - 29, largura, 23), cor)
            self.v.texto(tela, rotulo, (cx, y - 18), 1, cor)
            if j.periodo == 8:
                self.v.texto(
                    tela,
                    "DUTO " + {"1": ">", "2": "^", "3": ">"}[ident],
                    (cx, y + 48),
                    1,
                    (147, 176, 209),
                )
            if abs(j.rect.centerx - x) < 68 and abs(j.rect.centery - y) < 75 and tipo != "botao":
                self.v.texto(tela, "E", (cx, y - 47), 2)
        if j.periodo == 3:
            self.v.texto(tela, "1 > 2 > 3", (round(530 - camera), 410), 2, AZUL)
            self.v.texto(tela, "EXTRA: 1 > 3 > 2", (round(2760 - camera), 285), 1, ROXO)
        if j.periodo == 4:
            for r in j.molas:
                for n in range(5):
                    y = 530 - int((j.tempo_fase * 110 + n * 30) % 180)
                    pygame.draw.rect(
                        tela,
                        (160, 214, 239),
                        (round(r.centerx - camera + math.sin(n + j.tempo_fase) * 7), y, 5, 7),
                    )
            self.v.texto(
                tela,
                "PONTE ESTAVEL" if j.puzzle.resolvido else "MAQUINA CONGELADA",
                (round(2100 - camera), 300),
                1,
                AZUL,
            )
        if j.periodo == 5:
            cor = (99, 239, 172) if "rota" in j.puzzle.ativos else (231, 149, 105)
            pygame.draw.line(tela, cor, (round(2050 - camera), 548), (round(2410 - camera), 548), 6)
            for x in range(2050, 2411, 35):
                pygame.draw.line(
                    tela,
                    (148, 173, 198),
                    (round(x - camera), 551),
                    (round(x - camera + 15), 568),
                    2,
                )
            self.v.texto(
                tela, "PONTE: 1 / CARRINHO: 2", (round(2170 - camera), 470), 1, (255, 190, 95)
            )
            self.v.texto(
                tela,
                "REFORCADA" if "rota" in j.puzzle.ativos else "ROTA FRAGIL",
                (round(2170 - camera), 490),
                1,
            )
        if j.periodo == 7:
            x = round(1760 + j.puzzle.robo_x * 180 - camera)
            tela.blit(self.arte.faixa("circuito", (130, 18)), (x, 450))
            self.v.icone(tela, "caixa", (x + 65, 430), 38)
            self.v.texto(tela, "SENSOR", (round(2005 - camera), 480), 1, AZUL)
        for x in j.definicao.checkpoints:
            cx = round(x - camera)
            img = self.arte.imagem("checkpoint", (36, 74))
            tela.blit(img, (cx - 5, 476))
        gx = round(j.comprimento - 230 - camera)
        if j.puzzle.resolvido:
            tela.blit(self.arte.imagem("portal", (66, 128)), (gx - 15, 422))
        self.v.texto(
            tela,
            "ABERTO" if j.puzzle.resolvido else "RESOLVA O PUZZLE",
            (gx, 160),
            1,
            (103, 245, 174) if j.puzzle.resolvido else (255, 180, 99),
        )

    def desenhar(self, tela, j, mouse):
        if j.estado in ("PAUSADO", "GAMEOVER"):
            nome = "city_pausa" if j.estado == "PAUSADO" else "city_morte"
            self.v.menus_ilustrados.desenhar(tela, nome, mouse)
            self.v.texto(
                tela,
                f"PERIODO {j.periodo} // {j.pontos} PONTOS",
                (500, 234 if j.estado == "PAUSADO" else 265),
                2,
            )
            if j.estado == "GAMEOVER":
                self.v.texto(tela, "TENTAR NOVAMENTE RETOMA O CHECKPOINT", (500, 312), 1, AZUL)
            return
        camera = self.cenario(tela, j)
        self.mecanismos(tela, j, camera)
        r = j.coleta
        for tipo, moedas in (("moedas", j.definicao.moedas), ("especiais", j.especiais_locais)):
            for ident, x, y in moedas:
                if not -30 < x - camera < 1030:
                    continue
                if (
                    tipo == "especiais"
                    and ident == "e3"
                    and j.periodo in (3, 7, 8)
                    and not j.puzzle.segredo
                ):
                    continue
                nome = "moeda" if tipo == "moedas" else "engrenagem"
                if ident in r[tipo]:
                    img = self.fantasmas[nome]
                else:
                    img = self.arte.imagem(
                        f"{nome}_{int(j.tempo_fase * 8) % 4}",
                        (22, 22) if tipo == "moedas" else (32, 32),
                    )
                tela.blit(
                    img,
                    img.get_rect(
                        center=(round(x - camera), round(y + math.sin(j.tempo_fase * 5 + x) * 2))
                    ),
                )
        for robo in j.robos:
            if robo.vivo:
                self.v.icone(
                    tela,
                    "besouro_" + str(int(j.tempo * 6) % 2),
                    (round(robo.x - camera + 17), 533),
                    40,
                    34,
                )
        if j.periodo == 10:
            bx = round(5540 - camera)
            for x in range(round(4750 - camera), bx + 90, 80):
                tela.blit(self.arte.imagem("caminho", (80, 14)), (x, 536))
            quadro = (
                3
                if j.puzzle.boss_etapa >= 3
                else 2
                if j.boss_exposto
                else int(j.tempo_fase * 4) % 2
            )
            tela.blit(self.arte.imagem(f"nucleo_{quadro}", (180, 220)), (bx, 330))
            for n in range(j.puzzle.boss_etapa):
                tela.blit(self.arte.imagem("chip", (16, 16)), (bx + n * 24 + 54, 553))
            if j.boss_inicio is not None and j.puzzle.boss_etapa < 3:
                t = j.boss_tempo
                if t < 1.85:
                    pygame.draw.rect(
                        tela,
                        (255, 83, 121) if t >= 1.5 else (255, 197, 105),
                        (round(j.boss_alvo - camera - 85), 530, 170, 20),
                        2 if t < 1.5 else 0,
                    )
                if j.puzzle.boss_etapa >= 1 and 3.0 < t < 4.1:
                    pygame.draw.line(
                        tela,
                        (255, 90, 135) if t >= 3.5 else (125, 65, 87),
                        (round(4400 - camera), 420),
                        (round(5700 - camera), 420),
                        15 if t >= 3.5 else 2,
                    )
                if j.puzzle.boss_etapa >= 2 and 2.0 < t < 2.65:
                    pygame.draw.line(
                        tela,
                        (255, 193, 109),
                        (round(4400 - camera), 540),
                        (round(5700 - camera), 540),
                        9 if t >= 2.3 else 2,
                    )
                self.v.texto(
                    tela,
                    f"CHEFE: ETAPA {j.puzzle.boss_etapa + 1}/3 // "
                    + ("NUCLEO EXPOSTO" if j.boss_exposto else "OBSERVE OS AVISOS"),
                    (500, 135),
                    2,
                )
        alpha = min(1.0, j.acumulador * 120)
        px = j.anterior[0] + (j.x - j.anterior[0]) * alpha
        py = j.anterior[1] + (j.y - j.anterior[1]) * alpha
        img = self.base.herois[pose_aventura(j), j.direcao]
        tela.blit(img, img.get_rect(midbottom=(round(px - camera + 17), round(py + 54))))
        self.arte.desenhar(tela, "painel_azul", pygame.Rect(0, 0, 1000, 96))
        self.v.texto(tela, f"{j.periodo:02d} // {j.definicao.nome}", (285, 25), 2, j.config.cor)
        self.v.texto(
            tela, f"{len(r['moedas'])}/30 MOEDAS // {len(r['especiais'])}/3 ESPECIAIS", (755, 25), 2
        )
        self.v.texto(tela, j.definicao.dica, (500, 62), 1)
        if j.puzzle.resolvido:
            tela.blit(self.arte.imagem("chave", (22, 22)), (954, 12))
        progresso = self.arte.imagem("progresso", (156, 18))
        tela.blit(progresso, (820, 73))
        fracao = (len(r["moedas"]) + len(r["especiais"])) / 33
        trilha = self.arte.imagem("caminho", (128, 8))
        tela.blit(trilha, (838, 78), pygame.Rect(0, 0, round(128 * fracao), 8))
        self.v.texto(
            tela,
            "A/D OU SETAS: MOVER // SHIFT: CORRER // ESPACO/W: PULAR // E: USAR // R: CHECKPOINT // ESC: PAUSA",
            (500, 625),
            1,
        )
        if j.mensagem_em > 0:
            self.v.texto(tela, j.mensagem, (500, 112), 1, (255, 213, 125))
        if j.contagem > 0:
            entrada = min(1.0, (DURACAO_ENTRADA - j.contagem) * 5)
            saida = min(1.0, j.contagem * 5)
            cy = round(100 - 100 * (1 - min(entrada, saida)))
            tela.blit(self.intros[j.periodo], (140, cy))
            img = self.contadores[max(1, j.numero_contagem)]
            tela.blit(img, img.get_rect(center=(500, cy + 409)))
        if j.painel_aberto:
            self.programa(tela, j)
        if j.estado == "RESULTADO":
            self.resultado(tela, j, mouse)

    def programa(self, tela, j):
        rect = pygame.Rect(110, 170, 780, 330)
        self.arte.desenhar(tela, "painel_programa", rect)
        for x in range(145, 860, 50):
            y = 248 + int((self.tempo_ui * 12 + x) % 8)
            tela.blit(self.arte.imagem("chip", (16, 16)), (x, y))
        for i, cmd in enumerate(j.puzzle.programa):
            r = pygame.Rect(155 + i * 235, 280, 220, 65)
            self.arte.desenhar(tela, "botao_hover" if i == j.cursor_programa else "botao_normal", r)
            self.v.texto(tela, cmd, r.center, 2)
        self.v.texto(tela, "ESQUERDA/DIREITA: SLOT // CIMA/BAIXO: COMANDO", (500, 381), 1)
        self.v.texto(
            tela,
            f"TAB: ESPERA {j.puzzle.espera:.1f}S // ENTER: EXECUTAR // E/ESC: FECHAR",
            (500, 415),
            1,
        )
        self.v.texto(tela, "PISTA: MOVER CAIXA > ESTABILIZAR SENSOR > ATIVAR", (500, 452), 1, ROXO)

    def resultado(self, tela, j, mouse):
        t = getattr(j, "tempo_festa", 0.0)
        tela.blit(self.resultado_ilustrado, (0, round(30 * max(0, 1 - t * 4))))
        self.v.texto(
            tela, f"PERIODO {j.periodo:02d} // {j.definicao.nome}", (500, 272), 1, j.config.cor
        )
        r = j.coleta
        self.v.texto(
            tela,
            f"{len(r['moedas'])}/30 MOEDAS // {len(r['especiais'])}/3 ENGRENAGENS",
            (500, 307),
            2,
        )
        percentual = round((len(r["moedas"]) + len(r["especiais"])) * 100 / 33)
        self.v.texto(
            tela, f"{j.pontos} PONTOS // {j.tempo:.1f} SEGUNDOS // {percentual}%", (500, 338), 2
        )
        iniciais = getattr(j, "colecao_inicial", (0, 0))
        self.v.texto(
            tela,
            f"NESTA TENTATIVA: +{len(r['moedas']) - iniciais[0]} MOEDAS // +{len(r['especiais']) - iniciais[1]} ENGRENAGENS // {j.eliminados} ABATES",
            (500, 365),
            1,
        )
        if j.periodo < 10:
            self.v.texto(tela, "EXPLORE NOVAMENTE PARA COMPLETAR A COLECAO", (500, 392), 1, ROXO)
        for i in range(24):
            x = 120 + (i * 137) % 760
            y = 150 + int((t * 48 + i * 47) % 240)
            pygame.draw.rect(tela, j.config.cor if i % 2 else AZUL, (x, y, 3, 3))
        if j.periodo == 10:
            tela.blit(self.diploma, (112, 152))
            total_m = sum(len(j.progresso.fase(n)["moedas"]) for n in FASES)
            total_e = sum(len(j.progresso.fase(n)["especiais"]) for n in FASES)
            self.v.texto(
                tela,
                f"CAMPANHA: {total_m}/300 MOEDAS // {total_e}/30 ENGRENAGENS",
                (500, 399),
                1,
                AZUL,
            )
        for nome, rect in (
            ("botao_proximo", pygame.Rect(190, 427, 290, 50)),
            ("botao_mapa", pygame.Rect(520, 427, 290, 50)),
        ):
            if j.periodo == 10 and nome == "botao_proximo":
                nome = "botao_mapa"
            if rect.collidepoint(mouse):
                rect = rect.move(0, -2)
            self.arte.desenhar(tela, nome, rect)
