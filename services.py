# services.py (VERSÃO FINAL COM ENDPOINT_MAP 100% CORRIGIDO)
import logging
import os, json, requests, google.generativeai as genai, time, sqlite3
from dotenv import load_dotenv
from pathlib import Path
import re

caminho_base = Path(__file__).resolve().parent
load_dotenv(dotenv_path=caminho_base / ".env")
GEMINI_API_KEY, IGDB_CLIENT_ID, IGDB_CLIENT_SECRET = os.getenv("GEMINI_API_KEY"), os.getenv("IGDB_CLIENT_ID"), os.getenv("IGDB_CLIENT_SECRET")
STEAM_API_KEY = os.getenv("STEAM_API_KEY")
_igdb_token, _igdb_headers, _tag_id_cache = None, {}, {}

# --- MAPA DE ENDPOINTS 100% CORRIGIDO ---
ENDPOINT_MAP = {
    # Genres (Gêneros)
    'Adventure': 'genres', 'Card & Board Game': 'genres', 'Fighting': 'genres', 
    'Hack and slash/Beat \'em up': 'genres', 'Indie': 'genres', 'MOBA': 'genres', 
    'Music': 'genres', 'Pinball': 'genres', 'Platform': 'genres', 'Point-and-click': 'genres', 
    'Puzzle': 'genres', 'Quiz/Trivia': 'genres', 'Racing': 'genres', 'Real Time Strategy (RTS)': 'genres', 
    'Role-playing (RPG)': 'genres', 'Shooter': 'genres', 'Simulator': 'genres', 'Sport': 'genres', 
    'Strategy': 'genres', 'Tactical': 'genres', 'Turn-based strategy (TBS)': 'genres', 
    'Visual Novel': 'genres', 'Free-to-play': 'genres', 'Roguelike': 'genres', # Free-to-play e Roguelike SÃO gêneros
    'Metroidvania': 'genres', 'Dating Sim': 'genres', 'Farming Sim': 'genres',
    'Life Sim': 'genres', 'City-building': 'genres', 
    '4X (explore, expand, exploit, and exterminate)': 'genres',

    # Temas (Themes)
    'Action': 'themes', 'Comedy': 'themes', 'Drama': 'themes', 'Educational': 'themes', 
    'Erotic': 'themes', 'Fantasy': 'themes', 'Historical': 'themes', 'Horror': 'themes', 
    'Kids': 'themes', 'Mystery': 'themes', 'Non-fiction': 'themes', 'Open world': 'themes', 
    'Party': 'themes', 'Romance': 'themes', 'Sandbox': 'themes', 'Science fiction': 'themes', 
    'Stealth': 'themes', 'Survival': 'themes', 'Thriller': 'themes', 'Warfare': 'themes',
    'Medieval': 'themes', 'Post-apocalyptic': 'themes', 'Cyberpunk': 'themes',
    'Zombies': 'themes','Vampire': 'themes',

    # Player Perspectives (Perspectivas de Jogador)
    'First person': 'player_perspectives', 'Third person': 'player_perspectives', 
    'Bird view / Isometric': 'player_perspectives', 'Side view': 'player_perspectives', 
    'Top-down': 'player_perspectives', # Nome oficial correto
    'Virtual Reality': 'player_perspectives', 'Auditory': 'player_perspectives',

    # Game Modes (Modos de Jogo)
    'Single player': 'game_modes', 'Multiplayer': 'game_modes',
    'Massively Multiplayer Online (MMO)': 'game_modes', 'Co-operative': 'game_modes',
    'Online co-op': 'game_modes', 'Local co-op': 'game_modes', 'Battle Royale': 'game_modes',
    'Split screen': 'game_modes',

    # Keywords (Palavras-chave)
    'Action RPG': 'keywords', 'Japanese RPG (JRPG)': 'keywords',
    'anime': 'keywords', '2d': 'keywords', '3d': 'keywords', 'pixel art': 'keywords', 'retro': 'keywords',
    'casual game': 'keywords', 'story driven': 'keywords', 'atmospheric': 'keywords',
    'exploration': 'keywords', 'cute': 'keywords', 'combat': 'keywords', 'relaxing': 'keywords',
    'stylized': 'keywords', 'controller support': 'keywords', 'violence': 'keywords', 'gore': 'keywords',
    'psychological horror': 'keywords', 'dark': 'keywords',
    'dark fantasy': 'keywords', 'war': 'keywords', 'cold war': 'keywords',
    'world war ii': 'keywords', 'world war i': 'keywords', 'base building': 'keywords',
    'space': 'keywords', 'space simulator': 'keywords', 'early access': 'keywords'
}


