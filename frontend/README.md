# Frontend — Visual Assistant

Streamlit interface that captures a webcam frame and sends it to the
FastAPI backend to obtain a scene description.

## Install

```bash
cd frontend
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Streamlit will open the app at `http://localhost:8501`.

## Backend address

By default the frontend talks to `http://127.0.0.1:8000`. To point it at
a different host set the `VISUAL_ASSISTANT_BACKEND` environment variable
before starting Streamlit:

```bash
# Linux / macOS
export VISUAL_ASSISTANT_BACKEND="http://192.168.0.10:8000"
streamlit run app.py

# Windows PowerShell
$env:VISUAL_ASSISTANT_BACKEND = "http://192.168.0.10:8000"
streamlit run app.py
```

## Usage

1. Allow the browser to access your webcam.
2. Frame the scene you want to describe.
3. Choose the detail level (**Breve** or **Detalhada**). *Breve* is faster
   to generate and to read aloud.
4. Click **Descrever Cena**.
5. Wait for the spinner — the description appears in **Portuguese** and is
   read aloud automatically. The audio player also lets you replay it.
