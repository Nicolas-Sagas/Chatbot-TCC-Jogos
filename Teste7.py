import requests
import os
import json
from dotenv import load_dotenv
from pathlib import Path
import time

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
    response = requests.post(url, params=params, timeout=10)
    response.raise_for_status()
    token_data = response.json()
    ACCESS_TOKEN = token_data["access_token"]
    print(f"Token obtido com sucesso: {ACCESS_TOKEN[:10]}...")
except Exception as e:
    print(f"--- ERRO AO OBTER TOKEN ---\n{e}")
    exit()

# --- ETAPA 2: Testar as queries ---
if ACCESS_TOKEN:
    
    headers = {
        "Client-ID": CLIENT_ID,
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "text/plain"
    }

    # Query 1: A sintaxe que falhou no seu log (`websites.*`)
    # Vamos buscar jogos de PC bem avaliados
    query_com_asterisco = """
    fields name, platforms.name, websites.*; 
    where aggregated_rating_count > 10 & platforms = (6); 
    sort aggregated_rating desc; 
    limit 3;
    """
    
    # Query 2: A sintaxe que eu sugiro que é a correta (`websites.category, websites.url`)
    query_com_campos = """
    fields name, platforms.name, websites.category, websites.url; 
    where aggregated_rating_count > 10 & platforms = (6); 
    sort aggregated_rating desc; 
    limit 3;
    """

    print("\n--- TESTE 1: Executando query com 'websites.*' (A que falhou) ---")
    try:
        resp1 = requests.post("https://api.igdb.com/v4/games", headers=headers, data=query_com_asterisco)
        print(f"Status: {resp1.status_code}")
        print("Resposta:")
        # Usamos json.dumps para formatar a saída e facilitar a leitura
        print(json.dumps(resp1.json(), indent=2))
    except Exception as e:
        print(f"--- ERRO NA REQUISIÇÃO 1 ---\n{e}")


    print("\n--- TESTE 2: Executando query com 'websites.category, websites.url' (A Correção) ---")
    try:
        resp2 = requests.post("https://api.igdb.com/v4/games", headers=headers, data=query_com_campos)
        print(f"Status: {resp2.status_code}")
        print("Resposta:")
        print(json.dumps(resp2.json(), indent=2))
    except Exception as e:
        print(f"--- ERRO NA REQUISIÇÃO 2 ---\n{e}")