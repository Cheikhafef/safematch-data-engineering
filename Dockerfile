FROM python:3.12-slim

# Dossier de travail
WORKDIR /app

# Copier les fichiers
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt && \
    pip install pandas-gbq
COPY . .

# Variables d'environnement
ENV PYTHONUNBUFFERED=1

# Commande par défaut
CMD ["python3", "main.py"]
