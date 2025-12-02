import requests
import os
import json
from dotenv import load_dotenv
from pathlib import Path
import time # Importado para adicionar um pequeno delay

# --- Carrega suas credenciais do .env ---
caminho_base = Path(__file__).resolve().parent
load_dotenv(dotenv_path=caminho_base / ".env")
CLIENT_ID = os.getenv("IGDB_CLIENT_ID")
CLIENT_SECRET = os.getenv("IGDB_CLIENT_SECRET")
ACCESS_TOKEN = None

# --- Dicionário TAGS_PARA_INGLES (A versão que estamos testando) ---
# (Você ainda precisará corrigir os bugs que este script encontrar)
TAGS_PARA_INGLES = { 
    "ação": "Action", "action": "Action", "acao": "Action",
    "aventura": "Adventure", "adventure": "Adventure",
    "rpg": "Role-playing (RPG)", "role-playing (rpg)": "Role-playing (RPG)",
    "estratégia": "Strategy", "strategy": "Strategy",
    "simulação": "Simulator", "simulator": "Simulator",
    "esportes": "Sport", "sport": "Sport",
    "corrida": "Racing", "racing": "Racing",
    "quebra-cabeça": "Puzzle", "puzzle": "Puzzle",
    "plataforma": "Platform", "platform": "Platform",
    "indie": "Indie",
    "tiro": "Shooter", "shooter": "Shooter", "tiro em primeira pessoa (fps)": "Shooter", "fps": "Shooter", "tiro em terceira pessoa": "Shooter",
    "luta": "Fighting", "fighting": "Fighting", "porradaria": "Fighting",
    "gratuito para jogar": "Free to Play", "free-to-play": "Free to Play", 
    "música": "Music", "music": "Music", "ritmo": "Music",
    "visual novel": "Visual Novel", "romance visual": "Visual Novel",
    "tático": "Tactical", "tactical": "Tactical",
    "hack and slash": "Hack and slash/Beat 'em up",
    "estratégia em tempo real (rts)": "Real Time Strategy (RTS)", "rts": "Real Time Strategy (RTS)",
    "rpg de ação": "Action RPG", "action rpg": "Action RPG", 
    "jrpg": "Japanese RPG (JRPG)", 
    "roguelike": "Roguelike", 
    "metroidvania": "Metroidvania", 
    "simulador de encontros": "Dating Sim", 
    "simulador rural": "Farming Sim", 
    "simulador de vida real": "Life Sim", 
    "construção de cidades": "City-building", 
    "jogo de cartas": "Card & Board Game", "jogo de tabuleiro": "Card & Board Game",
    "moba": "MOBA",
    "4x": "4X", 
    "terror": "Horror", "horror": "Horror",
    "fantasia": "Fantasy", "fantasy": "Fantasy",
    "ficção científica": "Science Fiction", "science fiction": "Science Fiction", "ficção": "Science Fiction",
    "mundo aberto": "Open World", "open world": "Open World", 
    "sobrevivência": "Survival", "survival": "Survival",
    "medieval": "Medieval", 
    "pós-apocalíptico": "Post-Apocalyptic", "post-apocalyptic": "Post-Apocalyptic", 
    "cyberpunk": "Cyberpunk",
    "um jogador": "Single Player", "singleplayer": "Single Player", 
    "multijogador": "Multiplayer", "multiplayer": "Multiplayer",
    "multijogador massivo": "Massively Multiplayer Online (MMO)", "mmo": "Massively Multiplayer Online (MMO)", "mmorpg": "Massively Multiplayer Online (MMO)",
    "cooperativo": "Co-operative", "co-operative": "Co-operative", "coop": "Co-operative",
    "cooperativo on-line": "Online co-op", "online co-op": "Online co-op", 
    "cooperativo local": "Local co-op", "local co-op": "Local co-op", 
    "jogador x jogador (pvp)": "PVP", "pvp": "PVP", 
    "jogador x ambiente (pve)": "PVE", "pve": "PVE", 
    "primeira pessoa": "First person", "first-person": "First person", 
    "terceira pessoa": "Third person", "third-person": "Third person", 
    "isométrico": "Isometric", 
    "câmera lateral": "Side view", "side view": "Side view",
    "visão superior": "Top-down", "top-down": "Top-down",
    "2d": "2D", 
    "3d": "3D", 
    "gráficos pixelados": "Pixel Graphics", "pixel graphics": "Pixel Graphics", "retrô": "Retro", 
    "anime": "Anime", 
    "casual": "Casual", 
    "boa trama": "Story Rich", "story rich": "Story Rich", "enredo rico": "Story Rich", "narrativa": "Story Rich", 
    "atmosférico": "Atmospheric", 
    "comédia": "Comedy", "engraçado": "Comedy", "humor": "Comedy",
    "exploração": "Exploration", 
    "fofo": "Cute", 
    "combate": "Combat", 
    "relaxante": "Relaxing", 
    "estilizado": "Stylized", 
    "controle": "Controller", 
    "violento": "Violent", "violência detalhada": "Gore", "gore": "Gore", 
    "mistério": "Mystery",
    "terror psicológico": "Psychological Horror", "psychological horror": "Psychological Horror", 
    "thriller": "Thriller",
    "furtivo": "Stealth",
    "sombrio": "Dark", "dark": "Dark", "fantasia sombria": "Dark Fantasy", 
    "guerra": "War", "warfare": "War", "guerra fria": "Cold War", 
    "segunda guerra mundial": "World War 2", "world war ii": "World War 2", 
    "primeira guerra mundial": "World War 1", "world war i": "World War 1", 
    "histórico": "Historical",
    "zumbis": "Zombies", 
    "vampiros": "Vampire", 
    "construção de bases": "Base-building", 
    "espacial": "Space", "simulador espacial": "Space Sim", 
    "acesso antecipado": "Early Access" 
}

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

