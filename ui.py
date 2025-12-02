# Arquivo: ui.py (COM AUTO-UPDATE)

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, Menu
import sqlite3
import hashlib
from pathlib import Path
import threading
from queue import Queue, Empty
import sv_ttk
import logging
import queue
import webbrowser
from io import BytesIO
import requests
from PIL import Image, ImageTk

import services
import chatbot

caminho_base = Path(__file__).resolve().parent

FONTS = {
    "main": ("Segoe UI", 11),
    "main_bold": ("Segoe UI", 11, "bold"),
    "title": ("Segoe UI", 16, "bold"),
    "subtitle": ("Segoe UI", 12),
    "log": ("Consolas", 9),
    "card_title": ("Segoe UI", 12, "bold"),
    "card_price_old": ("Segoe UI", 10, "overstrike"),
    "card_free": ("Segoe UI", 10, "bold"),
    "card_meta": ("Segoe UI", 9)
}

# --- Configuração de Log Global ---
log_queue = queue.Queue()

class QueueHandler(logging.Handler):
    def emit(self, record):
        log_entry = self.format(record)
        log_queue.put(log_entry)

queue_handler = QueueHandler()
queue_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S'))
logger = logging.getLogger()
logger.addHandler(queue_handler)
logger.setLevel(logging.DEBUG)

# --- Janela de Log Separada ---
class LogWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Logs do Sistema")
        self.geometry("700x400")
        self.protocol("WM_DELETE_WINDOW", self.withdraw)
        
        self.log_text = scrolledtext.ScrolledText(self, state='disabled', wrap=tk.WORD, font=FONTS["log"])
        self.log_text.pack(expand=True, fill='both', padx=5, pady=5)
        
        self.log_text.tag_config("INFO", foreground="#51a7f9")
        self.log_text.tag_config("DEBUG", foreground="gray")
        self.log_text.tag_config("WARNING", foreground="yellow")
        self.log_text.tag_config("ERROR", foreground="#ff6b6b")

    def display(self, record):
        self.log_text.configure(state='normal')
        tag = "INFO"
        if "DEBUG" in record: tag = "DEBUG"
        elif "WARNING" in record: tag = "WARNING"
        elif "ERROR" in record: tag = "ERROR"
        
        self.log_text.insert(tk.END, record + '\n', tag)
        self.log_text.configure(state='disabled')
        self.log_text.yview(tk.END)

