# chatbot.py (VERSÃO FINAL COM DICIONÁRIO 100% CORRIGIDO)
import logging 
import services, json, sqlite3
from datetime import datetime
from pathlib import Path

LISTA_TAGS_STEAM = """ (Sua lista gigante de tags aqui, omitida por brevidade) """

# --- DICIONÁRIO 100% CORRIGIDO (Baseado em nomes_oficiais.txt) ---
TAGS_PARA_INGLES = {
    # Gêneros (Genres) - Nomes oficiais da API
    "aventura": "Adventure", "adventure": "Adventure", # Adventure é GÊNERO (ID 31)
    "jogo de cartas": "Card & Board Game", "jogo de tabuleiro": "Card & Board Game",
    "luta": "Fighting", "fighting": "Fighting", "porradaria": "Fighting",
    "hack and slash": "Hack and slash/Beat 'em up",
    "moba": "MOBA",
    "música": "Music", "music": "Music", "ritmo": "Music",
    "pinball": "Pinball",
    "plataforma": "Platform", "platform": "Platform",
    "apontar e clicar": "Point-and-click", "point-and-click": "Point-and-click",
    "quebra-cabeça": "Puzzle", "puzzle": "Puzzle",
    "quiz/trivia": "Quiz/Trivia", "trivia": "Quiz/Trivia",
    "corrida": "Racing", "racing": "Racing",
    "estratégia em tempo real (rts)": "Real Time Strategy (RTS)", "rts": "Real Time Strategy (RTS)",
    "rpg": "Role-playing (RPG)", "role-playing (rpg)": "Role-playing (RPG)",
    "tiro": "Shooter", "shooter": "Shooter", "tiro em primeira pessoa (fps)": "Shooter", "fps": "Shooter", "tiro em terceira pessoa": "Shooter",
    "simulação": "Simulator", "simulator": "Simulator",
    "esportes": "Sport", "sport": "Sport",
    "estratégia": "Strategy", "strategy": "Strategy",
    "tático": "Tactical", "tactical": "Tactical",
    "estratégia em turnos (tbs)": "Turn-based strategy (TBS)", "tbs": "Turn-based strategy (TBS)",
    "visual novel": "Visual Novel", "romance visual": "Visual Novel",
    "indie": "Indie", # Indie é GÊNERO (ID 32)

    # Temas (Themes) - Nomes oficiais da API
    "ação": "Action", "action": "Action", "acao": "Action", # Action é TEMA (ID 1)
    "negócios": "Business", "business": "Business",
    "comédia": "Comedy", "engraçado": "Comedy", "humor": "Comedy",
    "drama": "Drama",
    "educativo": "Educational", "educational": "Educational",
    "erótico": "Erotic", "erotic": "Erotic",
    "fantasia": "Fantasy", "fantasy": "Fantasy",
    "histórico": "Historical", "historical": "Historical",
    "terror": "Horror", "horror": "Horror",
    "infantil": "Kids", "kids": "Kids",
    "mistério": "Mystery", "mystery": "Mystery",
    "não-ficção": "Non-fiction", "non-fiction": "Non-fiction",
    "mundo aberto": "Open world", "open world": "Open world", # 'w' minúsculo
    "festa": "Party", "party": "Party",
    "romance": "Romance", "romance": "Romance",
    "sandbox": "Sandbox", "sandbox": "Sandbox",
    "sci-fi": "Science fiction", "ficção científica": "Science fiction", "science fiction": "Science fiction", "ficção": "Science fiction", # 'f' minúsculo
    "furtivo": "Stealth", "stealth": "Stealth",
    "sobrevivência": "Survival", "survival": "Survival",
    "thriller": "Thriller", "thriller": "Thriller",
    "guerra": "Warfare", "warfare": "Warfare",

    # Player Perspectives (Perspectivas de Jogador) - Nomes oficiais da API
    "primeira pessoa": "First person", "first-person": "First person", # Sem hífen, 'p' minúsculo
    "terceira pessoa": "Third person", "third-person": "Third person", # Sem hífen, 'p' minúsculo
    "isométrico": "Bird view / Isometric", "isometric": "Bird view / Isometric",
    "câmera lateral": "Side view", "side view": "Side view",
    "visão superior": "Top-down", "top-down": "Top-down", # Nome oficial é 'Top-down'
    "realidade virtual": "Virtual Reality", "vr": "Virtual Reality",
    "auditivo": "Auditory", "auditory": "Auditory",

    # Game Modes (Modos de Jogo) - Nomes oficiais da API
    "um jogador": "Single player", "singleplayer": "Single player", # Sem hífen
    "multijogador": "Multiplayer", "multiplayer": "Multiplayer",
    "multijogador massivo": "Massively Multiplayer Online (MMO)", "mmo": "Massively Multiplayer Online (MMO)", "mmorpg": "Massively Multiplayer Online (MMO)",
    "cooperativo": "Co-operative", "co-operative": "Co-operative", "coop": "Co-operative",
    "battle royale": "Battle Royale", "battle royale": "Battle Royale",
    "tela dividida": "Split screen", "split screen": "Split screen",

    # Keywords (Palavras-chave) - Nomes oficiais da API (alguns exemplos importantes)
    "2d": "2d", # Minúsculo
    "3d": "3d", # Minúsculo
    "4x": "4x", # Minúsculo (4X Gênero é diferente)
    "pixel art": "pixel art", "gráficos pixelados": "pixel art", "pixel graphics": "pixel art", # Nome oficial 'pixel art'
    "anime": "anime", # Minúsculo
    "atmosférico": "atmospheric", "atmospheric": "atmospheric", # Minúsculo
    "construção de bases": "base building", "base-building": "base building", # Sem hífen, minúsculo
    "casual": "casual game", "casual game": "casual game", # Nome oficial 'casual game'
    "cyberpunk": "cyberpunk", # Minúsculo
    "fantasia sombria": "dark fantasy", "dark fantasy": "dark fantasy", # Minúsculo
    "exploração": "exploration", "exploration": "exploration", # Minúsculo
    "gratuito": "free", # 'Free-to-play' é Gênero, 'free' é Keyword
    "gore": "gore", # Minúsculo
    "metroidvania": "metroidvania", # Minúsculo
    "medieval": "medieval", # Minúsculo
    "pós-apocalíptico": "post-apocalyptic", "post-apocalyptic": "post-apocalyptic", # Minúsculo
    "terror psicológico": "psychological horror", "psychological horror": "psychological horror", # Minúsculo
    "relaxante": "relaxing", "relaxing": "relaxing", # Minúsculo
    "retrô": "retro", "retro": "retro", # Minúsculo
    "roguelike": "roguelike", # Minúsculo (Roguelike Gênero é diferente)
    "roguelite": "roguelite", # Minúsculo
    "espacial": "space", "space": "space", # Minúsculo
    "boa trama": "story driven", "story rich": "story driven", "enredo rico": "story driven", "narrativa": "story driven", # Nome oficial 'story driven'
    "estilizado": "stylized", "stylized": "stylized", # Minúsculo
    "zumbis": "zombies", # Minúsculo
    "acesso antecipado": "early access", "early access": "early access" # Minúsculo
}


