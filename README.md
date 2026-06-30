# Image Descriptor — Ollama

Aplicação desktop que captura uma imagem (de um arquivo ou de uma câmera ao
vivo) e usa um modelo de visão local via [Ollama](https://ollama.com) para
descrevê-la.

## Como rodar

```bash
pip install pillow opencv-python requests
ollama serve              # em outro terminal
python main.py
```

## Estrutura do projeto

```
image_descriptor/
├── main.py                        # ponto de entrada
├── config.py                      # constantes de configuração (Ollama, UI)
├── theme.py                       # paleta de cores e tipografia
│
├── core/                          # camada de domínio — sem dependência de Tkinter
│   ├── camera.py                  # Camera: wrapper OOP sobre cv2.VideoCapture
│   ├── image_utils.py             # ImageConverter: conversões de imagem stateless
│   └── ollama_client.py           # OllamaClient: contrato HTTP com o Ollama
│
└── ui/                            # camada de interface
    ├── app.py                     # ImageDescriptorApp: orquestra tudo
    ├── spinner.py                 # Spinner: animação de status via Tk after()
    └── widgets/
        ├── title_bar.py           # TitleBar
        ├── preview_panel.py       # PreviewPanel: imagem ou feed de câmera
        ├── description_panel.py   # DescriptionPanel: texto + status
        └── control_bar.py         # ControlBar: botões de ação
```

## Princípios de organização

**Separação por responsabilidade.** `core/` contém lógica pura — câmera,
conversão de imagem e cliente HTTP — testável sem precisar abrir uma janela.
`ui/` contém apenas apresentação e orquestração de eventos.

**Cada widget é uma classe independente.** `TitleBar`, `PreviewPanel`,
`DescriptionPanel` e `ControlBar` não se conhecem entre si; `ImageDescriptorApp`
é o único ponto que os conecta, recebendo callbacks e repassando estado.

**Exceções de domínio em vez de detalhes de implementação.**
`OllamaClient` nunca deixa uma `requests.exceptions.ConnectionError` vazar —
ela é traduzida para `OllamaConnectionError`, com uma mensagem já pronta
para exibição.

**Threading isolado.** Apenas `ImageDescriptorApp._run_inference` roda fora
da thread principal, e ela nunca toca em widgets diretamente — todas as
atualizações de UI passam por `self.after(0, ...)`, evitando condições de
corrida com o Tkinter.

# Image Descriptor — Ollama

Aplicação desktop que captura uma imagem (da câmera, automaticamente, ou de
um arquivo) e usa um modelo de visão local via [Ollama](https://ollama.com)
para descrevê-la.

## Como rodar

```bash
pip install pillow opencv-python requests
ollama serve              # em outro terminal
python main.py
```

Assim que a janela abre, a câmera é ligada automaticamente e a primeira
descrição é disparada sem necessidade de clique algum.

## Estrutura do projeto

```
image_descriptor/
├── main.py                        # ponto de entrada
├── config.py                      # constantes de configuração (Ollama, UI)
├── theme.py                       # paleta de cores e tipografia
│
├── core/                          # camada de domínio — sem dependência de Tkinter
│   ├── camera.py                  # Camera: wrapper OOP sobre cv2.VideoCapture
│   ├── image_utils.py             # ImageConverter: conversões de imagem stateless
│   └── ollama_client.py           # OllamaClient: contrato HTTP com o Ollama
│
└── ui/                            # camada de interface
    ├── app.py                     # ImageDescriptorApp: orquestra tudo
    ├── spinner.py                 # Spinner: animação de status via Tk after()
    └── widgets/
        ├── title_bar.py           # TitleBar
        ├── preview_panel.py       # PreviewPanel: imagem ou feed de câmera
        ├── description_panel.py   # DescriptionPanel: texto + status
        └── control_bar.py         # ControlBar: botões "Abrir Imagem" e "Descrever"
```

## Princípios de organização

**Separação por responsabilidade.** `core/` contém lógica pura — câmera,
conversão de imagem e cliente HTTP — testável sem precisar abrir uma janela.
`ui/` contém apenas apresentação e orquestração de eventos.

**Cada widget é uma classe independente.** `TitleBar`, `PreviewPanel`,
`DescriptionPanel` e `ControlBar` não se conhecem entre si; `ImageDescriptorApp`
é o único ponto que os conecta, recebendo callbacks e repassando estado.

**Exceções de domínio em vez de detalhes de implementação.**
`OllamaClient` nunca deixa uma `requests.exceptions.ConnectionError` vazar —
ela é traduzida para `OllamaConnectionError`, com uma mensagem já pronta
para exibição.

**Threading isolado.** Apenas `ImageDescriptorApp._run_inference` roda fora
da thread principal, e ela nunca toca em widgets diretamente — todas as
atualizações de UI passam por `self.after(0, ...)`, evitando condições de
corrida com o Tkinter.

**Configuração centralizada.** `OllamaConfig` e `UIConfig` (em `config.py`)
são `dataclass(frozen=True)` — qualquer ajuste de modelo, prompt, FPS da
câmera ou tamanho de preview se faz em um único lugar, sem caçar números
mágicos espalhados pelo código.

## Fluxo da câmera

1. A janela é montada e exibida.
2. Após um pequeno atraso (`CAMERA_AUTOSTART_DELAY_MS`), `Camera.open()` liga
   o dispositivo automaticamente — não há mais botão de ativação manual.
3. `_poll_camera()` lê um frame a cada ciclo e agenda o próximo via
   `self.after(...)` — roda na thread principal, sem condição de corrida.
4. Assim que o primeiro frame chega, a aplicação dispara sozinha a primeira
   descrição (`_wait_for_first_frame` → `_handle_describe`), sem exigir
   clique do usuário.
5. Ao descrever (automaticamente ou pelo botão "Descrever"), o feed é
   **pausado** (não fechado) e o frame atual é congelado na tela — esse é o
   "momento estático" capturado.
6. A inferência roda em background; ao concluir, o feed é **retomado**
   automaticamente a partir de onde parou.
7. Se nenhuma câmera for encontrada, a aplicação cai graciosamente para o
   modo de arquivo: o botão "Abrir Imagem" permanece disponível para
   carregar uma imagem do disco. Carregar um arquivo também libera a
   câmera, caso ela estivesse ativa.

