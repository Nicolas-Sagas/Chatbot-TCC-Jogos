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

# --- Nomes dos jogos que queremos investigar ---
JOGOS_PARA_BUSCAR = ["Dead Cells"] # Adicione outros nomes se quiser

# --- ETAPA 1: Obter um novo Token de Acesso ---
try:
    print("ETAPA 1: Obtendo token da Twitch...")
    url = "https://id.twitch.tv/oauth2/token"
    params = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "client_credentials"
    }
    response = requests.post(url, params=params, timeout=10) # Aumentado timeout
    response.raise_for_status()
    token_data = response.json()
    ACCESS_TOKEN = token_data["access_token"]
    print(f"Token obtido com sucesso: {ACCESS_TOKEN[:10]}...")
except Exception as e:
    print(f"--- ERRO AO OBTER TOKEN ---\n{e}")
    exit()

# --- ETAPA 2: Buscar informações detalhadas de cada jogo ---
if ACCESS_TOKEN:
    
    headers = {
        "Client-ID": CLIENT_ID,
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "text/plain"
    }

    # Campos que queremos ver para cada jogo
    campos_detalhados = """
        fields 
            name, 
            summary, 
            genres.name, 
            themes.name, 
            game_modes.name, 
            player_perspectives.name, 
            keywords.name, 
            aggregated_rating, 
            aggregated_rating_count,
            first_release_date,
            platforms.name,
            category; 
    """ # Adicionei category para checar (0=Jogo base, 1=DLC, etc.)

    for nome_jogo in JOGOS_PARA_BUSCAR:
        print(f"\n--- Buscando detalhes para: '{nome_jogo}' ---")
        try:
            # Busca pelo nome exato, limitando a 1 resultado (esperamos que seja o certo)
            query = f'search "{nome_jogo}"; {campos_detalhados} limit 1;'
            
            resp = requests.post("https://api.igdb.com/v4/games", headers=headers, data=query)
            resp.raise_for_status()
            dados = resp.json()

            if dados:
                print(f"✅ Jogo encontrado!")
                # Imprime os detalhes de forma legível
                jogo_info = dados[0] 
                print(f"  Nome Oficial: {jogo_info.get('name', 'N/A')}")
                
                # Formata a data de lançamento se existir
                timestamp = jogo_info.get('first_release_date')
                data_lancamento = "N/A"
                if timestamp:
                    try:
                        data_lancamento = time.strftime('%Y-%m-%d', time.gmtime(timestamp))
                    except ValueError:
                         pass # Ignora timestamps inválidos
                print(f"  Data Lançamento: {data_lancamento}")

                print(f"  Nota Agregada: {jogo_info.get('aggregated_rating', 'N/A')}")
                print(f"  Contagem de Notas: {jogo_info.get('aggregated_rating_count', 'N/A')}")
                print(f"  Categoria: {jogo_info.get('category', 'N/A')} (0=Jogo Base)")
                
                # Imprime as listas de tags
                for tag_tipo in ['genres', 'themes', 'game_modes', 'player_perspectives', 'keywords']:
                    tags_list = jogo_info.get(tag_tipo, [])
                    if tags_list:
                        print(f"  {tag_tipo.capitalize()}: {', '.join([t.get('name', '') for t in tags_list])}")
                    else:
                        print(f"  {tag_tipo.capitalize()}: Nenhum")

            else:
                print(f"❌ Jogo '{nome_jogo}' não encontrado na IGDB com busca exata.")

        except Exception as e:
            print(f"--- ERRO AO BUSCAR '{nome_jogo}' ---\n{e}")
        
        time.sleep(0.25) 