def formatar_historico(historico: list) -> str:
    # ... (sem mudanças)
    if not historico or len(historico) <= 1: return ""
    texto = "--- Histórico da Conversa ---\n"
    for turno in historico[:-1]: texto += f"- {'Você' if turno['role'] == 'user' else 'Bot'}: {turno['parts'][0]}\n"
    return texto + "--- Fim do Histórico ---\n\n"

def processar_mensagem_chatbot(msg_usuario: str, modelo_ia, response_queue, historico: list, ultima_busca: dict):
    logging.info(f"--- USER_INPUT: '{msg_usuario}' ---")
    seen_ids = ultima_busca.get('seen_ids', set())
    nova_ultima_busca = {}
        
    db_conn = None
    
    try:
        termos_giveaway = ["grátis agora", "jogos grátis", "jogos gratis", "de graça agora", "giveaway", "jogos gratuitos da semana", "epic games grátis"]
        if any(termo in msg_usuario.lower() for termo in termos_giveaway):
            logging.info("Intenção de Giveaway detectada.")
            giveaways = services.buscar_giveaways_agora()
            
            if not giveaways:
                response_queue.put(("Não encontrei nenhum jogo pago que esteja 100% gratuito no momento para PC.", "bot", None))
                return

            resposta_texto = "Encontrei estes jogos que estão **GRÁTIS por tempo limitado** (corra para pegar!):\n\n"
            for game in giveaways:
                titulo = game.get('title', 'N/A')
                plataforma = game.get('platforms', 'N/A')
                valor_original = game.get('worth', 'N/A')
                link = game.get('open_giveaway_url', '#')
                loja = "Epic Games" if "Epic" in game.get('instructions', '') else "Steam" if "Steam" in plataforma else "Outra Loja"

                resposta_texto += f"%%TITULO%%{titulo}%%\n"
                resposta_texto += f"**Loja:** {plataforma}\n"
                resposta_texto += f"**Valor Original:** {valor_original}\n"
                resposta_texto += f"**Link:** {link}\n\n"
            
            resposta_texto += "Estes jogos são seus para sempre se você resgatar agora!"
            response_queue.put((resposta_texto, "bot", None))
            return # Encerra aqui, não chama a IA nem a IGDB
        caminho_base_db = Path(__file__).resolve().parent
        db_conn = sqlite3.connect(caminho_base_db / "usuarios.db")

        if modelo_ia is None:
            response_queue.put(("Sistema de IA indisponível.", "bot", None)); return

        lista_de_tags_validas = json.dumps(list(TAGS_PARA_INGLES.keys()), ensure_ascii=False)
        historico_formatado = formatar_historico(historico)

        prompt_analisador = f"""Você é um especialista em games que traduz a linguagem do usuário em parâmetros de busca. Analise a 'Última Pergunta do Usuário' no contexto do 'Histórico da Conversa'.

        **REGRAS DE CONTEXTO (MUITO IMPORTANTE):**
        1.  **Nova Busca:** Se a 'Última Pergunta' introduz um novo gênero ou tópico principal (ex: 'agora quero aventura' depois de 'ação'), IGNORE o histórico e extraia tags APENAS da nova pergunta.
        2.  **Refinamento:** Se a 'Última Pergunta' adiciona um filtro (ex: 'e em primeira pessoa?' depois de 'tiro'), COMBINE as tags do tópico principal do histórico com as tags da nova pergunta.
        3.  **Ordenação:** Se o usuário pedir apenas uma nova ordenação (ex: 'e os mais recentes?'), mantenha as tags do histórico E extraia a nova ordenação.
        4.  **Mais Exemplos:** Se o usuário pedir 'mais exemplos' (ou similar) sem adicionar filtros, mantenha as tags e a ordenação do histórico.
        5.  **Busca por Plataforma:** Se a 'Última Pergunta' for APENAS sobre uma plataforma (ex: 'jogos para pc', 'jogos da steam', 'e no xbox?'), retorne "tags": []. (O código python lidará com o filtro de plataforma).
        
        **TAREFAS:**
        1.  'tags': Escolha até 3 tags da 'Lista de Tags Válidas' abaixo, seguindo as 'REGRAS DE CONTEXTO'.
            - Responda EXATAMENTE como a tag está escrita na lista.
        2.  'ordering': Use '-released' para 'recente'; '-metacritic' para 'bem avaliado'; e '-rating' como padrão.
        
        Responda APENAS com um objeto JSON no formato: {{"tags": ["tag1", "tag2"], "ordering": "-parametro"}}
        
        {historico_formatado}
        
        Lista de Tags Válidas: {lista_de_tags_validas}

        Última Pergunta do Usuário: "{msg_usuario}"
        """

        resposta_analisador = modelo_ia.generate_content(prompt_analisador).text.strip()
        logging.debug(f"Resposta do Analisador de IA: {resposta_analisador}")
        try:
            parametros = json.loads(resposta_analisador.replace("```json", "").replace("```", ""))
            tags_novas_raw = parametros.get('tags', []) # Nomes em PT-BR ou EN da IA
            ordenacao = parametros.get('ordering', '-rating')
        except (json.JSONDecodeError, AttributeError):
            tags_novas_raw, ordenacao = [], '-rating'

        mapa_ordenacao = {"-released": "first_release_date", "-metacritic": "aggregated_rating", "-rating": "total_rating"}
        # Determina o sort_field AGORA, antes da lógica de offset
        sort_field = mapa_ordenacao.get(ordenacao, "aggregated_rating") # Padrão mais seguro

        # Traduz as tags novas para os nomes oficiais da API
        tags_traduzidas = list(set([TAGS_PARA_INGLES.get(tag.lower(), tag) for tag in tags_novas_raw]))
        tags_traduzidas = [tag for tag in tags_traduzidas if tag] # Remove None
        logging.info(f"Tags traduzidas (atuais) para a busca na IGDB: {tags_traduzidas}")

        # Lógica de refinamento do Terror
        if "Horror" in tags_traduzidas and "Thriller" not in tags_traduzidas:
            if "Thriller" in TAGS_PARA_INGLES.values(): 
                logging.info("Refinando 'Horror' para 'Horror + Thriller' (jumpscare/psicológico).")
                tags_traduzidas.append("Thriller")
        
        # --- LÓGICA DE OFFSET ---
        tags_para_usar_na_busca = []
        offset_para_usar = 0
        tags_salvas = ultima_busca.get('tags_ids', []) # Tags da busca anterior (já traduzidas)
        sort_field_salvo = ultima_busca.get('sort_field', None)
        offset_salvo = ultima_busca.get('offset', 0)
        
        # Cenário 1: É uma busca completamente nova (tags diferentes OU sort diferente)
        # OU Cenário 2: É a primeira busca (ultima_busca está vazia)
        if not tags_salvas or set(tags_traduzidas) != set(tags_salvas) or sort_field != sort_field_salvo:
            logging.info("Nova busca ou mudança de parâmetros detectada. Resetando offset. Mantendo histórico global de jogos vistos.")
            tags_para_usar_na_busca = tags_traduzidas
            offset_para_usar = 0 # Reseta o offset
        else:
            logging.info(f"Pedido de 'mais exemplos' detectado. Usando tags anteriores e incrementando offset.")
            tags_para_usar_na_busca = tags_salvas 
            offset_para_usar = offset_salvo + 10

        # Atualiza o que será salvo para a PRÓXIMA busca
        nova_ultima_busca = {
            'tags_ids': tags_para_usar_na_busca, # Salva as tags que FORAM usadas
            'sort_field': sort_field, # Salva o sort_field que FOI usado
            'offset': offset_para_usar # Salva o offset que FOI usado
        }
        # --- FIM DA LÓGICA DE OFFSET ---

        PLATFORM_KEYWORDS = {'pc': ['PC (Microsoft Windows)'], 'steam': ['PC (Microsoft Windows)'], 'xbox': ['Xbox Series X|S', 'Xbox One'], 'playstation': ['PlayStation 5', 'PlayStation 4'], 'nintendo': ['Nintendo Switch']}
        plataformas_desejadas = list(set([term for key, terms in PLATFORM_KEYWORDS.items() if key in msg_usuario.lower() for term in terms]))
        if plataformas_desejadas: logging.info(f"INFO: Filtro de plataforma ativado. Procurando por: {plataformas_desejadas}")
        
        if tags_traduzidas:
             tags_para_usar_na_busca = tags_traduzidas
        # Se a IA NÃO retornou tags, mas FOI um pedido de "mais exemplos" (tags e sort iguais)
        elif not tags_traduzidas and offset_para_usar > 0:
             tags_para_usar_na_busca = tags_salvas # Continua usando as tags salvas
        # Se a IA NÃO retornou tags (ex: "Jogos da Steam") e NÃO é "mais exemplos"
        else:
             tags_para_usar_na_busca = [] # Busca será só por plataforma
             
        # Salva o estado ATUAL da busca
        nova_ultima_busca = {
            'tags_ids': tags_para_usar_na_busca, 
            'sort_field': sort_field, 
            'offset': offset_para_usar,
            'seen_ids': seen_ids 
        }
        
        if tags_para_usar_na_busca or plataformas_desejadas:
            # Passa as tags (nomes), sort_field e o NOVO offset para a busca
            jogos_encontrados = services.descobrir_jogos_igdb(
                tags_para_usar_na_busca, 
                sort_field, 
                platforms_filter=plataformas_desejadas,
                offset=offset_para_usar,
                seen_ids=seen_ids
            )
        else:
            nova_ultima_busca = {
                'tags_ids': tags_para_usar_na_busca, 
                'sort_field': sort_field, 
                'offset': offset_para_usar,
                'seen_ids': seen_ids # Mantém o histórico
            }
            response_queue.put(("Por favor, especifique um gênero, tema ou plataforma.", "bot", nova_ultima_busca)); return

        if not jogos_encontrados or (jogos_encontrados and "erro" in jogos_encontrados[0]):
            logging.warning(f"AVISO: Busca não retornou jogos ou encontrou um erro: {jogos_encontrados}")
            # Se não encontrou mais jogos, reseta o offset para a próxima busca
            if offset_para_usar > 0:
                 offset_para_usar = 0 # Reseta o offset se não achou mais
                 logging.info("Não foram encontrados mais jogos com o offset atual. Resetando offset para 0.")
            
            # Mesmo em falha, salva o estado atual
            nova_ultima_busca = {
                'tags_ids': tags_para_usar_na_busca, 
                'sort_field': sort_field, 
                'offset': offset_para_usar,
                'seen_ids': seen_ids # Mantém o histórico
            }
            response_queue.put(("Não encontrei mais jogos com essa combinação de características.", "bot", nova_ultima_busca)); return

        novos_ids_encontrados = {jogo['id'] for jogo in jogos_encontrados}
        seen_ids.update(novos_ids_encontrados)
        
        # Prepara o objeto 'nova_ultima_busca' para ser salvo
        nova_ultima_busca = {
            'tags_ids': tags_para_usar_na_busca, 
            'sort_field': sort_field, 
            'offset': offset_para_usar,
            'seen_ids': seen_ids # Salva o histórico ATUALIZADO
        }
            
        contexto_final = ""
        for jogo in jogos_encontrados:
            devs = [comp['company']['name'] for comp in jogo.get('involved_companies', []) if comp.get('developer')]
            contexto_final += f"### Relatório para: {jogo.get('name', 'N/A')}\n"
            contexto_final += f"Desenvolvedora: {', '.join(devs) or 'Não encontrado'}\n"
            contexto_final += f"Plataformas: {', '.join([p.get('name', '') for p in jogo.get('platforms', [])]) or 'Não encontrado'}\n"
            contexto_final += f"Nota Agregada: {int(jogo.get('aggregated_rating', 0)) if jogo.get('aggregated_rating') else 'N/A'}\n"
            contexto_final += f"Preço Steam: {jogo.get('steam_price', 'N/A')}\n"
            contexto_final += f"Resumo: {jogo.get('summary', 'Não disponível.')}\n\n"

        # --- Geração da Resposta Final ---
        prompt_final =f"""Assuma a personalidade de um especialista em jogos.
        **Tarefa Principal:** Analise os 'Relatórios de Jogo' para responder à 'Última Pergunta do Usuário'. Recomende os 4 melhores jogos.

        **Formato da Resposta (SIGA ESTRITAMENTE):**
        1.  **Parágrafo de Recomendações:** Escreva um parágrafo comparando os jogos. Use %%NOME_JOGO%% para destacar os nomes dos jogos no texto.
        2.  **Fichas Técnicas:** Crie uma ficha para CADA jogo, usando os marcadores:
            - Título: %%TITULO%%Nome do Jogo%%
            - Itens: **Desenvolvedora:** O valor da categoria.
            - Itens: **Plataformas:** O valor da categoria.
            - Itens: **Nota Agregada:** O valor da categoria.
            - Itens: **Preço Steam:** O valor da categoria. (Se for 'N/A', escreva 'Preço não disponível')
        
        **Exemplo de Ficha:**
        %%TITULO%%Nome Exemplo%%
        **Desenvolvedora:** Estúdio Exemplo
        **Plataformas:** PC, Xbox
        **Nota Agregada:** 90
        **Preço Steam:** R$ 49,90

        Contexto (Relatórios de Jogo):
        ---
        {contexto_final}
        ---
        Última Pergunta do Usuário: "{msg_usuario}"
        """
        resposta_final = modelo_ia.generate_content(prompt_final)
        response_queue.put((resposta_final.text, "bot", nova_ultima_busca))

    except Exception as e:
        logging.error(f"--- ERRO NO PROCESSAMENTO EM BACKGROUND ---\n{e}\n--- FIM DO ERRO ---")
        response_queue.put(("Ocorreu um erro complexo durante o processamento.", "bot", None))
    finally:
        if db_conn:
            db_conn.close()
            logging.info("INFO: Conexão com o banco de dados da thread foi fechada.")