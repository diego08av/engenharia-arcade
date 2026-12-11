"""Flappy Bird — quatro telas PNG independentes, sem deformação."""

import json
import math
import os
import sys
from pathlib import Path

import pygame

from games.audio import AudioArcade
from games.cenarios import desenhar_cano, desenhar_cenario
from games.flappy_model import atualizar as atualizar_flappy
from games.flappy_model import novo_jogo
from games.personagens import PERSONAGENS, desenhar_personagem

LARGURA, ALTURA, FPS = 1000, 650, 60
GRAVIDADE, IMPULSO, RAIO_PASSARO = 0.45, -9, 20
LARGURA_CANO, ABERTURA_CANOS = 85, 210
VELOCIDADE_CANOS, INTERVALO_CANOS = 4, 95
ALTURA_CHAO = 0
BRANCO = (255, 255, 255)
DOURADO = (255, 215, 65)
RAIZ = (
    Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
)
PASTA_SALVAMENTO = (
    (Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "EngenhariaArcade" / "dados")
    if getattr(sys, "frozen", False)
    else RAIZ / "dados"
)
ARQUIVO_DADOS = PASTA_SALVAMENTO / "progresso.json"
PASTA_TELAS = RAIZ / "assets" / "flappy"
ARQUIVOS_TELAS = (
    "tela_inicial.png",
    "loja_classico.png",
    "loja_robo.png",
    "loja_heroi.png",
    "selecao_mapas.png",
    "pausa.png",
    "gameover_nova_york.png",
    "gameover_classico.png",
)


# Fundo do mapa classico: imagem sem canos, personagens ou HUD.
CAMINHO_MAPA_CLASSICO = PASTA_TELAS / "mapa_classico.png"


def carregar_fundo_mapa(nome):
    caminho = PASTA_TELAS / nome
    try:
        imagem = pygame.image.load(str(caminho)).convert()
        # Preenche a tela sem deformar a arte; recorta somente o excedente.
        largura, altura = imagem.get_size()
        fator = max(LARGURA / largura, ALTURA / altura)
        imagem = pygame.transform.scale(
            imagem, (math.ceil(largura * fator), math.ceil(altura * fator))
        )
        return imagem.subsurface(
            pygame.Rect(
                (imagem.get_width() - LARGURA) // 2,
                (imagem.get_height() - ALTURA) // 2,
                LARGURA,
                ALTURA,
            )
        ).copy()
    except (pygame.error, OSError) as erro:
        print("Erro ao carregar fundo:", caminho, erro)
        return None


def carregar_fundo_classico():
    return carregar_fundo_mapa("mapa_classico.png")


