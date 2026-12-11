import os
import sys

if "--self-test" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
from pathlib import Path

import pygame

from games.achievements import DEFINICOES, obter_conquistas
from games.achievements_ui import Notificacoes, TelaConquistas
from games.audio import AudioArcade
from games.city_escape import jogar_city_escape
from games.creditos import TelaCreditos
from games.flappy import jogar_flappy
from games.progress import migrar_legados
from games.snake import jogar_snake
from games.snake_visual import FontePixel
from games.statistics_ui import TelaEstatisticas

if "--self-test" not in sys.argv:
    migrar_legados()

pygame.init()

LARGURA, ALTURA = 1000, 650
FPS = 60

tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Engenharia Arcade - Pixel Edition")
relogio = pygame.time.Clock()

# No executavel PyInstaller, os recursos incluidos ficam em _MEIPASS.
# No desenvolvimento, ficam ao lado de main.py.
if getattr(sys, "frozen", False):
    PASTA_PROJETO = Path(sys._MEIPASS)
else:
    PASTA_PROJETO = Path(__file__).resolve().parent

icone_janela = pygame.image.load(str(PASTA_PROJETO / "assets/icons/engenharia_arcade.png"))
pygame.display.set_icon(pygame.transform.scale(icone_janela, (64, 64)))

CAMINHO_IMAGEM = PASTA_PROJETO / "assets" / "menu" / "menu_principal_v3.png"

if not CAMINHO_IMAGEM.is_file():
    raise FileNotFoundError(f"Imagem do menu não encontrada: {CAMINHO_IMAGEM}")

imagem_original = pygame.image.load(str(CAMINHO_IMAGEM)).convert()
fundo_menu = pygame.transform.scale(imagem_original, (LARGURA, ALTURA))
CREDITOS_RECT = pygame.Rect(647, 549, 205, 51)
CONQUISTAS_RECT = pygame.Rect(152, 549, 207, 51)
ESTATISTICAS_RECT = pygame.Rect(408, 549, 207, 51)
fonte_creditos = FontePixel()
recordes_menu = (0, 0, 0)

jogos = [
    {
        "nome": "FLAPPY BIRD",
        "rect": pygame.Rect(166, 189, 214, 325),
        "funcao": jogar_flappy,
        "tecla": pygame.K_1,
        "cor": (255, 200, 60),
    },
    {
        "nome": "SNAKE",
        "rect": pygame.Rect(391, 189, 220, 325),
        "funcao": jogar_snake,
        "tecla": pygame.K_2,
        "cor": (75, 255, 145),
    },
    {
        "nome": "CITY ESCAPE",
        "rect": pygame.Rect(624, 189, 220, 325),
        "funcao": jogar_city_escape,
        "tecla": pygame.K_3,
        "cor": (255, 100, 185),
    },
]


def atualizar_resumo_menu():
    global recordes_menu
    from games import city_model, flappy, snake

    recordes_menu = tuple(m.carregar_dados().get("recorde", 0) for m in (flappy, snake, city_model))


def desenhar_menu(audio=None):
    tela.blit(fundo_menu, (0, 0))
    mouse = pygame.mouse.get_pos()
    som = audio.legenda if audio is not None else "M: SOM"
    label = fonte_creditos.render(
        f"{som} // CONQUISTAS {obter_conquistas().quantidade}/{len(DEFINICOES)} // 1-3: JOGAR // S: ESTATISTICAS",
        1,
        (175, 220, 246),
    )
    tela.blit(label, label.get_rect(center=(500, 157)))
    for rect in (CREDITOS_RECT, CONQUISTAS_RECT, ESTATISTICAS_RECT):
        if rect.collidepoint(mouse):
            pygame.draw.rect(tela, (158, 232, 255), rect, 2)
    for i, jogo in enumerate(jogos):
        rect = jogo["rect"]
        img = fonte_creditos.render(f"RECORDE {recordes_menu[i]}", 1, (210, 236, 255))
        tela.blit(img, img.get_rect(center=(rect.centerx, 492)))
        if rect.collidepoint(mouse):
            cor = jogo["cor"]
            pygame.draw.rect(tela, cor, rect, 2)


def transicao_entrada():
    camada = pygame.Surface((LARGURA, ALTURA))
    camada.fill((5, 8, 20))
    for alpha in range(0, 256, 32):
        desenhar_menu()
        camada.set_alpha(alpha)
        tela.blit(camada, (0, 0))
        pygame.display.flip()
        relogio.tick(FPS)


