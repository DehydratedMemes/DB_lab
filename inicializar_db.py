import sqlite3
import os

DB_NAME = 'inventario.db'

def inicializar_db():
    print(f"Inicializando base de datos en {os.path.abspath(DB_NAME)}...")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tabla principal de reactivos (Esquema REAL v8.6.1)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reactivos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Comentarios TEXT, Letra TEXT, Numeral INTEGER, Nombre TEXT, 
            Area TEXT, Anaquel TEXT, ubicacion_especifica TEXT, Botellas INTEGER, 
            Formula TEXT, PM REAL, SMILES TEXT, CAS_RN TEXT, 
            valor_presentacion REAL, unidad_presentacion TEXT, 
            Clasificacion TEXT, Naturaleza TEXT, 
            codigo_color TEXT, grupo_almacenamiento TEXT,
            Peligro BOOLEAN, Corrosivo BOOLEAN, Toxicidad_especifica BOOLEAN, 
            Toxicidad_aguda BOOLEAN, Flamable BOOLEAN, Oxidante BOOLEAN, 
            Peligro_ambiental BOOLEAN, Explosivo BOOLEAN, Gas_comprimido BOOLEAN, 
            codigos_h TEXT, codigos_p TEXT,
            fecha_ingreso DATE, fecha_caducidad DATE, fecha_apertura DATE, 
            uso_frecuente BOOLEAN DEFAULT 0, Link_MSDS TEXT, cid_pubchem TEXT, id_provisional TEXT,
            UNIQUE(Letra, Numeral)
        )
    ''')

    # Tabla para el historial de auditoría
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historial_cambios (
            id_log INTEGER PRIMARY KEY AUTOINCREMENT,
            reactivo_id INTEGER,
            cas_rn TEXT,
            campo_modificado TEXT,
            valor_anterior TEXT,
            valor_nuevo TEXT,
            usuario TEXT,
            fecha DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabla de usuarios
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT,
            nombre_completo TEXT,
            rol TEXT DEFAULT 'Operador',
            webauthn_id BLOB,
            credential_id BLOB,
            public_key BLOB,
            sign_count INTEGER DEFAULT 0
        )
    ''')

    conn.commit()
    conn.close()
    print("Base de datos y tablas inicializadas correctamente.")

if __name__ == '__main__':
    inicializar_db()