# --- Funções Auxiliares ---
def carregar_imagem_url(url, tamanho=(100, 133)):
    if not url: return None
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        img_data = BytesIO(response.content)
        pil_img = Image.open(img_data)
        pil_img = pil_img.resize(tamanho, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(pil_img)
    except Exception:
        return None

def centralizar_janela(janela, largura, altura):
    janela.update_idletasks()
    x = (janela.winfo_screenwidth() // 2) - (largura // 2)
    y = (janela.winfo_screenheight() // 2) - (altura // 2)
    janela.geometry(f"{largura}x{altura}+{x}+{y}")

# --- Aplicação Principal ---
class ChatbotApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Chatbot de Recomendação de Jogos")
        centralizar_janela(self.root, 950, 700)
        
        # --- VERSÃO ATUAL DO SEU APP ---
        self.VERSAO_ATUAL = "1.0.0" 
        # -------------------------------

        sv_ttk.set_theme("dark")
        self.tema_atual = "dark"

        self.modelo_ia = services.configurar_e_obter_modelo_ia()
        self.db_conn = self.configurar_banco_de_dados()
        
        self.response_queue = Queue()
        self.historico_conversa = []
        self.ultima_busca = {}

        self.log_window = LogWindow(self.root)
        self.log_window.withdraw()

        self.container = tk.Frame(root)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for F in (TelaLogin, TelaCadastro, TelaSucesso, TelaChat):
            frame = F(self.container, self)
            self.frames[F] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.mostrar_tela(TelaLogin)
        self.processar_logs()
        self.processar_respostas_backend()
        
        # --- CHAMA A VERIFICAÇÃO DE UPDATE AO INICIAR ---
        self.checar_updates_inicio()

    def checar_updates_inicio(self):
        """Verifica se há atualizações em background."""
        def verificar():
            # Chama a função no services.py
            tem_update, nova_versao, link = services.verificar_atualizacao(self.VERSAO_ATUAL)
            
            if tem_update:
                # Se tiver update, agenda o aviso na tela principal
                self.root.after(0, lambda: self.mostrar_aviso_update(nova_versao, link))
        
        threading.Thread(target=verificar, daemon=True).start()

    def mostrar_aviso_update(self, nova_versao, link):
        """Exibe o popup de atualização."""
        resposta = messagebox.askyesno(
            "Nova Atualização Disponível!",
            f"Uma nova versão ({nova_versao}) do Chatbot está disponível!\n\n"
            f"Sua versão atual: {self.VERSAO_ATUAL}\n\n"
            "Deseja baixar a atualização agora?"
        )
        
        if resposta:
            webbrowser.open(link)

    def mostrar_tela(self, classe_frame):
        frame = self.frames[classe_frame]
        frame.tkraise()
        if classe_frame == TelaChat:
             frame.entry_input.focus_set()

    def show_log_window(self):
        self.log_window.deiconify()
        self.log_window.lift()

    def processar_logs(self):
        while not log_queue.empty():
            try:
                record = log_queue.get_nowait()
                self.log_window.display(record)
            except queue.Empty: pass
        self.root.after(100, self.processar_logs)

    def processar_respostas_backend(self):
        try:
            resposta, tag, nova_ultima_busca = self.response_queue.get_nowait()
            if nova_ultima_busca is not None:
                self.ultima_busca = nova_ultima_busca
            
            if TelaChat in self.frames:
                self.frames[TelaChat].receber_resposta_bot(resposta, tag)
        except Empty: pass
        finally:
            self.root.after(100, self.processar_respostas_backend)
            
    def alternar_tema(self):
        if self.tema_atual == "dark":
            sv_ttk.set_theme("light")
            self.tema_atual = "light"
        else:
            sv_ttk.set_theme("dark")
            self.tema_atual = "dark"

    def configurar_banco_de_dados(self):
        conn = sqlite3.connect(caminho_base / "usuarios.db")
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY, usuario TEXT UNIQUE, senha_hash TEXT)")
        conn.commit()
        return conn

# --- Telas ---
class TelaLogin(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        painel = ttk.Frame(self)
        painel.place(relx=0.5, rely=0.5, anchor="center")
        
        ttk.Label(painel, text="Login", font=FONTS["title"]).pack(pady=20)
        
        ttk.Label(painel, text="Usuário:", font=FONTS["main"]).pack(anchor="w")
        self.entry_user = ttk.Entry(painel, font=FONTS["main"])
        self.entry_user.pack(fill="x", pady=5)
        
        ttk.Label(painel, text="Senha:", font=FONTS["main"]).pack(anchor="w")
        self.entry_pass = ttk.Entry(painel, show="*", font=FONTS["main"])
        self.entry_pass.pack(fill="x", pady=5)
        
        ttk.Button(painel, text="Entrar", command=self.login, style="Accent.TButton").pack(fill="x", pady=20)
        ttk.Button(painel, text="Criar Conta", command=lambda: controller.mostrar_tela(TelaCadastro)).pack(fill="x")

    def login(self):
        user = self.entry_user.get()
        pwd = self.entry_pass.get()
        if not user or not pwd: return
        cursor = self.controller.db_conn.cursor()
        cursor.execute("SELECT senha_hash FROM usuarios WHERE usuario=?", (user,))
        res = cursor.fetchone()
        if res and res[0] == hashlib.sha256(pwd.encode()).hexdigest():
            self.controller.mostrar_tela(TelaChat)
        else: messagebox.showerror("Erro", "Inválido")

class TelaCadastro(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        painel = ttk.Frame(self)
        painel.place(relx=0.5, rely=0.5, anchor="center")
        
        ttk.Label(painel, text="Cadastro", font=FONTS["title"]).pack(pady=20)
        
        ttk.Label(painel, text="Novo Usuário:", font=FONTS["main"]).pack(anchor="w")
        self.entry_user = ttk.Entry(painel, font=FONTS["main"]) 
        self.entry_user.pack(fill="x", pady=5)
        
        ttk.Label(painel, text="Nova Senha:", font=FONTS["main"]).pack(anchor="w")
        self.entry_pass = ttk.Entry(painel, show="*", font=FONTS["main"])
        self.entry_pass.pack(fill="x", pady=5)
        
        ttk.Button(painel, text="Cadastrar", command=self.cadastrar, style="Accent.TButton").pack(fill="x", pady=20)
        ttk.Button(painel, text="Voltar", command=lambda: controller.mostrar_tela(TelaLogin)).pack(fill="x")

    def cadastrar(self):
        user = self.entry_user.get()
        pwd = self.entry_pass.get()
        if not user or not pwd: return
        try:
            cursor = self.controller.db_conn.cursor()
            hash_pwd = hashlib.sha256(pwd.encode()).hexdigest()
            cursor.execute("INSERT INTO usuarios (usuario, senha_hash) VALUES (?, ?)", (user, hash_pwd))
            self.controller.db_conn.commit()
            self.controller.mostrar_tela(TelaSucesso)
        except sqlite3.IntegrityError:
            messagebox.showerror("Erro", "Usuário já existe!")

class TelaSucesso(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        painel = ttk.Frame(self)
        painel.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(painel, text="Conta Criada!", font=FONTS["title"], foreground="#00ff00").pack(pady=20)
        ttk.Button(painel, text="Ir para Login", command=lambda: controller.mostrar_tela(TelaLogin), style="Accent.TButton").pack(fill="x")

class TelaChat(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.image_cache = []

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._criar_cabecalho()
        self._criar_area_chat()

    def _criar_cabecalho(self):
        header = ttk.Frame(self, padding="10 10 10 0")
        header.grid(row=0, column=0, sticky="ew")
        
        btn_log = ttk.Button(header, text="Ver Logs", command=self.controller.show_log_window)
        btn_log.pack(side="left", padx=(0, 10))
        
        ttk.Label(header, text="Chat de Recomendação", font=FONTS["title"]).pack(side="left")
        
        btn_container = ttk.Frame(header)
        btn_container.pack(side="right")
        
        btn_promo = ttk.Button(btn_container, text="🎁 Promoções", style="Accent.TButton", command=self.abrir_promocoes)
        btn_promo.pack(side="left", padx=(0, 10))
        
        btn_theme = ttk.Button(btn_container, text="Tema", command=self.controller.alternar_tema)
        btn_theme.pack(side="left", padx=(0, 10))

        btn_sair = ttk.Button(btn_container, text="Sair", command=lambda: self.controller.mostrar_tela(TelaLogin))
        btn_sair.pack(side="right")

    def _criar_area_chat(self):
        chat_frame = ttk.Frame(self, padding="10")
        chat_frame.grid(row=1, column=0, sticky="nsew")
        chat_frame.rowconfigure(0, weight=1)
        chat_frame.columnconfigure(0, weight=1)

        self.chat_text = tk.Text(chat_frame, wrap="word", state="disabled", font=FONTS["main"], bd=0, highlightthickness=0, padx=10, pady=10)
        scroll = ttk.Scrollbar(chat_frame, orient="vertical", command=self.chat_text.yview)
        self.chat_text.configure(yscrollcommand=scroll.set)
        
        self.chat_text.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=(0, 10))
        scroll.grid(row=0, column=1, sticky="ns", pady=(0, 10))

        self.chat_text.tag_config("user", foreground="#4a90e2", font=FONTS["main_bold"], justify="right")
        self.chat_text.tag_config("bot", foreground="#a3d977", font=FONTS["main_bold"])
        self.chat_text.tag_config("game_title", foreground="#ffd700", font=("Segoe UI", 14, "bold"), spacing3=5)
        self.chat_text.tag_config("label", foreground="#888888", font=FONTS["main_bold"])
        self.chat_text.tag_config("sep", foreground="#505050", justify="center")

        input_frame = ttk.Frame(chat_frame)
        input_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
        
        self.entry_input = ttk.Entry(input_frame, font=FONTS["main"])
        self.entry_input.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.entry_input.bind("<Return>", self.enviar_mensagem)
        
        ttk.Button(input_frame, text="Enviar", command=self.enviar_mensagem, style="Accent.TButton").pack(side="right")

    def enviar_mensagem(self, event=None):
        msg = self.entry_input.get().strip()
        if not msg: return
        
        self._inserir_no_chat(f"\nVocê: {msg}\n", "user")
        self._inserir_no_chat(f"\nBot: Pesquisando...\n", "bot")
        self.entry_input.delete(0, tk.END)
        
        self.controller.historico_conversa.append({"role": "user", "parts": [msg]})
        threading.Thread(target=self.run_backend, args=(msg,), daemon=True).start()

    def run_backend(self, msg):
        chatbot.processar_mensagem_chatbot(
            msg, 
            self.controller.modelo_ia, 
            self.controller.response_queue, 
            self.controller.historico_conversa, 
            self.controller.ultima_busca
        )

    def receber_resposta_bot(self, resposta, tag):
        self.chat_text.configure(state="normal")
        self.chat_text.delete("end-2l", "end-1c")

        self._inserir_no_chat("\nBot:\n", "bot")
        
        if "%%TITULO%%" in resposta:
            partes = resposta.split("%%TITULO%%")
            texto_intro = partes[0]
            if "%%" in texto_intro:
                fragmentos = texto_intro.split("%%")
                for i, texto in enumerate(fragmentos):
                    if i % 2 == 1: self._inserir_no_chat(texto, "game_title")
                    else: self._inserir_no_chat(texto)
                self._inserir_no_chat("\n")
            else: self._inserir_no_chat(texto_intro + "\n")

            for parte in partes[1:]:
                linhas = parte.strip().split('\n')
                self._inserir_no_chat(f"\n🎮 {linhas[0].replace('%%', '')}\n", "game_title")
                for linha in linhas[1:]:
                    if ":" in linha:
                        l, v = linha.split(":", 1)
                        self._inserir_no_chat(f"{l}:", "label")
                        self._inserir_no_chat(f"{v}\n")
                    else: self._inserir_no_chat(f"{linha}\n")
                self._inserir_no_chat("_"*30 + "\n", "sep")
        else:
            self._inserir_no_chat(f"{resposta}\n")
            
        if tag == "bot":
            self.controller.historico_conversa.append({"role": "model", "parts": [resposta]})

    def _inserir_no_chat(self, texto, tag=None):
        self.chat_text.configure(state="normal")
        self.chat_text.insert(tk.END, texto, tag)
        self.chat_text.see(tk.END)
        self.chat_text.configure(state="disabled")

    # --- Janela de Promoções ---
    def abrir_promocoes(self):
        win = tk.Toplevel(self)
        win.title("Jogos Grátis (PC)")
        centralizar_janela(win, 600, 800)
        
        style = ttk.Style()
        style.configure("Card.TFrame", background="#2b2d31", relief="flat")
        
        canvas = tk.Canvas(win, bd=0, highlightthickness=0, bg="#313338")
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style="Card.TFrame")
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        win.protocol("WM_DELETE_WINDOW", lambda: (canvas.unbind_all("<MouseWheel>"), win.destroy()))

        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window_id, width=e.width))
        window_id = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        ttk.Label(scrollable_frame, text="Buscando ofertas...", font=FONTS["subtitle"], background="#2b2d31").pack(pady=20)

        def criar_card(parent, game):
            card = tk.Frame(parent, bg="#202225", padx=10, pady=10)
            card.pack(fill="x", padx=15, pady=5)
            card.columnconfigure(1, weight=1)

            img = carregar_imagem_url(game['imagem_url'], tamanho=(90, 120))
            if img:
                self.image_cache.append(img)
                lbl_img = tk.Label(card, image=img, bg="#202225")
                lbl_img.grid(row=0, column=0, rowspan=3, padx=(0, 10), sticky="n")

            tk.Label(card, text=game['titulo'], font=FONTS["card_title"], fg="white", bg="#202225", anchor="w", wraplength=400).grid(row=0, column=1, sticky="w")
            
            info_frame = tk.Frame(card, bg="#202225")
            info_frame.grid(row=1, column=1, sticky="w", pady=2)
            
            val = game['valor_original']
            if val and val != "N/A":
                tk.Label(info_frame, text=val, font=FONTS["card_price_old"], fg="#909090", bg="#202225").pack(side="left")
                tk.Label(info_frame, text=" ➔ ", font=FONTS["card_meta"], fg="#909090", bg="#202225").pack(side="left")
            
            tk.Label(info_frame, text="GRÁTIS 🔥", font=FONTS["card_free"], fg="#43b581", bg="#202225").pack(side="left")
            tk.Label(info_frame, text=f" • {game['plataformas']}", font=FONTS["card_meta"], fg="#b9bbbe", bg="#202225").pack(side="left")

            link = game['link']
            if link:
                btn = ttk.Button(card, text="Resgatar Oferta ↗", style="Accent.TButton", cursor="hand2")
                btn.configure(command=lambda l=link: webbrowser.open(l))
                btn.grid(row=2, column=1, sticky="e", pady=(5,0))

        def carregar():
            giveaways = services.buscar_giveaways_agora()
            def update_ui():
                for widget in scrollable_frame.winfo_children(): widget.destroy()
                self.image_cache = []
                if not giveaways:
                    tk.Label(scrollable_frame, text="Nenhuma oferta encontrada.", bg="#2b2d31", fg="white").pack(pady=20)
                    return
                for game in giveaways: criar_card(scrollable_frame, game)
            self.controller.root.after(0, update_ui)
            
        threading.Thread(target=carregar, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = ChatbotApp(root)
    root.mainloop()