def main():
    global tela
    if not pygame.get_init():
        pygame.init()
    tela = pygame.display.get_surface() or pygame.display.set_mode((LARGURA, ALTURA))
    executando = True
    estado = "MENU"
    creditos = TelaCreditos((LARGURA, ALTURA))
    audio = AudioArcade()
    conquistas = obter_conquistas()
    pagina_conquistas = TelaConquistas(conquistas)
    estatisticas = TelaEstatisticas(conquistas)
    atualizar_resumo_menu()
    notificacoes = Notificacoes(conquistas)
    segredo = (pygame.K_e, pygame.K_n, pygame.K_g, pygame.K_8, pygame.K_8)
    indice_segredo = 0
    dt = 0.0
    while executando:
        jogo_escolhido = None

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                executando = False
            elif evento.type == pygame.KEYDOWN and evento.key == pygame.K_m:
                audio.alternar()
            elif estado == "CONQUISTAS":
                if pagina_conquistas.evento(evento) == "voltar":
                    estado = "MENU"
                    audio.tocar("voltar")
            elif estado == "ESTATISTICAS":
                if estatisticas.evento(evento) == "voltar":
                    estado = "MENU"
                    audio.tocar("voltar")
            elif estado == "CREDITOS":
                if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
                    estado = "MENU"
                    audio.tocar("voltar")
            elif evento.type == pygame.KEYDOWN:
                if evento.key == segredo[indice_segredo]:
                    indice_segredo += 1
                    if indice_segredo == len(segredo):
                        conquistas.evento("chosen")
                        indice_segredo = 0
                else:
                    indice_segredo = 1 if evento.key == segredo[0] else 0
                if evento.key == pygame.K_a:
                    estado = "CONQUISTAS"
                    jogo_escolhido = None
                    audio.tocar("clique")
                elif evento.key == pygame.K_s:
                    estado = "ESTATISTICAS"
                    jogo_escolhido = None
                    estatisticas.atualizar_dados()
                    audio.tocar("clique")
                elif evento.key == pygame.K_ESCAPE:
                    executando = False
                elif evento.key == pygame.K_c:
                    estado = "CREDITOS"
                    jogo_escolhido = None
                    creditos.reiniciar()
                    conquistas.evento("creditos")
                    audio.tocar("clique")
                else:
                    for jogo in jogos:
                        if evento.key == jogo["tecla"]:
                            jogo_escolhido = jogo
                            break
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if ESTATISTICAS_RECT.collidepoint(evento.pos):
                    estado = "ESTATISTICAS"
                    jogo_escolhido = None
                    estatisticas.atualizar_dados()
                    audio.tocar("clique")
                    continue
                if CONQUISTAS_RECT.collidepoint(evento.pos):
                    estado = "CONQUISTAS"
                    jogo_escolhido = None
                    audio.tocar("clique")
                    continue
                if CREDITOS_RECT.collidepoint(evento.pos):
                    estado = "CREDITOS"
                    jogo_escolhido = None
                    creditos.reiniciar()
                    conquistas.evento("creditos")
                    audio.tocar("clique")
                    continue
                for jogo in jogos:
                    if jogo["rect"].collidepoint(evento.pos):
                        jogo_escolhido = jogo
                        break

        if not executando:
            break

        if jogo_escolhido is not None:
            audio.tocar("inicio")
            transicao_entrada()
            executando = jogo_escolhido["funcao"](tela, relogio)
            if not executando:
                break
            pygame.event.clear()
            audio.recarregar()
            audio.tocar("voltar")
            atualizar_resumo_menu()
            dt = 0.0
            continue

        if estado == "CONQUISTAS":
            pagina_conquistas.atualizar(dt)
            pagina_conquistas.desenhar(tela)
        elif estado == "ESTATISTICAS":
            estatisticas.desenhar(tela)
        elif estado == "CREDITOS":
            creditos.atualizar(dt)
            creditos.desenhar(tela)
        else:
            desenhar_menu(audio)
        notificacoes.atualizar(dt, audio.ativo)
        notificacoes.desenhar(tela)
        pygame.display.flip()
        dt = relogio.tick(FPS) / 1000.0

    pygame.quit()


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        from games.distribution import autoteste

        raise SystemExit(autoteste())
    main()
