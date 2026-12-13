# Engenharia Arcade
### Um menu. Três jogos. Uma jornada até a formatura.

Uma coletânea em **Python e Pygame** que combina partidas rápidas, pixel art e uma campanha inspirada nos dez períodos de Engenharia Mecânica. Há recordes para superar, conquistas para desbloquear e progresso salvo no computador.

![Menu principal do Engenharia Arcade](assets/menu/menu_principal_v3.png)

## Por onde começar?

| Quer jogar… | Escolha | Desafio |
| --- | --- | --- |
| Uma partida de reflexo | Snake — Neon Circuit | Crescer sem bater, avançando por três fases |
| Uma tentativa rápida de recorde | Minijogo de voo | Atravessar obstáculos e continuar no ar |
| Uma corrida de sobrevivência | City Escape — Corrida | Pular obstáculos, enfrentar inimigos e chegar mais longe |
| Uma aventura com progressão | City Escape — Campanha | Explorar dez períodos, resolver mecanismos e alcançar a formatura |

## City Escape: sobreviver ou explorar?

![City Escape durante uma corrida na cidade](docs/images/city-corrida.png)
*Corrida: deslocamento automático, obstáculos e inimigos. O tempo de reação faz diferença.*

Na **Corrida**, o cenário avança e a dificuldade aumenta. Pule para evitar obstáculos ou aterrissar sobre inimigos; observe também as ameaças aéreas.

Na **Campanha**, você controla a exploração nos dois sentidos. Cada período possui moedas, engrenagens, mecanismos e checkpoints. O décimo período termina com um chefe de três etapas e a conquista **Formado**.

![Primeiro período da campanha de City Escape](docs/images/periodo-01.png)
*Campanha: exploração, itens e mecanismos em fases com objetivos próprios. Capturas de versões do projeto; detalhes visuais podem variar.*

### Um primeiro desafio

Abra **City Escape → Campanha**, explore o primeiro período e procure as engrenagens. Use **E** perto dos mecanismos e observe como eles abrem o caminho. Se precisar tentar novamente, **R** retoma o checkpoint. Depois, volte ao menu para consultar as conquistas.

## Snake: de dez a quarenta e cinco

Comece coletando alimentos e evite paredes, obstáculos e o próprio corpo. Os objetivos acumulados das três fases são **10, 25 e 45 pontos**. O jogo inclui nove skins e movimento interpolado.

A coletânea reúne **30 conquistas**, estatísticas, recordes e preferências salvos localmente. As partidas funcionam sem serviços online.

## Controles essenciais

| Jogo ou tela | Controles |
| --- | --- |
| Menu | Mouse; A para conquistas, S para estatísticas, C para créditos |
| Snake | Setas ou WASD; Esc, P ou espaço para pausar |
| Minijogo de voo | Espaço ou clique para voar; Esc ou P para pausar |
| City — Corrida | Espaço, W ou seta para cima para pular |
| City — Campanha | A/D ou setas; Shift para correr; espaço para pular; E para interagir; R para checkpoint |
| Áudio | M para ativar ou desativar |

## Jogar no Windows

Requer **Python 3.12** e suporte gráfico e de áudio:

```powershell
git clone https://github.com/diego08av/engenharia-arcade.git
cd engenharia-arcade
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

O projeto utiliza **Pygame 2.6.1**. O executável Windows pode ser distribuído separadamente; ele não acompanha o código-fonte.

## Como o projeto se organiza

`main.py` cuida da inicialização e do menu; `games/` reúne os jogos e os sistemas compartilhados; `assets/` contém imagens e sons.

O [guia técnico](GUIA-TECNICO.md) detalha os modos, controles completos, salvamento, instalação em outros sistemas, testes e geração do executável.

## Uma criação em equipe

Projeto da disciplina **Programação para Engenharia Mecânica**, da **Universidade Federal de Sergipe (UFS)**, com orientação do **Prof. Dr. Wilson Luciano de Souza**.

**Desenvolvedores:** Diego Araujo Vasconcelos · Luan Felipe Santos Andrade · Mariah Sampaio Moraes.

Consulte as atribuições e condições dos recursos no [guia técnico](GUIA-TECNICO.md#licenças-e-atribuições). O projeto não declara uma licença geral de reutilização.
