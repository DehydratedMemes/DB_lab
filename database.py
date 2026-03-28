import sqlite3
import pandas as pd
import shutil
from datetime import datetime, date

DB_NAME = 'inventario.db'

def get_connection():
    return sqlite3.connect(DB_NAME)

def obtener_valores_unicos(columna):
    try:
        conn = get_connection(); cursor = conn.cursor()
        cursor.execute(f"SELECT DISTINCT {columna} FROM reactivos WHERE {columna} IS NOT NULL AND {columna} != ''")
        res = [r[0] for r in cursor.fetchall()]; conn.close()
        return sorted(res)
    except: return []

def obtener_siguiente_numeral(letra):
    if not letra: return 1
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("SELECT MAX(Numeral) FROM reactivos WHERE Letra = ?", (letra.upper(),))
    res = cursor.fetchone(); conn.close()
    return (res[0] + 1) if res[0] is not None else 1

def formatear_id(letra, numeral):
    """Devuelve un ID estandarizado tipo A-017."""
    return f"{letra.upper()}-{str(numeral).zfill(3)}"

def insertar_historial(reactivo_id, cas_rn, campo, viejo, nuevo, usuario):
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("""INSERT INTO historial_cambios (reactivo_id, cas_rn, campo_modificado, valor_anterior, valor_nuevo, usuario)
                      VALUES (?, ?, ?, ?, ?, ?)""", (reactivo_id, cas_rn, str(campo), str(viejo), str(nuevo), usuario))
    conn.commit(); conn.close()

def crear_backup():
    filename = f"backup_{datetime.now().strftime('%Y%m%d_%H%M')}.db"
    shutil.copy(DB_NAME, filename)
    return filename
