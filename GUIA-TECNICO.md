# Engenharia Arcade

**Projeto acadêmico | Programação para Engenharia Mecânica | Universidade Federal de Sergipe (UFS)**

O **Engenharia Arcade** é uma coletânea de jogos desenvolvida em **Python com Pygame**, reunindo mecânicas clássicas de arcade, recursos visuais em pixel art e desafios inspirados no universo da Engenharia Mecânica. O projeto inclui três minijogos, sistema de conquistas, estatísticas e armazenamento local do progresso.

![Menu principal do Engenharia Arcade](assets/menu/menu_principal_v3.png)

## Jogos e funcionalidades

### Snake — Neon Circuit

Controle a cobra, colete alimentos e evite colisões com paredes, obstáculos e o próprio corpo. O jogo apresenta três fases com objetivos acumulados de **10, 25 e 45 pontos**, dificuldade crescente, movimento interpolado e nove skins.

**Controles:** setas ou `WASD` para mover; `Esc`, `P` ou espaço para pausar. A tecla `F3` exibe o indicador de FPS.

### Flappy Bird

Atravesse as aberturas entre os canos para acumular pontos e superar recordes. Há **dois mapas**, moedas e uma loja de personagens. A dificuldade aumenta progressivamente durante a partida.

**Controles:** espaço ou clique para voar; `Esc` ou `P` para pausar. Na seleção de mapas, use o mouse ou as setas e `Enter`.

### City Escape

City Escape oferece **dois tipos principais de jogo**, selecionados em seu menu:

| Tipo de jogo | Objetivo e funcionamento |
| --- | --- |
| **Corrida** | Sobreviver em uma pista com deslocamento automático e dificuldade progressiva. O jogador enfrenta obstáculos, inimigos terrestres, aeronaves e chefes. |
| **Campanha — 10 Períodos** | Explorar dez fases com temática de Engenharia Mecânica, resolver puzzles e liberar as saídas até concluir o décimo período. |

**Na Corrida**, o personagem elimina inimigos ao aterrissar sobre eles. As aeronaves podem ser evitadas permanecendo no chão. Use espaço, `W` ou seta para cima para pular.

**Na Campanha**, o movimento é livre nos dois sentidos. Cada período possui **30 moedas e três engrenagens**, mecanismos interativos e checkpoints. Os itens reaparecem ao entrar ou reiniciar a fase, inclusive pelo checkpoint, enquanto o histórico de coleção permanece salvo. As fases começam com uma contagem regressiva **3 → 2 → 1**. O décimo período termina com um chefe de três etapas e a conquista **Formado**.

**Controles da Campanha:** setas ou `A`/`D` para mover; `Shift` para correr; espaço, `W` ou seta para cima para pular; `E` para interagir; `R` para retomar o checkpoint. No terminal, esquerda/direita selecionam o slot, cima/baixo alteram o comando, `Tab` ajusta a espera e `Enter` executa o programa. Use `Esc` ou `P` para pausar.

A aventura arcade anterior permanece disponível pelo mapa da campanha.

### Recursos compartilhados

- **30 conquistas**, consulta de estatísticas e notificações de novo recorde.
- Recordes, preferências e desbloqueios salvos localmente.
- Recursos gráficos em pixel art e efeitos sonoros.
- Menus de seleção, pausa, reinício e retorno.
- Funcionamento local, sem serviços online durante a partida.

## Tecnologias

- **Python 3.12** — linguagem utilizada no desenvolvimento e ambiente validado.
- **Pygame 2.6.1** — interface, eventos, renderização e áudio.
- **unittest** — testes automatizados.
- **Ruff** — análise estática e verificação de formatação.
- **PyInstaller** — geração do executável para Windows.

Para executar o jogo, basta instalar as dependências de requirements.txt. Ruff e PyInstaller são ferramentas de desenvolvimento; unittest integra a biblioteca padrão do Python.

## Instalação e execução

### Requisitos

- Python 3.12 instalado.
- Ambiente com suporte a interface gráfica e áudio.
- Dependências especificadas em `requirements.txt`.

O ambiente validado é **Windows com Python 3.12 e Pygame 2.6.1**.

### Windows (PowerShell)

Clone o repositório e entre na pasta:

```powershell
git clone https://github.com/diego08av/engenharia-arcade.git
cd engenharia-arcade
```

Crie o ambiente virtual, instale as dependências e execute:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Não é necessário ativar o ambiente virtual nem modificar a política de execução do PowerShell.

**Instalação por ZIP:** extraia o arquivo, abra um terminal na pasta `EngenhariaArcade` e execute os comandos a partir da criação do ambiente virtual.

### Linux e macOS

Em um ambiente com Python 3.12 e suporte gráfico/áudio:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

> Os comandos acima são uma orientação de instalação. A interface e o áudio não foram validados nesses sistemas nesta revisão.