# --- ETAPA 2: Função para buscar nomes da API (COM PAGINAÇÃO) ---
def obter_nomes_da_api(endpoint, headers):
    todos_os_nomes = set()
    offset = 0
    limit = 500 # Máximo permitido pela API
    
    while True:
        try:
            # --- CORREÇÃO: Adicionada paginação (offset) ---
            query = f"fields name; sort name asc; limit {limit}; offset {offset};"
            
            print(f"Buscando '{endpoint}' (offset: {offset})...")
            resp = requests.post(f"https://api.igdb.com/v4/{endpoint}", headers=headers, data=query)
            resp.raise_for_status()
            dados = resp.json()
            
            if not dados: # Se a API retornar lista vazia, paramos
                break
                
            novos_nomes = {item['name'] for item in dados}
            todos_os_nomes.update(novos_nomes)
            
            if len(dados) < limit: # Se a API retornou menos que o limite, não há mais páginas
                break
                
            offset += limit # Prepara para buscar a próxima página
            time.sleep(0.25) # Pequeno delay para não sobrecarregar a API

        except Exception as e:
            print(f"--- ERRO AO BUSCAR {endpoint} (offset: {offset}) ---\n{e}")
            break # Interrompe a busca para este endpoint se houver erro
            
    return todos_os_nomes

# --- ETAPA 3: Comparar Dicionários ---
if ACCESS_TOKEN:
    
    headers = {
        "Client-ID": CLIENT_ID,
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "text/plain"
    }

    print("\nETAPA 2: Buscando listas oficiais de TODOS os endpoints (com paginação)...")
    
    endpoints_para_auditar = ["genres", "themes", "player_perspectives", "game_modes", "keywords"]
    nomes_oficiais_api = set()

    for endpoint in endpoints_para_auditar:
        nomes_encontrados = obter_nomes_da_api(endpoint, headers)
        print(f" -> Total para '{endpoint}': {len(nomes_encontrados)} tags.")
        nomes_oficiais_api.update(nomes_encontrados)
    
    print(f"\nTotal de tags ÚNICAS encontradas na API: {len(nomes_oficiais_api)}")
    
    nomes_do_nosso_dicionario = set(TAGS_PARA_INGLES.values())
    print(f"Total de mapeamentos únicos no nosso dicionário: {len(nomes_do_nosso_dicionario)}")

    # --- ETAPA 4: Encontrar os BUGS ---
    print("\n--- AUDITORIA DO DICIONÁRIO ---")
    
    bugs_encontrados = nomes_do_nosso_dicionario - nomes_oficiais_api
    
    if bugs_encontrados:
        print(f"\n❌ BUGS ENCONTRADOS ({len(bugs_encontrados)}):")
        print("Os seguintes nomes do nosso dicionário NÃO existem na API (provavelmente erro de capitalização ou nome errado):")
        for bug in sorted(bugs_encontrados):
            print(f"  - '{bug}'")
            
        print("\nPara corrigir, procure o nome correto na lista 'nomes_oficiais.txt' (que será criada) e atualize o dicionário TAGS_PARA_INGLES.")
    else:
        print("\n✅ NENHUM BUG ENCONTRADO!")
        print("Todos os nomes no dicionário TAGS_PARA_INGLES são válidos na API da IGDB.")

    # Salva a lista completa de nomes oficiais para referência
    with open("nomes_oficiais.txt", "w", encoding="utf-8") as f:
        f.write("--- LISTA MESTRA DE NOMES VÁLIDOS NA API (Gêneros, Temas, Modos, Perspectivas, Keywords) ---\n\n")
        for nome in sorted(nomes_oficiais_api):
            f.write(f"{nome}\n")
    print("\n(Lista completa de nomes válidos da API salva em 'nomes_oficiais.txt' para sua conferência.)")