def configurar_e_obter_modelo_ia():
    # ... (sem mudanças)
    if not GEMINI_API_KEY: print("ERRO: A chave GEMINI_API_KEY não foi encontrada!"); return None
    try:
        genai.configure(api_key=GEMINI_API_KEY); modelo = genai.GenerativeModel("gemini-pro-latest")
        print("✅ Modelo de IA configurado com sucesso!"); return modelo
    except Exception as e: print(f"ERRO: Não foi possível conectar à IA: {e}"); return None

def _obter_token_igdb():
    # ... (sem mudanças)
    global _igdb_token, _igdb_headers
    if _igdb_token and _igdb_token.get('expires_at', 0) > time.time(): return True
    if not IGDB_CLIENT_ID or not IGDB_CLIENT_SECRET: print("ERRO: Credenciais da IGDB não encontradas"); return False
    try:
        url = "https://id.twitch.tv/oauth2/token"
        params = {"client_id": IGDB_CLIENT_ID, "client_secret": IGDB_CLIENT_SECRET, "grant_type": "client_credentials"}
        response = requests.post(url, params=params, timeout=5); response.raise_for_status(); token_data = response.json()
        _igdb_token = {"access_token": token_data["access_token"], "expires_at": time.time() + token_data["expires_in"] - 60}
        
        _igdb_headers = {
            "Client-ID": IGDB_CLIENT_ID,
            "Authorization": f"Bearer {_igdb_token['access_token']}",
            "Accept": "application/json",
            "Content-Type": "text/plain"
        }
        
        print("✅ Token da IGDB/Twitch obtido/renovado com sucesso!")
        return True
    except Exception as e:
        print(f"❌ Erro ao obter token da IGDB: {e}"); _igdb_headers = {}; return False

def _obter_ids_de_tags(tags: list) -> dict:
    global _tag_id_cache
    ids_agrupados = { # Inicializa com todos os endpoints possíveis
        "genres": [], "themes": [], "player_perspectives": [],
        "game_modes": [], "keywords": []
    }
    tags_para_buscar_mapa = {} 
    for tag_nome in tags:
        if tag_nome in _tag_id_cache:
            tag_id, endpoint = _tag_id_cache[tag_nome]
            if endpoint in ids_agrupados:
                ids_agrupados[endpoint].append(str(tag_id))
            else:
                 print(f"AVISO de Cache: Endpoint '{endpoint}' para tag '{tag_nome}' não está em ids_agrupados.")
        else:
            endpoint = ENDPOINT_MAP.get(tag_nome)
            if endpoint:
                if endpoint not in tags_para_buscar_mapa:
                    tags_para_buscar_mapa[endpoint] = []
                tags_para_buscar_mapa[endpoint].append(tag_nome)
            else:
                print(f"AVISO: A tag '{tag_nome}' não está no ENDPOINT_MAP e será ignorada.")
    
    if not tags_para_buscar_mapa:
        print(f"DEBUG: IDs (do cache) agrupados: {ids_agrupados}")
        return {k: v for k, v in ids_agrupados.items() if v}
    try:
        for endpoint, nomes_tags in tags_para_buscar_mapa.items():
            nomes_tags_str = ','.join([f'"{tag}"' for tag in nomes_tags])
            query = f'fields name, id; where name = ({nomes_tags_str}); limit {len(nomes_tags)};'
            
            logging.debug(f"Enviando query para {endpoint}: {query}")
            
            logging.debug(f"Buscando IDs em '{endpoint}' para: {nomes_tags}")
            
            response = requests.post(f"https://api.igdb.com/v4/{endpoint}", headers=_igdb_headers, data=query, timeout=5)
            
            if response.status_code == 200:
                resposta_json = response.json()
                
                logging.debug(f"JSON recebido de {endpoint}: {resposta_json}")

                for result in resposta_json:
                    tag_id = result['id']
                    tag_name = result['name'] 
                    if endpoint in ids_agrupados:
                        ids_agrupados[endpoint].append(str(tag_id))
                        _tag_id_cache[tag_name] = (tag_id, endpoint)
                    else:
                        logging.warning(f"AVISO de Busca: Endpoint '{endpoint}' para tag '{tag_name}' não está em ids_agrupados.")

            else:
                 logging.warning(f"Falha ao buscar IDs no endpoint {endpoint}. Status: {response.status_code}") # Adicionado Status Code
    
    except Exception as e:
        logging.error(f"Erro ao buscar IDs de tags", exc_info=True)
        
    logging.debug(f"IDs finais (agrupados) encontrados: {ids_agrupados}")
    return {k: v for k, v in ids_agrupados.items() if v}

