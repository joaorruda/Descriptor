# 👁️ Visual Assistant

Aplicação web didática que auxilia pessoas com deficiência visual
descrevendo, em **português** e em linguagem natural, o que a câmera está
vendo — e lendo a descrição em voz alta.

O projeto é um protótipo desenvolvido para a disciplina de
**Inteligência Artificial** e utiliza um modelo multimodal da família
**Qwen2-VL**.

> **Modelo:** o objetivo inicial era o
> [`Qwen2.5-VL-3B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct),
> mas ele não cabe em uma GPU de 2 GB nem em 4-bit. Por isso o projeto
> usa o menor [`Qwen2-VL-2B-Instruct`](https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct),
> que tem exatamente a mesma API de processador e chat template. Em uma
> GPU maior, basta alterar `MODEL_NAME` em `backend/model.py`.

## Arquitetura

```
visual-assistant/
├── backend/     # FastAPI + Qwen2-VL (descrição) + MMS-TTS (voz)
├── frontend/    # Streamlit (webcam + UI + player de áudio)
└── README.md
```

- O **backend** carrega os modelos **uma única vez** na inicialização e
  expõe o endpoint `POST /describe`, que devolve a descrição em português
  **e** o áudio dela em WAV (TTS).
- O **frontend** captura um frame da webcam, envia para o backend
  usando `multipart/form-data`, exibe a descrição e toca o áudio
  automaticamente.

### Modelos utilizados

| Tarefa               | Modelo (Hugging Face)         |
| -------------------- | ----------------------------- |
| Descrição de cena    | `Qwen/Qwen2-VL-2B-Instruct`   |
| Síntese de voz (TTS) | `facebook/mms-tts-por`        |

O TTS roda na **CPU** de propósito, para não disputar a VRAM com o modelo
de visão em GPUs pequenas.

## Requisitos

- Python 3.10+
- Uma webcam
- (Opcional) GPU NVIDIA com CUDA — utilizada automaticamente quando
  disponível. Sem GPU, o modelo roda em CPU (mais lento, mas funcional).

## Instalação e execução

Abra **dois terminais**: um para o backend, outro para o frontend.

### 1) Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app:app --reload
```

O servidor sobe em `http://127.0.0.1:8000`.

> Na primeira execução o Hugging Face baixa os pesos do modelo
> (~7 GB). Nas próximas execuções o cache local é reutilizado.

### 2) Frontend

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

A interface abre em `http://localhost:8501`.

## Configurando o endereço do backend

O frontend, por padrão, se comunica com `http://127.0.0.1:8000`.
Para apontar para outro host defina a variável de ambiente
`VISUAL_ASSISTANT_BACKEND` **antes** de iniciar o Streamlit:

```bash
# Linux / macOS
export VISUAL_ASSISTANT_BACKEND="http://192.168.0.10:8000"

# Windows PowerShell
$env:VISUAL_ASSISTANT_BACKEND = "http://192.168.0.10:8000"
```

## Como usar

1. Inicie o backend e o frontend (nesta ordem).
2. Aguarde o backend carregar o modelo — a mensagem
   `Startup complete.` aparece no terminal.
3. No navegador, autorize o acesso à webcam.
4. Enquadre a cena, escolha o nível de detalhe (**Breve** ou
   **Detalhada**) e clique em **Descrever Cena**.
5. Aguarde o spinner. A descrição aparece logo abaixo e é lida em voz
   alta automaticamente.

> **Breve × Detalhada:** a descrição breve gera menos texto, então é mais
> rápida tanto na inferência quanto na leitura em voz alta. Na GPU de 2 GB
> testada, uma requisição completa (descrição + áudio) leva cerca de
> **40s no modo Breve** e **~67s no modo Detalhada**.

## GPU × CPU

O backend detecta o dispositivo automaticamente na inicialização e
escolhe a melhor configuração que couber no hardware:

| Ambiente                        | Dtype           | Detalhes                                          |
| ------------------------------- | --------------- | ------------------------------------------------- |
| CUDA + `bitsandbytes`           | 4-bit NF4       | GPU até um teto de VRAM; excedente vai pra CPU    |
| CUDA sem `bitsandbytes`         | `float16`       | Modelo inteiro na GPU (requer mais VRAM)          |
| Sem CUDA                        | `float32`       | CPU — inferência mais lenta                       |

> Em uma GPU de 2 GB, parte das camadas roda na CPU (offload), então o
> ganho de velocidade é parcial. O teto de VRAM é controlado por
> `GPU_WEIGHTS_BUDGET` em `backend/model.py`.

### Ativando a GPU no Windows

O `pip install torch` padrão instala a build **CPU-only**. Para usar a
GPU, reinstale com o índice CUDA compatível com o seu driver
(veja em `nvidia-smi` na primeira linha):

```powershell
python -m pip install --upgrade --force-reinstall `
  torch torchvision `
  --index-url https://download.pytorch.org/whl/cu126
```

Confirme com:

```powershell
python -c "import torch; print(torch.cuda.is_available())"
```

O `bitsandbytes` já está no `requirements.txt` do backend e é usado
automaticamente para quantizar o modelo em 4-bit quando a GPU é
detectada.

## Observações

- O modelo é carregado **uma única vez** na subida do FastAPI e
  reaproveitado por todas as requisições.
- Não há banco de dados, autenticação, cache ou fila. É intencional:
  o objetivo é um protótipo simples, claro e apresentável.