def desenhar_ambiente_urbano(tela, tempo):
    """Nave distante puramente decorativa, sem participar das colisoes."""
    x = int((tempo * 0.85 + 180) % (LARGURA + 180) - 90)
    y = int(100 + math.sin(tempo * 0.025) * 12)
    chama = 12 + (tempo // 5 % 3) * 3
    pygame.draw.polygon(
        tela, (99, 157, 223), [(x - 22, y - 3), (x - 22 - chama, y), (x - 22, y + 4)]
    )
    pygame.draw.polygon(
        tela,
        (37, 52, 99),
        [
            (x - 26, y + 4),
            (x - 12, y - 5),
            (x - 5, y - 13),
            (x + 7, y - 13),
            (x + 15, y - 4),
            (x + 29, y + 4),
            (x + 17, y + 9),
            (x - 17, y + 9),
        ],
    )
    pygame.draw.rect(tela, (137, 155, 197), (x - 22, y, 46, 5))
    pygame.draw.rect(tela, (85, 210, 238), (x - 4, y - 9, 11, 6))
    luz = (255, 203, 109) if tempo // 20 % 2 else (93, 166, 206)
    for dx in (-13, 0, 13):
        pygame.draw.rect(tela, luz, (x + dx, y + 6, 4, 2))


def desenhar_nuvem_pixel(tela, x, y, escala=1):
    """Nuvem discreta em pixels, parcialmente transparente."""
    bloco = max(3, int(6 * escala))
    forma = [
        "    111111      ",
        "  1111111111    ",
        " 111111111111   ",
        "111111111111111 ",
        "1111111111111111",
        " 11111111111111 ",
    ]
    nuvem = pygame.Surface((len(forma[0]) * bloco, len(forma) * bloco), pygame.SRCALPHA)
    for linha, texto_linha in enumerate(forma):
        for coluna, pixel in enumerate(texto_linha):
            if pixel == "1":
                cor = (250, 253, 255, 110) if linha < 4 else (202, 234, 255, 100)
                pygame.draw.rect(nuvem, cor, (coluna * bloco, linha * bloco, bloco, bloco))
    tela.blit(nuvem, (int(x), int(y)))


def desenhar_passarinho_distante(tela, x, y, fase, escala=1):
    """Pequena silhueta em pixel art. Nao possui colisao."""
    tamanho = max(2, int(escala))
    # Duas posicoes de asa alternadas para sugerir batimento.
    asas = (
        ["1       1", " 11   11 ", "   11111 ", "    111  "],
        ["         ", "11     11", "  11  11 ", "    111  "],
    )
    sprite = asas[(int(fase) // 12) % 2]
    cor = (34, 94, 140)
    for linha, pixels in enumerate(sprite):
        for coluna, pixel in enumerate(pixels):
            if pixel == "1":
                pygame.draw.rect(
                    tela,
                    cor,
                    (int(x) + coluna * tamanho, int(y) + linha * tamanho, tamanho, tamanho),
                )


def desenhar_ambiente_classico(tela, tempo):
    """Elementos decorativos animados com velocidades diferentes."""
    # Nuvens passam lentamente, em duas camadas de profundidade.
    for inicio, y, velocidade, escala in (
        (110, 92, 0.24, 0.85),
        (650, 170, 0.34, 0.65),
        (990, 65, 0.19, 0.72),
    ):
        largura_ciclo = LARGURA + 230
        x = (inicio - tempo * velocidade) % largura_ciclo - 160
        desenhar_nuvem_pixel(tela, x, y, escala)
    # Pequenos passaros voam em sentido oposto as nuvens.
    for inicio, y, velocidade, tamanho, fase in (
        (-120, 195, 0.75, 2, 0),
        (-200, 232, 0.75, 2, 9),
        (-500, 130, 1.05, 2, 18),
        (-780, 270, 0.62, 2, 6),
    ):
        x = (inicio + tempo * velocidade) % (LARGURA + 400) - 200
        desenhar_passarinho_distante(tela, x, y, tempo + fase, tamanho)


def carregar_dados():
    padrao = {"recorde": 0, "moedas": 0, "desbloqueados": ["CLASSICO"], "selecionado": "CLASSICO"}
    try:
        with ARQUIVO_DADOS.open("r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        if not isinstance(dados, dict):
            return padrao.copy()
    except (OSError, ValueError):
        return padrao.copy()
    for chave, valor in padrao.items():
        if chave not in dados:
            dados[chave] = valor.copy() if isinstance(valor, list) else valor
    for chave in ("recorde", "moedas"):
        try:
            dados[chave] = max(0, int(dados[chave]))
        except (ValueError, TypeError, OverflowError):
            dados[chave] = 0
    nomes_validos = {p["nome"] for p in PERSONAGENS}
    lista = dados.get("desbloqueados", [])
    dados["desbloqueados"] = (
        [n for n in lista if isinstance(n, str) and n in nomes_validos]
        if isinstance(lista, list)
        else []
    )
    if "CLASSICO" not in dados["desbloqueados"]:
        dados["desbloqueados"].append("CLASSICO")
    if (
        not isinstance(dados.get("selecionado"), str)
        or dados["selecionado"] not in dados["desbloqueados"]
    ):
        dados["selecionado"] = "CLASSICO"
    return dados


def salvar_dados(dados):
    try:
        ARQUIVO_DADOS.parent.mkdir(parents=True, exist_ok=True)
        temporario = ARQUIVO_DADOS.with_suffix(".tmp")
        temporario.write_text(json.dumps(dados, indent=4, ensure_ascii=False), encoding="utf-8")
        temporario.replace(ARQUIVO_DADOS)
    except OSError as erro:
        print("Não foi possível salvar o progresso:", erro)


def encaixe_imagem(tamanho):
    """Mesmo encaixe para o desenho do PNG e suas areas interativas."""
    largura, altura = tamanho
    fator = min(LARGURA / largura, ALTURA / altura)
    destino = (max(1, round(largura * fator)), max(1, round(altura * fator)))
    return pygame.Rect((LARGURA - destino[0]) // 2, (ALTURA - destino[1]) // 2, *destino)


def mapear_areas(tamanho, areas):
    destino = encaixe_imagem(tamanho)
    return {
        nome: pygame.Rect(
            destino.x + round(x * destino.w / tamanho[0]),
            destino.y + round(y * destino.h / tamanho[1]),
            round((x + w) * destino.w / tamanho[0]) - round(x * destino.w / tamanho[0]),
            round((y + h) * destino.h / tamanho[1]) - round(y * destino.h / tamanho[1]),
        )
        for nome, (x, y, w, h) in areas.items()
    }


def areas_menu_flappy():
    return mapear_areas(
        (1555, 1011),
        {"jogar": (538, 551, 482, 137), "loja": (559, 693, 438, 109), "sair": (597, 803, 361, 91)},
    )


def areas_loja_flappy():
    return mapear_areas(
        (1555, 1011),
        {
            "voltar": (235, 23, 126, 113),
            "anterior": (315, 333, 66, 109),
            "proximo": (1173, 329, 70, 112),
            "previa": (398, 158, 764, 414),
            "classico": (267, 589, 332, 324),
            "robo": (612, 589, 333, 324),
            "heroi": (958, 589, 334, 324),
            "estado_classico": (312, 818, 247, 68),
            "estado_robo": (658, 818, 246, 68),
            "estado_heroi": (1009, 818, 242, 68),
            "moedas": (1224, 42, 94, 60),
        },
    )


def areas_selecao_mapas():
    return mapear_areas(
        (1536, 1024),
        {
            "CLASSICO": (172, 216, 583, 544),
            "NOVA_YORK": (786, 216, 575, 544),
            "jogar": (574, 774, 390, 98),
            "voltar": (609, 893, 319, 81),
        },
    )


def desenhar_painel_mapas(tela, painel, mapa, mouse=(-1, -1)):
    """O PNG ja contem os dois mapas: nunca desenhar outras previas por cima."""
    tela.blit(painel, (0, 0))
    molduras = mapear_areas(
        (1536, 1024), {"CLASSICO": (176, 220, 577, 432), "NOVA_YORK": (792, 222, 565, 430)}
    )
    areas = areas_selecao_mapas()
    for nome, rect in molduras.items():
        if nome == mapa or areas[nome].collidepoint(mouse):
            cor = DOURADO if nome == mapa else (151, 235, 255)
            # Somente cantos superiores: a moldura inferior da arte passa atras do rotulo.
            for x, sinal in ((rect.left, 1), (rect.right - 1, -1)):
                pygame.draw.line(tela, cor, (x, rect.top), (x + sinal * 12, rect.top), 2)
                pygame.draw.line(tela, cor, (x, rect.top), (x, rect.top + 12), 2)
    for nome in ("jogar", "voltar"):
        if areas[nome].collidepoint(mouse):
            pygame.draw.rect(tela, (151, 235, 255), areas[nome], 2)


def carregar_paineis():
    """Carrega PNGs separados e preserva a proporção original (sem achatar)."""
    paineis = []
    for nome in ARQUIVOS_TELAS:
        caminho = PASTA_TELAS / nome
        if not caminho.is_file():
            print("Imagem opcional não encontrada:", caminho)
            paineis.append(None)
            continue
        try:
            imagem = pygame.image.load(str(caminho)).convert()
            destino = encaixe_imagem(imagem.get_size())
            imagem = pygame.transform.scale(imagem, destino.size)
            painel = pygame.Surface((LARGURA, ALTURA))
            painel.fill((9, 22, 48))
            painel.blit(imagem, destino)
            paineis.append(painel)
        except (pygame.error, OSError) as erro:
            print("Erro ao carregar", nome, ":", erro)
            paineis.append(None)
    return paineis


def areas_botoes_pausa():
    """Coordenadas da arte 1536x1024, com o mesmo encaixe dos paineis."""
    return mapear_areas(
        (1536, 1024),
        {
            "continuar": (420, 442, 696, 140),
            "reiniciar": (428, 608, 680, 130),
            "sair": (428, 762, 680, 130),
        },
    )


def areas_botoes_gameover_urbano():
    """Encaixa os botoes na mesma proporcao da arte 1672x940."""
    return mapear_areas(
        (1672, 940),
        {
            "reiniciar": (618, 453, 502, 92),
            "menu": (618, 575, 502, 90),
        },
    )


def areas_botoes_gameover_classico():
    """Botoes da arte 1672x940 com o mesmo encaixe do painel."""
    return mapear_areas(
        (1672, 940),
        {
            "reiniciar": (628, 530, 426, 77),
            "menu": (628, 622, 426, 77),
        },
    )


def jogar_flappy(tela, relogio):
    from games.achievements import obter_conquistas
    from games.achievements_ui import Notificacoes
    from games.records import Recorde

    conquistas = obter_conquistas()
    from games.session_stats import SessaoPartida

    sessao = SessaoPartida(conquistas, "flappy")
    notificacoes = Notificacoes(conquistas)
    dados = carregar_dados()
    audio = AudioArcade()
    recorde = Recorde()
    dt = 1 / FPS
    paineis = carregar_paineis()
    fundos = {
        "CLASSICO": carregar_fundo_classico(),
        "NOVA_YORK": carregar_fundo_mapa("mapa_nova_york.png"),
    }
    nomes = [p["nome"] for p in PERSONAGENS]
    personagem_atual = dados["selecionado"]
    indice_previa = nomes.index(personagem_atual) if personagem_atual in nomes else 0
    mapa_atual = "CLASSICO"
    estado = "INICIO"
    tempo = 0
    fonte = pygame.font.SysFont("consolas", 27, bold=True)
    fonte_media = pygame.font.SysFont("consolas", 22, bold=True)
    fonte_pequena = pygame.font.SysFont("consolas", 17, bold=True)
    fonte_grande = pygame.font.SysFont("consolas", 55, bold=True)

    areas_inicio, areas_loja, areas_mapas = (
        areas_menu_flappy(),
        areas_loja_flappy(),
        areas_selecao_mapas(),
    )
    jogar_rect, loja_rect, sair_rect = (areas_inicio[n] for n in ("jogar", "loja", "sair"))
    voltar_loja_rect, anterior_rect, proximo_rect = (
        areas_loja[n] for n in ("voltar", "anterior", "proximo")
    )
    cards = [areas_loja[n] for n in ("classico", "robo", "heroi")]
    mapa_classico_rect, mapa_ny_rect, mapa_jogar_rect, mapa_voltar_rect = (
        areas_mapas[n] for n in ("CLASSICO", "NOVA_YORK", "jogar", "voltar")
    )
    reiniciar_rect = pygame.Rect(340, 350, 320, 75)
    menu_rect = pygame.Rect(340, 440, 320, 75)
    botoes_pausa = areas_botoes_pausa()
    telas_gameover = {
        "CLASSICO": (paineis[7], areas_botoes_gameover_classico()),
        "NOVA_YORK": (paineis[6], areas_botoes_gameover_urbano()),
    }

    def texto(conteudo, x, y, font=fonte, cor=BRANCO, centro=True):
        img = font.render(str(conteudo), False, cor)
        pos = img.get_rect(center=(x, y)) if centro else (x, y)
        tela.blit(img, pos)

    def caixa(rect, cor=(17, 33, 64), borda=(75, 166, 227)):
        pygame.draw.rect(tela, (5, 11, 25), rect.move(5, 6), border_radius=9)
        pygame.draw.rect(tela, cor, rect, border_radius=9)
        pygame.draw.rect(tela, borda, rect, 3, border_radius=9)

    def botao(rect, legenda, ativo=True, destaque=False):
        mouse = pygame.mouse.get_pos()
        cor = (25, 138, 76) if destaque else (22, 91, 174)
        if not ativo:
            cor = (65, 73, 95)
        elif rect.collidepoint(mouse):
            cor = (42, 185, 112) if destaque else (40, 137, 230)
        caixa(rect, cor, (230, 240, 255))
        texto(legenda, rect.centerx, rect.centery, fonte_media)

    def desenhar_fundo_mapa(superficie, nome_mapa, instante):
        fundo = fundos[nome_mapa]
        if fundo is None:
            desenhar_cenario(superficie, nome_mapa, instante)
        else:
            superficie.blit(fundo, (0, 0))
        if nome_mapa == "NOVA_YORK":
            desenhar_ambiente_urbano(superficie, instante)
        elif fundo is not None:
            desenhar_ambiente_classico(superficie, instante)

    # Previas geradas somente como alternativa caso o PNG completo esteja ausente.
    superficie_previa = pygame.Surface((LARGURA, ALTURA)) if paineis[4] is None else None
    sombra_pausa = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    sombra_pausa.fill((0, 0, 0, 170))

    def desenhar_selecao_mapas():
        if paineis[4] is not None:
            desenhar_painel_mapas(tela, paineis[4], mapa_atual, pygame.mouse.get_pos())
            return
        else:
            tela.fill((11, 23, 48))
            texto("ESCOLHA SEU MAPA", 500, 88, fonte_grande, DOURADO)

        for nome_mapa, rect, titulo in (
            ("CLASSICO", mapa_classico_rect, "CEU CLASSICO"),
            ("NOVA_YORK", mapa_ny_rect, "NOVA YORK"),
        ):
            selecionado = mapa_atual == nome_mapa
            caixa(rect, (12, 23, 49), DOURADO if selecionado else (66, 113, 164))
            desenhar_fundo_mapa(superficie_previa, nome_mapa, tempo)
            previa = pygame.transform.scale(superficie_previa, (352, 205))
            tela.blit(previa, (rect.x + 12, rect.y + 12))
            texto(
                titulo,
                rect.centerx,
                rect.bottom - 29,
                fonte_media,
                DOURADO if selecionado else BRANCO,
            )
            if selecionado:
                pygame.draw.circle(tela, DOURADO, (rect.right - 28, rect.y + 28), 14)
                texto("OK", rect.right - 28, rect.y + 28, fonte_pequena, (20, 40, 60))
        if paineis[4] is None:
            botao(mapa_jogar_rect, "JOGAR", destaque=True)
            botao(mapa_voltar_rect, "VOLTAR")

    jogo = novo_jogo()

    def finalizar():
        sessao.finalizar(pontos=jogo["pontos"], moedas=jogo["pontos"], morte=jogo["morto"])
        if jogo["recompensa_recebida"]:
            return
        dados["moedas"] += jogo["pontos"]
        dados["recorde"] = max(dados["recorde"], jogo["pontos"])
        jogo["recompensa_recebida"] = True
        salvar_dados(dados)

    def fundo_personalizado(indice, fallback="CLASSICO"):
        painel = paineis[indice]
        if painel is not None:
            tela.blit(painel, (0, 0))
        else:
            desenhar_cenario(tela, fallback, tempo)

    def iniciar_partida():
        nonlocal jogo, estado
        sessao.finalizar(pontos=jogo["pontos"], moedas=jogo["pontos"], morte=jogo["morto"])
        if jogo["pontos"] > 0:
            finalizar()
        jogo = novo_jogo()
        recorde.iniciar(dados["recorde"])
        jogo["velocidade_y"] = IMPULSO
        estado = "JOGANDO"
        sessao.iniciar()
        conquistas.evento(
            "flappy_inicio", skin=personagem_atual, disponiveis=[p["nome"] for p in PERSONAGENS]
        )

    def clicar_loja(pos):
        nonlocal indice_previa, personagem_atual, estado
        if voltar_loja_rect.collidepoint(pos):
            estado = "INICIO"
            return
        if anterior_rect.collidepoint(pos):
            indice_previa = (indice_previa - 1) % len(nomes)
            return
        if proximo_rect.collidepoint(pos):
            indice_previa = (indice_previa + 1) % len(nomes)
            return
        for indice, card in enumerate(cards):
            if card.collidepoint(pos):
                indice_previa = indice
                personagem = PERSONAGENS[indice]
                nome, preco = personagem["nome"], personagem["preco"]
                if nome in dados["desbloqueados"]:
                    personagem_atual = nome
                elif dados["moedas"] >= preco:
                    dados["moedas"] -= preco
                    dados["desbloqueados"].append(nome)
                    personagem_atual = nome
                else:
                    return
                dados["selecionado"] = personagem_atual
                salvar_dados(dados)
                return
        # Clique na prévia grande seleciona ou compra o personagem em destaque.
        if areas_loja["previa"].collidepoint(pos):
            nome = nomes[indice_previa]
            preco = PERSONAGENS[indice_previa]["preco"]
            if nome in dados["desbloqueados"] or dados["moedas"] >= preco:
                if nome not in dados["desbloqueados"]:
                    dados["moedas"] -= preco
                    dados["desbloqueados"].append(nome)
                personagem_atual = nome
                dados["selecionado"] = nome
                salvar_dados(dados)

    while True:
        estado_antes = estado
        jogo_antes = jogo
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                sessao.finalizar(pontos=jogo["pontos"], moedas=jogo["pontos"], morte=jogo["morto"])
                if jogo["pontos"] > 0:
                    finalizar()
                salvar_dados(dados)
                return False
            if evento.type == pygame.WINDOWFOCUSLOST and estado == "JOGANDO":
                estado = "PAUSADO"
            if evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_m:
                    audio.alternar()
                    continue
                if estado == "MAPAS" and evento.key in (
                    pygame.K_LEFT,
                    pygame.K_RIGHT,
                    pygame.K_1,
                    pygame.K_2,
                ):
                    mapa_atual = (
                        "CLASSICO" if evento.key in (pygame.K_LEFT, pygame.K_1) else "NOVA_YORK"
                    )
                    audio.tocar("clique")
                    continue
                if estado == "MAPAS" and evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                    iniciar_partida()
                    continue
                if estado == "INICIO" and evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                    estado = "MAPAS"
                    continue
                if estado == "LOJA" and evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                    moedas_antes = dados["moedas"]
                    clicar_loja(areas_loja["previa"].center)
                    audio.tocar("compra" if dados["moedas"] < moedas_antes else "clique")
                    continue
                if evento.key == pygame.K_ESCAPE:
                    if estado == "INICIO":
                        salvar_dados(dados)
                        return True
                    elif estado == "LOJA" or estado == "MAPAS":
                        estado = "INICIO"
                    elif estado == "PAUSADO":
                        estado = "JOGANDO"
                    elif estado == "GAMEOVER":
                        estado = "INICIO"
                    else:
                        estado = "PAUSADO"
                elif evento.key == pygame.K_p:
                    if estado == "JOGANDO":
                        estado = "PAUSADO"
                    elif estado == "PAUSADO":
                        estado = "JOGANDO"
                elif evento.key == pygame.K_SPACE:
                    if estado == "JOGANDO":
                        jogo["velocidade_y"] = IMPULSO
                        audio.tocar("pulo")
                    elif estado == "PAUSADO":
                        estado = "JOGANDO"
                    elif estado == "GAMEOVER":
                        iniciar_partida()
                elif estado == "LOJA" and evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    indice_previa = (
                        indice_previa + (1 if evento.key == pygame.K_RIGHT else -1)
                    ) % len(nomes)
                    audio.tocar("clique")
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                pos = evento.pos
                if estado == "INICIO":
                    if jogar_rect.collidepoint(pos):
                        estado = "MAPAS"
                    elif loja_rect.collidepoint(pos):
                        indice_previa = (
                            nomes.index(personagem_atual) if personagem_atual in nomes else 0
                        )
                        estado = "LOJA"
                    elif sair_rect.collidepoint(pos):
                        salvar_dados(dados)
                        return True
                elif estado == "LOJA":
                    moedas_antes = dados["moedas"]
                    clicar_loja(pos)
                    audio.tocar("compra" if dados["moedas"] < moedas_antes else "clique")
                elif estado == "MAPAS":
                    if mapa_classico_rect.collidepoint(pos):
                        mapa_atual = "CLASSICO"
                        audio.tocar("clique")
                    elif mapa_ny_rect.collidepoint(pos):
                        mapa_atual = "NOVA_YORK"
                        audio.tocar("clique")
                    elif mapa_jogar_rect.collidepoint(pos):
                        iniciar_partida()
                    elif mapa_voltar_rect.collidepoint(pos):
                        estado = "INICIO"
                elif estado == "JOGANDO":
                    jogo["velocidade_y"] = IMPULSO
                    audio.tocar("pulo")
                elif estado == "PAUSADO":
                    if botoes_pausa["continuar"].collidepoint(pos):
                        estado = "JOGANDO"
                    elif botoes_pausa["reiniciar"].collidepoint(pos):
                        iniciar_partida()
                    elif botoes_pausa["sair"].collidepoint(pos):
                        finalizar()
                        estado = "INICIO"
                elif estado == "GAMEOVER":
                    painel_morte, botoes_morte = telas_gameover[mapa_atual]
                    tentar = (
                        botoes_morte["reiniciar"] if painel_morte is not None else reiniciar_rect
                    )
                    menu = botoes_morte["menu"] if painel_morte is not None else menu_rect
                    if tentar.collidepoint(pos):
                        iniciar_partida()
                    elif menu.collidepoint(pos):
                        estado = "INICIO"

        if estado != estado_antes:
            if estado == "JOGANDO":
                audio.tocar(
                    "continuar" if estado_antes == "PAUSADO" and jogo is jogo_antes else "inicio"
                )
            else:
                audio.tocar(
                    "pausa" if estado == "PAUSADO" else "voltar" if estado == "INICIO" else "clique"
                )
        if estado != "PAUSADO":
            tempo += dt * 60
        if estado == "JOGANDO":
            for evento_som in atualizar_flappy(jogo, dt):
                audio.tocar(evento_som)
            recorde.atualizar(jogo["pontos"], "GAMEOVER" if jogo["morto"] else estado, dt, audio)
            if jogo["morto"]:
                estado = "GAMEOVER"
                finalizar()

        if estado in ("INICIO", "LOJA", "MAPAS"):
            if estado == "INICIO":
                fundo_personalizado(0)
                if paineis[0] is None:
                    texto("FLAPPY BIRD", 500, 160, fonte_grande)
                    botao(jogar_rect, "JOGAR", destaque=True)
                    botao(loja_rect, "LOJA")
                    botao(sair_rect, "VOLTAR")
                else:
                    for rect in areas_inicio.values():
                        if rect.collidepoint(pygame.mouse.get_pos()):
                            pygame.draw.rect(tela, (151, 235, 255), rect, 2)
            elif estado == "LOJA":
                fundo_personalizado(indice_previa + 1)
                # Atualiza somente o campo numerico, preservando a moeda da arte.
                saldo = areas_loja["moedas"]
                pygame.draw.rect(tela, (10, 25, 47), saldo)
                img_saldo = fonte_media.render(str(dados["moedas"]), False, DOURADO)
                if img_saldo.get_width() > saldo.w - 4:
                    escala = (saldo.w - 4) / img_saldo.get_width()
                    img_saldo = pygame.transform.scale(
                        img_saldo, (saldo.w - 4, max(1, round(img_saldo.get_height() * escala)))
                    )
                tela.blit(img_saldo, img_saldo.get_rect(center=saldo.center))
                # A imagem contém estados de compra estáticos; estes rótulos são dinâmicos.
                for indice, card in enumerate(cards):
                    nome = nomes[indice]
                    preco = PERSONAGENS[indice]["preco"]
                    area = areas_loja["estado_" + ("classico", "robo", "heroi")[indice]]
                    caixa(
                        area,
                        (15, 39, 70),
                        (245, 199, 67) if indice == indice_previa else (74, 131, 185),
                    )
                    if nome == personagem_atual:
                        legenda, cor = "SELECIONADO", (96, 239, 146)
                    elif nome in dados["desbloqueados"]:
                        legenda, cor = "SELECIONAR", BRANCO
                    else:
                        legenda, cor = f"{preco} MOEDAS", DOURADO
                    texto(legenda, area.centerx, area.centery, fonte_pequena, cor)
                    if indice == indice_previa:
                        pygame.draw.rect(tela, DOURADO, card, 4, border_radius=8)
                if paineis[indice_previa + 1] is None:
                    texto("SELECIONAR PERSONAGEM", 500, 48, fonte)
                    desenhar_personagem(tela, nomes[indice_previa], 500, 245, tempo, 0, 4)
                    for i, card in enumerate(cards):
                        texto(nomes[i], card.centerx, 490, fonte_media)
                texto("CLIQUE NO CARTAO PARA COMPRAR OU SELECIONAR", 500, 602, fonte_pequena)
            else:
                desenhar_selecao_mapas()
        else:
            desenhar_fundo_mapa(tela, mapa_atual, tempo)
            for cano in jogo["canos"]:
                desenhar_cano(tela, cano["x"], cano["altura"], cano["abertura"], mapa_atual)
            desenhar_personagem(tela, personagem_atual, 250, jogo["y"], tempo, jogo["velocidade_y"])
            texto(f"PONTOS: {jogo['pontos']}", 25, 18, fonte, centro=False)
            texto(f"RECORDE: {dados['recorde']}", 25, 54, fonte_pequena, centro=False)
            texto(f"MOEDAS: {dados['moedas']}", 800, 20, fonte_pequena, DOURADO, centro=False)
            texto(f"NIVEL {min(5, 1 + jogo['pontos'] // 10)}", 500, 22, fonte_pequena, DOURADO)
            if estado in ("PAUSADO", "GAMEOVER"):
                tela.blit(sombra_pausa, (0, 0))
                if estado == "PAUSADO":
                    if paineis[5] is not None:
                        tela.blit(paineis[5], (0, 0))
                        for rect in botoes_pausa.values():
                            if rect.collidepoint(pygame.mouse.get_pos()):
                                pygame.draw.rect(tela, (151, 235, 255), rect, 2, border_radius=12)
                    else:
                        texto("PAUSADO", 500, 170, fonte_grande)
                        botao(botoes_pausa["continuar"], "CONTINUAR", destaque=True)
                        botao(botoes_pausa["reiniciar"], "REINICIAR")
                        botao(botoes_pausa["sair"], "SAIR")
                elif telas_gameover[mapa_atual][0] is not None:
                    painel_morte, botoes_morte = telas_gameover[mapa_atual]
                    tela.blit(painel_morte, (0, 0))
                    for rect in botoes_morte.values():
                        if rect.collidepoint(pygame.mouse.get_pos()):
                            pygame.draw.rect(tela, (151, 235, 255), rect, 2, border_radius=7)
                    # Resultados reais no espaco entre o titulo e os botoes.
                    resultado = f"PONTOS: {jogo['pontos']}   +{jogo['pontos']} MOEDAS   RECORDE: {dados['recorde']}"
                    img = fonte_pequena.render(resultado, False, BRANCO)
                    y_resultado = 330 if mapa_atual == "CLASSICO" else 280
                    area = img.get_rect(center=(500, y_resultado)).inflate(24, 12)
                    pygame.draw.rect(tela, (5, 11, 25), area, border_radius=6)
                    tela.blit(img, img.get_rect(center=area.center))
                    if mapa_atual == "CLASSICO":
                        # Troca os dados ficticios da arte pelos resultados reais.
                        pygame.draw.rect(tela, (12, 27, 52), (18, 53, 155, 62))
                        for i, legenda in enumerate(
                            (
                                f"PONTOS: {jogo['pontos']}",
                                f"RECORDE: {dados['recorde']}",
                                f"MOEDAS: {dados['moedas']}",
                            )
                        ):
                            texto(legenda, 25, 57 + i * 18, fonte_pequena, centro=False)
                else:
                    texto("GAME OVER", 500, 165, fonte_grande, (255, 92, 100))
                    texto(f"PONTOS: {jogo['pontos']}", 500, 250, fonte)
                    texto(f"+{jogo['pontos']} MOEDAS", 500, 300, fonte, DOURADO)
                    botao(reiniciar_rect, "REINICIAR", destaque=True)
                    botao(menu_rect, "MENU DO FLAPPY")

        conquistas.evento("flappy", pontos=jogo["pontos"])
        recorde.desenhar(tela, estado)
        notificacoes.atualizar(dt, audio.ativo)
        notificacoes.desenhar(tela)
        texto(audio.legenda, 920, 630, fonte_pequena)
        pygame.display.flip()
        dt = min(max(relogio.tick(FPS) / 1000.0, 0.0), 0.1)
