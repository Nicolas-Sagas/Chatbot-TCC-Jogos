import requests
import os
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
    exit() # Para o script se não conseguir o token


# --- ETAPA 2: Testar a query de JOGOS (a que falha) ---
if ACCESS_TOKEN:
    print("\nETAPA 2: Testando a query 'search' no endpoint /games...")
    
    # Headers EXATOS do seu Teste.py original (que funcionou)
    headers = {
        "Client-ID": CLIENT_ID,
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "text/plain"
    }

    # Query EXATA que falha no seu log
    query_de_terror = """
    search "horror"; 
    fields name, summary, genres.name, platforms.name, aggregated_rating, involved_companies.company.name, involved_companies.developer; 
    where aggregated_rating_count > 10 & category = 0 & parent_game = null & (genres = (19) | themes = (19)); 
    sort total_rating desc; 
    limit 10;
    """

    try:
        resp = requests.post("https://api.igdb.com/v4/games", headers=headers, data=query_de_terror)
        print("\n--- RESULTADO DO TESTE ---")
        print(f"Status: {resp.status_code}")
        print("Resposta:")
        print(resp.text)
    except Exception as e:
        print(f"--- ERRO NA REQUISIÇÃO ---\n{e}")