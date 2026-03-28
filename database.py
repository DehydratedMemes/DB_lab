import sqlite3
import pandas as pd
import shutil
from datetime import datetime, date

DB_NAME = 'inventario.db'

def get_connection():
    return sqlite3.connect(DB_NAME)

def inicializar_tablas_auditoria():
    conn = get_connection()
    # Tabla para el historial de auditorías físicas
    conn.execute('''
        CREATE TABLE IF NOT EXISTS auditorias_fisicas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reactivo_id INTEGER,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
            usuario TEXT,
            stock_real INTEGER,
            ubicacion_ok BOOLEAN,
            discrepancia TEXT
        )
    ''')
    # Tabla para controlar el progreso del ciclo actual
    conn.execute('''
        CREATE TABLE IF NOT EXISTS progreso_auditoria (
            reactivo_id INTEGER PRIMARY KEY,
            completado BOOLEAN DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def obtener_pendientes_auditoria(limite=5):
    """Obtiene una lista de reactivos que no han sido auditados en el ciclo actual."""
    inicializar_tablas_auditoria()
    conn = get_connection()
    
    # Sincronizar tabla de progreso con reactivos existentes
    conn.execute('''
        INSERT OR IGNORE INTO progreso_auditoria (reactivo_id)
        SELECT id FROM reactivos WHERE Botellas > 0
    ''')
    conn.commit()
    
    # Consultar pendientes
    df = pd.read_sql_query(f'''
        SELECT r.id, r.Letra, r.Numeral, r.Nombre, r.Area, r.Anaquel, r.Botellas
        FROM reactivos r
        JOIN progreso_auditoria p ON r.id = p.reactivo_id
        WHERE p.completado = 0
        LIMIT {limite}
    ''', conn)
    conn.close()
    return df

def registrar_resultado_auditoria(rid, usuario, stock_real, ubi_ok, obs):
    conn = get_connection()
    conn.execute('''
        INSERT INTO auditorias_fisicas (reactivo_id, usuario, stock_real, ubicacion_ok, discrepancia)
        VALUES (?, ?, ?, ?, ?)
    ''', (rid, usuario, stock_real, ubi_ok, obs))
    
    conn.execute('UPDATE progreso_auditoria SET completado = 1 WHERE reactivo_id = ?', (rid,))
    conn.commit()
    
    # Verificar si se terminó el ciclo
    pendientes = conn.execute('SELECT COUNT(*) FROM progreso_auditoria WHERE completado = 0').fetchone()[0]
    if pendientes == 0:
        conn.execute('UPDATE progreso_auditoria SET completado = 0') # Reset ciclo
        conn.commit()
        reset = True
    else:
        reset = False
    conn.close()
    return reset

def obtener_estadisticas_auditoria():
    conn = get_connection()
    total = conn.execute('SELECT COUNT(*) FROM progreso_auditoria').fetchone()[0]
    hechos = conn.execute('SELECT COUNT(*) FROM progreso_auditoria WHERE completado = 1').fetchone()[0]
    conn.close()
    return hechos, total

# --- FUNCIONES ANTERIORES (Preservadas) ---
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

def insertar_historial(reactivo_id, cas_rn, campo, viejo, nuevo, usuario):
    conn = get_connection(); cursor = conn.cursor()
    cursor.execute("""INSERT INTO historial_cambios (reactivo_id, cas_rn, campo_modificado, valor_anterior, valor_nuevo, usuario)
                      VALUES (?, ?, ?, ?, ?, ?)""", (reactivo_id, cas_rn, str(campo), str(viejo), str(nuevo), usuario))
    conn.commit(); conn.close()

def crear_backup():
    filename = f"backup_{datetime.now().strftime('%Y%m%d_%H%M')}.db"
    shutil.copy(DB_NAME, filename)
    return filename

def formatear_id(letra, numeral):
    return f"{letra.upper()}-{str(numeral).zfill(3)}"
