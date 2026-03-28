import sqlite3
import pandas as pd
import shutil
from datetime import datetime, date

DB_NAME = 'inventario.db'

def get_connection():
    return sqlite3.connect(DB_NAME)

def inicializar_tablas_auditoria():
    conn = get_connection()
    # Asegurar tabla maestra de bitácora con todas las columnas
    conn.execute('''
        CREATE TABLE IF NOT EXISTS auditorias_fisicas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reactivo_id INTEGER,
            full_id TEXT,
            nombre_reactivo TEXT,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
            usuario TEXT,
            stock_real INTEGER,
            stock_sistema INTEGER,
            ubicacion_ok BOOLEAN,
            comentarios TEXT,
            incidencia BOOLEAN DEFAULT 0
        )
    ''')
    # Asegurar tabla de progreso
    conn.execute('''
        CREATE TABLE IF NOT EXISTS progreso_auditoria (
            reactivo_id INTEGER PRIMARY KEY,
            completado BOOLEAN DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def obtener_pendientes_auditoria(limite=3):
    inicializar_tablas_auditoria()
    conn = get_connection()
    # Sincronizar reactivos con tabla de progreso
    conn.execute('INSERT OR IGNORE INTO progreso_auditoria (reactivo_id) SELECT id FROM reactivos')
    conn.commit()
    df = pd.read_sql_query(f'''
        SELECT r.* FROM reactivos r
        JOIN progreso_auditoria p ON r.id = p.reactivo_id
        WHERE p.completado = 0 LIMIT {limite}
    ''', conn)
    conn.close()
    return df

def registrar_auditoria_completa(r_id, full_id, nombre, usuario, s_real, s_sist, ubi_ok, obs):
    conn = get_connection()
    incidencia = 1 if (int(s_real) != int(s_sist) or not ubi_ok) else 0
    conn.execute('''
        INSERT INTO auditorias_fisicas (reactivo_id, full_id, nombre_reactivo, usuario, stock_real, stock_sistema, ubicacion_ok, comentarios, incidencia)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (r_id, full_id, nombre, usuario, s_real, s_sist, ubi_ok, obs, incidencia))
    conn.execute('UPDATE progreso_auditoria SET completado = 1 WHERE reactivo_id = ?', (r_id,))
    conn.commit()
    conn.close()

def obtener_bitacora_auditoria():
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM auditorias_fisicas ORDER BY fecha DESC", conn)
    conn.close()
    return df

def obtener_valores_unicos(columna):
    try:
        conn = get_connection()
        res = [r[0] for r in conn.execute(f"SELECT DISTINCT {columna} FROM reactivos WHERE {columna} IS NOT NULL").fetchall()]
        conn.close()
        return sorted(res)
    except: return []

def obtener_siguiente_numeral(letra):
    if not letra: return 1
    try:
        conn = get_connection()
        res = conn.execute("SELECT MAX(Numeral) FROM reactivos WHERE Letra = ?", (letra.upper(),)).fetchone()
        conn.close()
        if res and res[0] is not None:
            return int(res[0]) + 1
    except: pass
    return 1

def crear_backup():
    f = f"backup_{datetime.now().strftime('%Y%m%d_%H%M')}.db"
    shutil.copy(DB_NAME, f)
    return f

def obtener_estadisticas_auditoria():
    conn = get_connection()
    t = conn.execute("SELECT COUNT(*) FROM progreso_auditoria").fetchone()[0]
    h = conn.execute("SELECT COUNT(*) FROM progreso_auditoria WHERE completado = 1").fetchone()[0]
    conn.close()
    return h, t
