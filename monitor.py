
import os
import json
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import tkinter as tk
from tkinter import ttk, filedialog, simpledialog, messagebox
from datetime import datetime, timedelta
import threading

ARQUIVO_JSON = "monitoramento.json"

if os.path.exists(ARQUIVO_JSON):
    with open(ARQUIVO_JSON, "r", encoding="utf-8") as f:
        ARQUIVOS_PARA_MONITORAR = json.load(f)
else:
    ARQUIVOS_PARA_MONITORAR = {}

arquivos_treeview_ids = {}
treeview = None
root = None

class MyEventHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if not event.is_directory:
            caminho_completo = event.src_path
            for responsavel, arquivos in ARQUIVOS_PARA_MONITORAR.items():
                if caminho_completo in arquivos:
                    root.after(0, atualizar_linha_tabela, caminho_completo)

def get_status_bola(data_modificacao):
    hoje = datetime.now().date()
    ontem = hoje - timedelta(days=1)
    data_arquivo = datetime.fromtimestamp(data_modificacao).date()
    return "✔" if data_arquivo > ontem else "❌"

def atualizar_linha_tabela(caminho_completo):
    if caminho_completo in arquivos_treeview_ids:
        data_modificacao_timestamp = os.path.getmtime(caminho_completo)
        data_modificacao_formatada = datetime.fromtimestamp(data_modificacao_timestamp).strftime("%d/%m/%Y %H:%M:%S")
        status = get_status_bola(data_modificacao_timestamp)
        item_id = arquivos_treeview_ids[caminho_completo]
        treeview.item(item_id, values=(os.path.basename(caminho_completo), data_modificacao_formatada, os.path.dirname(caminho_completo), status))

def iniciar_monitoramento():
    event_handler = MyEventHandler()
    observer = Observer()
    diretorios = set()
    for arquivos in ARQUIVOS_PARA_MONITORAR.values():
        for caminho in arquivos:
            diretorios.add(os.path.dirname(caminho))
    for diretorio in diretorios:
        observer.schedule(event_handler, diretorio, recursive=False)
    observer.start()
    print("Monitoramento iniciado em segundo plano...")

def salvar_json():
    with open(ARQUIVO_JSON, "w", encoding="utf-8") as f:
        json.dump(ARQUIVOS_PARA_MONITORAR, f, indent=4, ensure_ascii=False)

def adicionar_arquivo():
    caminho = filedialog.askopenfilename(title="Selecione o arquivo para monitorar")
    if not caminho:
        return
    responsavel = simpledialog.askstring("Responsável", "Digite o nome do responsável por este arquivo:")
    if not responsavel:
        return
    if responsavel not in ARQUIVOS_PARA_MONITORAR:
        ARQUIVOS_PARA_MONITORAR[responsavel] = []
        pai_id = treeview.insert("", "end", text=responsavel, open=True)
    else:
        pai_id = None
        for item in treeview.get_children():
            if treeview.item(item, "text") == responsavel:
                pai_id = item
                break
    ARQUIVOS_PARA_MONITORAR[responsavel].append(caminho)
    salvar_json()
    try:
        nome_arquivo = os.path.basename(caminho)
        diretorio = os.path.dirname(caminho)
        data_modificacao_timestamp = os.path.getmtime(caminho)
        data_modificacao_formatada = datetime.fromtimestamp(data_modificacao_timestamp).strftime("%d/%m/%Y %H:%M:%S")
        status = get_status_bola(data_modificacao_timestamp)
        item_id = treeview.insert(pai_id, "end", values=(nome_arquivo, data_modificacao_formatada, diretorio, status))
        arquivos_treeview_ids[caminho] = item_id
    except FileNotFoundError:
        item_id = treeview.insert(pai_id, "end", values=(os.path.basename(caminho), "Arquivo não encontrado!", "", "❌"))
        arquivos_treeview_ids[caminho] = item_id

def remover_item():
    item_selecionado = treeview.selection()
    if not item_selecionado:
        messagebox.showwarning("Aviso", "Selecione um item para remover.")
        return

    item_id = item_selecionado[0]
    valores = treeview.item(item_id, "values")
    texto = treeview.item(item_id, "text")

    if valores:
        nome_arquivo = valores[0]
        diretorio = valores[2]
        caminho_completo = os.path.join(diretorio, nome_arquivo)
        for responsavel, arquivos in list(ARQUIVOS_PARA_MONITORAR.items()):
            if caminho_completo in arquivos:
                arquivos.remove(caminho_completo)
                if not arquivos:
                    del ARQUIVOS_PARA_MONITORAR[responsavel]
                break
        treeview.delete(item_id)
        arquivos_treeview_ids.pop(caminho_completo, None)
        salvar_json()
    elif texto:
        responsavel = texto
        if responsavel in ARQUIVOS_PARA_MONITORAR:
            for caminho in ARQUIVOS_PARA_MONITORAR[responsavel]:
                arquivos_treeview_ids.pop(caminho, None)
            del ARQUIVOS_PARA_MONITORAR[responsavel]
            treeview.delete(item_id)
            salvar_json()

def criar_gui():
    global root, treeview
    root = tk.Tk()
    root.title("Monitor de Arquivos por Responsável")
    root.geometry("950x550")
    root.resizable(True, True)

    frame = ttk.Frame(root, padding="10")
    frame.pack(fill="both", expand=True)

    treeview = ttk.Treeview(frame, columns=("Nome", "Modificacao", "Diretorio", "Status"), show="tree headings")
    treeview.heading("Nome", text="Nome do Arquivo")
    treeview.heading("Modificacao", text="Data e Hora de Modificação")
    treeview.heading("Diretorio", text="Diretório do Arquivo")
    treeview.heading("Status", text="Status")
    treeview.column("Nome", width=200)
    treeview.column("Modificacao", width=180)
    treeview.column("Diretorio", width=350)
    treeview.column("Status", width=80, anchor="center")
    treeview.pack(fill="both", expand=True)

    for responsavel, arquivos in ARQUIVOS_PARA_MONITORAR.items():
        pai_id = treeview.insert("", "end", text=responsavel, open=True)
        for caminho in arquivos:
            try:
                nome_arquivo = os.path.basename(caminho)
                diretorio = os.path.dirname(caminho)
                data_modificacao_timestamp = os.path.getmtime(caminho)
                data_modificacao_formatada = datetime.fromtimestamp(data_modificacao_timestamp).strftime("%d/%m/%Y %H:%M:%S")
                status = get_status_bola(data_modificacao_timestamp)
                item_id = treeview.insert(pai_id, "end", values=(nome_arquivo, data_modificacao_formatada, diretorio, status))
                arquivos_treeview_ids[caminho] = item_id
            except FileNotFoundError:
                item_id = treeview.insert(pai_id, "end", values=(os.path.basename(caminho), "Arquivo não encontrado!", "", "❌"))
                arquivos_treeview_ids[caminho] = item_id

    botoes_frame = ttk.Frame(root)
    botoes_frame.pack(pady=10)

    botao_adicionar = ttk.Button(botoes_frame, text="Adicionar Novo Arquivo", command=adicionar_arquivo)
    botao_adicionar.pack(side="left", padx=10)

    botao_remover = ttk.Button(botoes_frame, text="Remover Selecionado", command=remover_item)
    botao_remover.pack(side="left", padx=10)

    monitor_thread = threading.Thread(target=iniciar_monitoramento)
    monitor_thread.daemon = True
    monitor_thread.start()

    root.mainloop()

if __name__ == "__main__":
    criar_gui()
