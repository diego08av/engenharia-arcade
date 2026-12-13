# Engenharia Arcade
### Um menu. Três jogos. Uma jornada até a formatura.

Uma coletânea em **Python e Pygame** que combina partidas rápidas, pixel art e uma campanha inspirada nos dez períodos de Engenharia Mecânica. Há recordes para superar, conquistas para desbloquear e progresso salvo no computador.

![Menu principal do Engenharia Arcade](assets/menu/menu_principal_v3.png)

<details>
<summary>Navegar pelo README</summary>

- [Por onde começar?](#por-onde-começar)
- [City Escape: sobreviver ou explorar?](#city-escape-sobreviver-ou-explorar)
- [Snake: de dez a quarenta e cinco](#snake-de-dez-a-quarenta-e-cinco)
- [Controles essenciais](#controles-essenciais)
- [Uma coletânea com dois ritmos](#uma-coletânea-com-dois-ritmos)
- [Conheça os desafios em detalhe](#conheça-os-desafios-em-detalhe)
- [Um roteiro para a primeira visita](#um-roteiro-para-a-primeira-visita)
- [Controles de mecanismos da campanha](#controles-de-mecanismos-da-campanha)
- [O que fica salvo](#o-que-fica-salvo)
- [Arquitetura da coletânea](#arquitetura-da-coletânea)
- [Desenvolver e gerar o executável](#desenvolver-e-gerar-o-executável)
- [Dúvidas frequentes](#dúvidas-frequentes)
- [Jogar no Windows](#jogar-no-windows)
- [Como o projeto se organiza](#como-o-projeto-se-organiza)
- [Uma criação em equipe](#uma-criação-em-equipe)

</details>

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

## Uma coletânea com dois ritmos

Você pode abrir o jogo para uma tentativa rápida de recorde ou dedicar mais tempo à campanha. O menu mantém os jogos no mesmo lugar, enquanto os sistemas de conquistas, estatísticas e progresso conectam a experiência.

```mermaid
flowchart TD
    A["Menu principal"] --> B["Snake"]
    A --> C["Minijogo de voo"]
    A --> D["City Escape"]
    D --> E["Corrida"]
    D --> F["Campanha: 10 períodos"]
    B --> G["Recordes e conquistas"]
    C --> G
    E --> G
    F --> G
```

## Conheça os desafios em detalhe

### Snake — Neon Circuit

O objetivo começa simples: coletar alimentos e continuar vivo. O crescimento aumenta a dificuldade de manobra, e as fases acrescentam desafios.

| Fase | Objetivo acumulado |
| --- | --- |
| Primeira | 10 pontos |
| Segunda | 25 pontos |
| Terceira | 45 pontos |

As metas são **acumuladas**: a segunda etapa mira 25 pontos no total. O movimento interpolado suaviza a apresentação entre as células, mantendo as regras de deslocamento do jogo.

**Experimente:** faça uma partida priorizando espaço livre em vez de buscar o alimento pelo menor caminho. Depois, consulte seu resultado e teste outra skin.

### Minijogo de voo

O ritmo é de tentativas curtas: use espaço ou clique para manter o personagem no ar e atravessar as aberturas. Há dois mapas, moedas e uma loja de personagens. A dificuldade cresce durante a partida.

O desafio é manter uma cadência de ações e corrigir a altura sem perder a próxima abertura de vista. Pausar e recomeçar permitem retomar a tentativa.

### City Escape — Corrida

O personagem enfrenta uma pista em movimento, com obstáculos, inimigos terrestres, ameaças aéreas e chefes. Saltar serve tanto para atravessar obstáculos quanto para atingir inimigos ao aterrissar sobre eles.

**Experimente:** observe uma ameaça antes de saltar. Alguns perigos exigem permanecer no chão; pular o tempo todo não resolve todos os encontros.

### City Escape — Campanha

A campanha troca a corrida contínua pela exploração. Você pode avançar e recuar, buscar itens, operar mecanismos e utilizar checkpoints.

| Elemento | Papel na campanha |
| --- | --- |
| Dez períodos | Sequência de fases com temática de Engenharia Mecânica |
| 30 moedas por período | Colecionáveis distribuídos pelo cenário |
| Três engrenagens por período | Objetivos de exploração |
| Mecanismos e puzzles | Interações necessárias ao avanço |
| Checkpoints | Pontos de retomada |
| Chefe final | Encontro de três etapas no décimo período |
| Conquista Formado | Marco de conclusão da jornada |

Ao entrar ou reiniciar uma fase, inclusive pelo checkpoint, os itens do cenário reaparecem; o histórico de coleção permanece salvo. Isso distingue o estado da tentativa atual do progresso já registrado.

## Um roteiro para a primeira visita

1. Abra o menu e reconheça os atalhos de jogos, conquistas e estatísticas.
2. Faça uma partida de Snake para conhecer os controles e o ritmo.
3. Volte ao menu e abra City Escape.
4. Experimente a Corrida para entender os saltos e os inimigos.
5. Entre na Campanha e explore o primeiro período.
6. Use um mecanismo, encontre um checkpoint e consulte os itens.
7. Retorne às conquistas e às estatísticas para acompanhar os registros.

Não é necessário concluir um jogo para conhecer os demais.

## Controles de mecanismos da campanha

Além do movimento e da interação com **E**, alguns trechos utilizam um terminal:

| Ação no terminal | Tecla |
| --- | --- |
| Selecionar o slot | Esquerda / direita |
| Alterar o comando | Cima / baixo |
| Ajustar a espera | Tab |
| Executar o programa | Enter |

Se não souber como avançar, observe o mecanismo, o caminho e a sequência de comandos. O [guia técnico](GUIA-TECNICO.md) reúne os controles completos.

## O que fica salvo

Recordes, desbloqueios, conquistas e preferências são locais. Não há conta online para transferir automaticamente o progresso entre computadores.

| Contexto | Local utilizado |
| --- | --- |
| Dados dos minijogos pelo código-fonte | `dados/` na pasta do projeto |
| Conquistas e estatísticas no Windows | `%LOCALAPPDATA%\EngenhariaArcade\dados\conquistas.json` |
| Distribuição executável Windows | `%LOCALAPPDATA%\EngenhariaArcade\dados\` |

Antes de trocar de computador ou remover uma instalação, considere preservar os dados locais que deseja manter.

## Arquitetura da coletânea

```text
main.py
├─ Menu e navegação
├─ Snake
├─ Minijogo de voo
└─ City Escape
   ├─ Corrida
   └─ Campanha

Sistemas compartilhados
├─ Áudio
├─ Conquistas
├─ Estatísticas
├─ Recordes
└─ Persistência local
```

Os módulos em `games/` separam regras, apresentação e recursos de cada experiência. A campanha possui módulos específicos de fases, puzzles e progresso. O conjunto também inclui testes e ferramentas para gerar a distribuição Windows.

## Desenvolver e gerar o executável

Instale as ferramentas de desenvolvimento no ambiente virtual:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m ruff check games main.py build_release.py
.\.venv\Scripts\python.exe -m ruff format --check games main.py build_release.py
```

Para preparar a distribuição Windows:

```powershell
.\.venv\Scripts\python.exe build_release.py
```

A rotina utiliza PyInstaller e produz os artefatos em `dist/`. Veja requisitos e detalhes no [guia técnico](GUIA-TECNICO.md).

## Dúvidas frequentes

**Preciso de internet para jogar?**  
As partidas e o progresso funcionam localmente.

**Posso jogar sem instalar Python?**  
Uma distribuição executável Windows, quando fornecida, permite isso. O repositório contém o código-fonte.

**O jogo não abre ao clicar no arquivo.**  
Execute pelo terminal com o Python do ambiente virtual para ver a mensagem de erro e confira as dependências.

**Funciona em Linux ou macOS?**  
O guia inclui orientações, mas o ambiente documentado como validado é Windows com Python 3.12 e Pygame 2.6.1.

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
