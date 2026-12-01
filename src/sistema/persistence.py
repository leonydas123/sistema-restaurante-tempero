import sqlite3
import pandas as pd
import json
from datetime import date
from pathlib import Path

DB_FILE = "restaurante.db"
DATA_DIR = Path(__file__).parent.parent.parent / "data"
JSON_FILE = DATA_DIR / "dados_iniciais.json"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def carregar_dados_iniciais_json():
    if JSON_FILE.exists():
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "carnes": ["Panelada", "Assado de Panela", "Costela", "Chambaril", "Frango Grelhado", "Peixe Frito"],
        "tipos_arroz": ["Arroz com feijão de caldo", "Arroz misturado / arroz baião", "Sem feijão"],
        "acompanhamentos_padrao": ["Salada", "Macarrão", "Farofa"],
        "preco_marmita": 20.00,
        "precos_sucos": {
            "Acerola - Copo (300 ml)": 7.00,
            "Acerola - Jarra (1 L)": 14.00,
            "Cajá - Copo (300 ml)": 9.00,
            "Cajá - Jarra (1 L)": 18.00,
            "Maracujá - Copo (300 ml)": 10.00,
            "Maracujá - Jarra (1 L)": 20.00
        }
    }

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configuracoes (
            chave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS estoque (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT,
            categoria TEXT,
            subcategoria TEXT DEFAULT 'Refrigerante',
            qtd REAL,
            unidade TEXT,
            preco_unitario REAL DEFAULT 5.00,
            consumo_por_marmita REAL DEFAULT 0.0,
            data TEXT,
            ordem INTEGER DEFAULT 99,
            imagem_path TEXT DEFAULT ''
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT,
            cliente TEXT,
            telefone TEXT,
            horario_retirada TEXT,
            pedido TEXT,
            total REAL,
            pagamento TEXT,
            nota_info TEXT,
            estado TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimentacoes_caixa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_hora TEXT,
            tipo TEXT,
            valor REAL,
            descricao TEXT,
            categoria TEXT
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM configuracoes")
    if cursor.fetchone()[0] == 0:
        dados = carregar_dados_iniciais_json()
        menu_padrao = {
            "carnes": dados["carnes"],
            "tipos_arroz": dados["tipos_arroz"],
            "acompanhamentos_padrao": dados["acompanhamentos_padrao"],
            "preco_marmita": dados["preco_marmita"]
        }
        cursor.execute("INSERT INTO configuracoes VALUES ('menu_diario', ?)", (json.dumps(menu_padrao),))
        cursor.execute("INSERT INTO configuracoes VALUES ('precos_sucos', ?)", (json.dumps(dados["precos_sucos"]),))

    cursor.execute("SELECT COUNT(*) FROM estoque")
    if cursor.fetchone()[0] == 0:
        itens_padrao = [
            ("Coca Cola Lata 300ml", "Bebidas", "Refrigerante", 15.0, "UN", 6.00, 0.0, str(date.today()), 1, ""),
            ("Fanta Lata 300ml", "Bebidas", "Refrigerante", 20.0, "UN", 6.00, 0.0, str(date.today()), 2, ""),
            ("Água Mineral 500ml", "Bebidas", "Outros", 30.0, "UN", 4.00, 0.0, str(date.today()), 3, "")
        ]
        cursor.executemany(
            "INSERT INTO estoque (item, categoria, subcategoria, qtd, unidade, preco_unitario, consumo_por_marmita, data, ordem, imagem_path) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            itens_padrao
        )

    conn.commit()
    conn.close()

def carregar_config(chave):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT valor FROM configuracoes WHERE chave = ?", (chave,))
    row = cursor.fetchone()
    conn.close()
    return json.loads(row["valor"]) if row else {}

def salvar_config(chave, dados):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES (?, ?)", (chave, json.dumps(dados)))
    conn.commit()
    conn.close()

def carregar_estoque():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM estoque ORDER BY ordem ASC, id DESC", conn)
    conn.close()
    return df.to_dict("records")

def baixar_estoque_item(nome_item, qtd_baixar):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, qtd FROM estoque WHERE LOWER(item) LIKE ?", (f"%{nome_item.lower()}%",))
    row = cursor.fetchone()
    if row:
        nova_qtd = max(0.0, float(row["qtd"]) - float(qtd_baixar))
        cursor.execute("UPDATE estoque SET qtd = ? WHERE id = ?", (nova_qtd, row["id"]))
        conn.commit()
    conn.close()

def salvar_pedido_db(pedido_obj, pagamento: str, nota_info: str = "Não"):
    conn = get_db_connection()
    cursor = conn.cursor()
    resumo_itens = " | ".join([f"{e['quantidade']}x {e['item'].nome}" for e in pedido_obj.itens])
    total = pedido_obj.calcular_total()
    
    cursor.execute("""
        INSERT INTO pedidos (data, cliente, telefone, horario_retirada, pedido, total, pagamento, nota_info, estado)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        str(date.today()),
        pedido_obj.cliente.nome,
        pedido_obj.cliente.telefone,
        pedido_obj.horario_retirada,
        resumo_itens,
        total,
        pagamento,
        nota_info,
        pedido_obj.status
    ))
    conn.commit()
    conn.close()

def carregar_pedidos():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM pedidos ORDER BY id DESC", conn)
    conn.close()
    return df.to_dict("records")

def atualizar_status_pedido(id_ped: int, novo_estado: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE pedidos SET estado = ? WHERE id = ?", (novo_estado, id_ped))
    conn.commit()
    conn.close()

def registrar_movimentacao_caixa(mov):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO movimentacoes_caixa (data_hora, tipo, valor, descricao, categoria)
        VALUES (?, ?, ?, ?, ?)
    """, (mov.data_hora, mov.tipo, mov.valor, mov.descricao, mov.categoria))
    conn.commit()
    conn.close()

def carregar_movimentacoes_caixa():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM movimentacoes_caixa ORDER BY id DESC", conn)
    conn.close()
    return df.to_dict("records")
