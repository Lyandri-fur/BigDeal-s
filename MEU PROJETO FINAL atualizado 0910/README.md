# Plataforma de Autônomos (Flask + SQLite)

## Como rodar

1. Crie e ative o virtualenv:
   ```bash
   python -m venv venv
   source venv/bin/activate   # Linux/Mac
   venv\Scripts\activate    # Windows
   ```

2. Instale dependências:
   ```bash
   pip install -r requirements.txt
   ```

3. Execute:
   ```bash
   flask run
   ```

O app roda em http://127.0.0.1:5000

Uploads de fotos vão para `uploads/`.