## Navegação e configurações

| Tela ou recurso | Controles |
| --- | --- |
| Menu principal | Mouse; `1` Flappy Bird, `2` Snake, `3` City Escape |
| Conquistas, estatísticas e créditos | `A`, `S` e `C` no menu; `Esc` para voltar |
| Lista de conquistas | Setas, roda do mouse, `PageUp`/`PageDown`, `Home`/`End` ou barra de rolagem |
| Áudio | `M` para ativar ou desativar |

Os controles e objetivos de cada minijogo estão reunidos na seção **Jogos e funcionalidades**.

## Estrutura do projeto

```text
EngenhariaArcade/
├── assets/                  # Imagens, sons e outros recursos gráficos
├── games/                   # Implementação dos jogos e sistemas compartilhados
├── tests/                   # Testes automatizados
├── main.py                  # Inicialização, menu e navegação
├── requirements.txt         # Dependências para executar o jogo
├── requirements-dev.txt     # Ferramentas de desenvolvimento
├── pyproject.toml           # Configuração de ferramentas de qualidade
├── build_release.py         # Rotina de compilação e verificação
├── build.ps1                # Atalho de compilação no Windows
├── EngenhariaArcade.spec    # Configuração do PyInstaller
├── .gitignore               # Arquivos excluídos do versionamento
└── README.md                # Documentação do projeto
```

### Organização do código

Os jogos são implementados em módulos específicos dentro de `games/`:

- **Snake:** `snake.py`, `snake_visual.py` e `snake_skins.py`.
- **Flappy Bird:** `flappy.py` e `flappy_model.py`.
- **City Escape:** `city_escape.py`, `city_model.py`, `city_visual.py` e módulos `campaign*`.

A aplicação também utiliza serviços compartilhados para áudio, conquistas, estatísticas e notificações. A lógica de simulação emprega delta time ou passos fixos, conforme o modo, e o sistema gráfico reutiliza imagens e escalas em cache.

## Progresso e dados locais

O progresso é armazenado localmente. Os locais utilizados incluem:

- **Execução pelo código-fonte:** pasta `dados/` na raiz do projeto para os dados dos minijogos.
- **Conquistas e estatísticas no Windows:** `%LOCALAPPDATA%\EngenhariaArcade\dados\conquistas.json`.
- **Versão executável no Windows:** `%LOCALAPPDATA%\EngenhariaArcade\dados\`.

Dados pessoais de execução, ambientes virtuais, caches e arquivos de compilação não fazem parte do código-fonte versionado.

## Executável para Windows

A versão compilada permite executar o jogo sem instalar Python ou configurar dependências separadamente. Quando disponibilizada, basta abrir `EngenhariaArcade.exe`.

Para gerar o executável a partir do código-fonte no Windows, instale as ferramentas de desenvolvimento e execute a rotina de build:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe build_release.py
```

Também é possível utilizar `.\build.ps1` no PowerShell. A rotina executa testes, gera um manifesto SHA-256, compila com PyInstaller e verifica o executável. Os artefatos são criados em `dist/`.

O executável não está incluído no repositório de código-fonte e pode ser distribuído separadamente.

## Testes e qualidade do código

Para instalar as ferramentas de desenvolvimento:

```powershell
python -m pip install -r requirements-dev.txt
```

Para executar os testes e as verificações:

```powershell
python -m unittest discover -s tests -v
python -m ruff check games main.py build_release.py
python -m ruff format --check games main.py build_release.py
```

Os testes abrangem aspectos como colisões, movimentação, puzzles, navegação, áudio, recursos, conquistas e salvamento. Eles complementam, mas não substituem, a verificação manual da experiência de jogo.

## Contexto acadêmico e equipe

| Informação | Identificação |
| --- | --- |
| Instituição | Universidade Federal de Sergipe (UFS) |
| Curso | Engenharia Mecânica |
| Disciplina | Programação para Engenharia Mecânica |
| Professor | Prof. Dr. Wilson Luciano de Souza |

**Desenvolvedores:**

- Diego Araujo Vasconcelos
- Luan Felipe Santos Andrade
- Mariah Sampaio Moraes
## Licenças e atribuições

O projeto não apresenta uma licença geral identificada no pacote analisado. Portanto, sua disponibilidade pública não deve ser interpretada como concessão automática de permissão para reutilização, modificação ou redistribuição.

Alguns recursos visuais foram produzidos com ferramentas de geração de imagens e referências utilizadas durante o desenvolvimento. Os efeitos sonoros locais utilizam síntese de tons. Referências a personagens, marcas e obras de terceiros permanecem vinculadas aos respectivos titulares; não há declaração de afiliação oficial.

As dependências e ferramentas utilizadas possuem licenças próprias, independentes da licença do projeto.
