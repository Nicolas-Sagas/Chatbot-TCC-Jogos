import requests
import os
import json
from dotenv import load_dotenv
from pathlib import Path

# --- Carrega suas credenciais do .env ---
caminho_base = Path(__file__).resolve().parent
load_dotenv(dotenv_path=caminho_base / ".env")
CLIENT_ID = os.getenv("IGDB_CLIENT_ID")
CLIENT_SECRET = os.getenv("IGDB_CLIENT_SECRET")
ACCESS_TOKEN = None

# --- ETAPA 1: Obter um novo Token de Acesso ---
try:
    print("ETAPA 1: Obtendo token da Twitch...")
    url = "https://id.twitch.tv/oauth2/token"
    params = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "client_credentials"
    }
    response = requests.post(url, params=params, timeout=5)
    response.raise_for_status()
    token_data = response.json()
    ACCESS_TOKEN = token_data["access_token"]
    print(f"Token obtido com sucesso: {ACCESS_TOKEN[:10]}...")
except Exception as e:
    print(f"--- ERRO AO OBTER TOKEN ---\n{e}")
    exit()

# --- ETAPA 2: Buscar e salvar Gêneros e Temas ---
if ACCESS_TOKEN:
    
    # Headers que sabemos que funcionam
    headers = {
        "Client-ID": CLIENT_ID,
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "text/plain" # Corrigido de text-plain para text/plain
    }

    endpoints_para_buscar = ["genres", "themes"]
    
    for endpoint in endpoints_para_buscar:
        print(f"\n--- Buscando todos os '{endpoint}' da API ---")
        try:
            # Pede até 500 resultados, ordenados por nome
            query = f"fields name, id; sort name asc; limit 500;" 
            
            resp = requests.post(f"https://api.igdb.com/v4/{endpoint}", headers=headers, data=query)
            resp.raise_for_status()
            dados = resp.json()
            
            # Salva em um arquivo de texto para fácil leitura
            nome_arquivo = f"{endpoint}.txt"
            with open(nome_arquivo, "w", encoding="utf-8") as f:
                f.write(f"--- LISTA DE {endpoint.upper()} ---\n\n")
                for item in dados:
                    f.write(f"ID: {item['id']:<5} | Nome: {item['name']}\n")
            
            print(f"✅ Sucesso! Lista salva em '{nome_arquivo}'.")

        except Exception as e:
            print(f"--- ERRO AO BUSCAR {endpoint} ---\n{e}")