def _extrair_steam_appid(url):
    """Extrai o App ID de uma URL da Steam usando regex."""
    match = re.search(r'/app/(\d+)', url)
    if match:
        return match.group(1)
    return None

def _buscar_precos_steam(game_list: list) -> list:
    """Função auxiliar para buscar preços na Steam API."""
    if not STEAM_API_KEY:
        logging.warning("Chave da API da Steam não encontrada. Pulando busca de preços.")
        return game_list

    steam_app_ids = []
    game_map = {} # Mapeia app_id -> índice da lista original

    logging.info("Processando websites para encontrar Steam App IDs...")
    # Etapa 1: Buscar o "Steam App ID" de cada jogo na IGDB
    for index, game in enumerate(game_list):
        websites = game.get('websites', [])
        found_steam_url = None
        
        for site in websites:
            if site.get('type') == 13:
                found_steam_url = site.get('url')
                break # Encontramos o link da Steam
        
        if found_steam_url:
            app_id = _extrair_steam_appid(found_steam_url)
            if app_id:
                logging.debug(f"Encontrado Steam App ID: {app_id} para o jogo {game['name']}")
                steam_app_ids.append(app_id)
                game_map[app_id] = index

    if not steam_app_ids:
        logging.info("Nenhum Steam App ID encontrado para esta lista de jogos.")
        return game_list

    # Etapa 2: Buscar os preços na API da Steam
    ids_string = ",".join(steam_app_ids)
    steam_url = "https://store.steampowered.com/api/appdetails"
    params = {
        "appids": ids_string,
        "key": STEAM_API_KEY,
        "cc": "br", # Código do Brasil para preços em Reais (BRL)
        "filters": "price_overview" # Só queremos o bloco de preço
    }

    try:
        resp = requests.get(steam_url, params=params, timeout=10)
        resp.raise_for_status()
        price_data = resp.json()
        
        # Etapa 3: Mapear os preços de volta para a lista de jogos original
        for app_id, details in price_data.items():
            if details.get('success') and 'data' in details and details['data']:
                if 'price_overview' in details['data']:
                    price_str = details['data']['price_overview'].get('final_formatted', 'N/A')
                    # Encontra o jogo original na lista e adiciona o preço
                    original_index = game_map.get(app_id)
                    if original_index is not None:
                        game_list[original_index]['steam_price'] = price_str
                        logging.debug(f"Preço para {app_id}: {price_str}")
                else:
                    # Jogo é gratuito ou não tem preço (ex: 'data' está vazio)
                    if app_id in game_map:
                         game_list[game_map[app_id]]['steam_price'] = "Gratuito"
                         logging.debug(f"Jogo {app_id} é provavelmente gratuito.")

    except Exception as e:
        logging.error(f"Erro ao buscar preços da Steam API: {e}", exc_info=True)

    return game_list

def descobrir_jogos_igdb(tags: list, sort_field: str, platforms_filter: list = [], offset: int = 0, seen_ids: set = set()) -> list:
    if not _obter_token_igdb(): 
        return [{"erro": "Falha na autenticação com a API de jogos."}]
    
    ids_agrupados = _obter_ids_de_tags(tags)
    
    #Filtros
    query_fields = "fields name, summary, genres.name, themes.name, game_modes.name, player_perspectives.name, platforms.name, aggregated_rating, involved_companies.company.name, involved_companies.developer, websites.*;"
    
    where_clauses = ["aggregated_rating_count > 10"] 

    query_search = ""

    if sort_field == "first_release_date":
        query_sort = f"sort {sort_field} desc;"
    else:
        query_sort = "sort aggregated_rating desc;"
    
    logging.info(f"Usando ordenação por: {query_sort.split(' ')[1]}")
    
    if platforms_filter:
        platform_names = ','.join([f'"{p}"' for p in platforms_filter])
        where_clauses.append(f"platforms.name = ({platform_names})")
        logging.info(f"Filtrando por plataformas especificadas pelo usuário: {platform_names}")
    else:
        where_clauses.append("platforms = (6)") # ID 6 = PC (Microsoft Windows)
        logging.info("Nenhuma plataforma especificada. Priorizando jogos de PC para busca de preços.")
        
    if seen_ids:
        ids_str = ",".join(str(id) for id in seen_ids)
        where_clauses.append(f"id != ({ids_str})")
        logging.info(f"Excluindo {len(seen_ids)} IDs de jogos já recomendados.")

    filtros_de_id_aplicados = False
    for endpoint, id_list in ids_agrupados.items():
        if id_list:
            filtros_de_id_aplicados = True
            id_str = ",".join(id_list)
            where_clauses.append(f"{endpoint} = ({id_str})")
    
    if not filtros_de_id_aplicados and tags:
        termo_busca = tags[0].lower()
        query_search = f'search "{termo_busca}";'
        query_sort = "" 
        logging.info(f"IDs não encontrados. Usando 'search' (Plano B) com o termo: '{termo_busca}'")
        
        if "platforms = (6)" in where_clauses:
            where_clauses.remove("platforms = (6)")
            logging.info("Plano B (Search) ativado. Removendo filtro de prioridade de PC.")
            
    elif filtros_de_id_aplicados:
        logging.info(f"Usando filtros de ID (Plano A): {where_clauses}")
    
    if not filtros_de_id_aplicados and not query_search and not platforms_filter:
         logging.warning("Nenhum filtro de tag, search ou plataforma ativo. Abortando busca.")
         return [] 

    query_where = f"where {' & '.join(where_clauses)};"
    query_limit = "limit 10;" 
    query_offset = f"offset {offset};" 
    logging.info(f"Aplicando offset: {offset}")
    
    full_query = f"{query_search} {query_fields} {query_where} {query_sort} {query_limit} {query_offset}"
    logging.info(f"Executando query na IGDB: {full_query}")
    try:
        response = requests.post("https://api.igdb.com/v4/games", headers=_igdb_headers, data=full_query, timeout=10)
        response.raise_for_status()
        
        game_list = response.json()
        
        if game_list:
            # A função de buscar preços
            # receberá os dados de 'websites' e deve funcionar.
            game_list = _buscar_precos_steam(game_list) 
            
        return game_list 

    except Exception as e:
        logging.error(f"Erro na busca da IGDB", exc_info=True)
        return [{"erro": "Ocorreu um erro ao buscar na base de dados da IGDB."}]
    
