import json
import os
import sqlite3

# Pega o caminho do bot
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Cria uma pasta chamada 'data' (O Python vira dono dela e tem permissão TOTAL)
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# O banco vai ficar guardado dentro da pasta 'data'
DB_NAME = os.path.join(DATA_DIR, "loja.db")


def get_connection():
    # Usa o modo URI para forçar o SQLite a abrir em modo Read-Write-Create (rwc)
    conn = sqlite3.connect(
        f"file:{DB_NAME}?mode=rwc", 
        uri=True, 
        timeout=30.0, 
        check_same_thread=False
    )
    return conn


def init_db():
    """Inicializa a tabela do banco de dados."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            shop_key TEXT,
            key TEXT,
            value TEXT,
            PRIMARY KEY (shop_key, key)
        )
    """
    )
    conn.commit()
    conn.close()


def set_setting(shop_key, key, value):
    """Salva uma configuração no banco."""
    conn = get_connection()
    cursor = conn.cursor()

    serialized_value = json.dumps(value)

    cursor.execute(
        """
        INSERT OR REPLACE INTO settings (shop_key, key, value) 
        VALUES (?, ?, ?)
    """,
        (str(shop_key), str(key), serialized_value),
    )

    conn.commit()
    conn.close()


def get_settings(shop_key, key=None):
    """Busca configurações no banco."""
    conn = get_connection()
    cursor = conn.cursor()

    if key:
        cursor.execute(
            "SELECT value FROM settings WHERE shop_key = ? AND key = ?",
            (str(shop_key), str(key)),
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            try:
                return json.loads(row[0])
            except Exception:
                return row[0]
        return None
    else:
        cursor.execute(
            "SELECT key, value FROM settings WHERE shop_key = ?",
            (str(shop_key),),
        )
        rows = cursor.fetchall()
        conn.close()

        result = {}
        for k, v in rows:
            try:
                result[k] = json.loads(v)
            except Exception:
                result[k] = v

        return result