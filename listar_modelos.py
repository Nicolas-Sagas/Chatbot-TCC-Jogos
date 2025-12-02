# listar_modelos.py
import google.generativeai as genai
import os
from dotenv import load_dotenv

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv()

# Pega a chave da API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    print("Erro: A chave GEMINI_API_KEY não foi encontrada no seu arquivo .env")
else:
    try:
        # Configura a API
        genai.configure(api_key=GEMINI_API_KEY)

        print("\n--- Modelos de IA Disponíveis para sua Chave ---")
        
        # Itera sobre a lista de modelos e imprime os nomes
        for m in genai.list_models():
            # Verifica se o modelo suporta o método que estamos usando ('generateContent')
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")

        print("\n-------------------------------------------------")
        print("Copie um dos nomes da lista acima e cole no seu arquivo services.py.")
        print("Um nome comum e estável é 'models/gemini-pro'.")

    except Exception as e:
        print(f"Ocorreu um erro ao tentar listar os modelos: {e}")