def buscar_giveaways_agora() -> list:
    """
    Busca jogos pagos que estão 100% gratuitos temporariamente (Giveaways) para PC.
    Usa a API pública da GamerPower. Retorna uma lista de dicionários limpos.
    """
    # URL da API GamerPower para jogos de PC gratuitos
    url = "https://www.gamerpower.com/api/giveaways"
    params = {
        "platform": "pc",  # Foca em Steam, Epic, GOG, etc.
        "type": "game",    # Apenas jogos completos
        "sort-by": "popularity" # Os mais populares primeiro
    }
    
    logging.info("Buscando giveaways ativos na GamerPower API...")
    lista_formatada = []

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        giveaways_raw = response.json()
        
        # Limita a 10 resultados para não travar a interface carregando imagens
        for item in giveaways_raw[:10]:
            # Cria um dicionário limpo só com o que precisa para o card
            card_data = {
                "titulo": item.get('title', 'Título Desconhecido'),
                "imagem_url": item.get('image', None),
                # Pega a descrição curta ou corta a longa se não houver curta
                "descricao": item.get('description', item.get('instructions', 'Sem descrição.'))[:200] + "...",
                "valor_original": item.get('worth', 'N/A'),
                "plataformas": item.get('platforms', 'PC'),
                "link": item.get('open_giveaway_url', '#')
            }
            lista_formatada.append(card_data)
            
        return lista_formatada
        
    except Exception as e:
        logging.error(f"Erro ao buscar giveaways: {e}", exc_info=True)
        return [] # Retorna lista vazia em caso de erro
    
# CONSTANTES DE ATUALIZAÇÃO
URL_VERSAO_ONLINE = "https://gist.githubusercontent.com/Nicolas-Sagas/e57c2d02b0ebf7191f2acab88fa70726/raw/def2a79e74a79c684734174546d646b3221957c4/version.txt" 

# Link para onde o usuário vai baixar a nova versão
URL_DOWNLOAD = "https://drive.google.com/drive/folders/1RBjjbqIsIJwE44vBucJak7o2bRDfz96I?hl=pt-br" 

def verificar_atualizacao(versao_local: str):
    """
    Verifica se há uma nova versão disponível comparando com um arquivo online.
    Retorna: (tem_atualizacao: bool, nova_versao: str, link: str)
    """
    logging.info(f"Verificando atualizações... Versão local: {versao_local}")
    try:
        # Baixa o arquivo de texto com o número da versão
        response = requests.get(URL_VERSAO_ONLINE, timeout=3)
        response.raise_for_status()
        
        versao_remota = response.text.strip()
        
        # Se a versão online for diferente da local, avisa que tem update
        if versao_remota != versao_local:
            logging.info(f"Nova versão encontrada: {versao_remota}")
            return True, versao_remota, URL_DOWNLOAD
        else:
            logging.info("O aplicativo está atualizado.")
            return False, None, None
            
    except Exception as e:
        logging.warning(f"Não foi possível verificar atualizações: {e}")
        return False, None, None