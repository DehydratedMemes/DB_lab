import sqlite3
import os

DB_NAME = 'inventario.db'

def inicializar_db():
    print(f"Inicializando base de datos en {os.path.abspath(DB_NAME)}...")
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # Tabla principal de reactivos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reactivos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Comentarios TEXT,
            Letra TEXT,
            Numeral INTEGER,
            Nombre TEXT,
            Area TEXT,
            Anaquel TEXT,
            Botellas INTEGER,
            Formula TEXT,
            PM REAL,
            SMILES TEXT,
            CAS_RN TEXT,
            Presentacion TEXT,
            Sigma_ID TEXT,
            Clasificacion TEXT,
            Naturaleza TEXT,
            Peligro BOOLEAN,
            Corrosivo BOOLEAN,
            Toxicidad_especifica BOOLEAN,
            Toxicidad_aguda BOOLEAN,
            Flamable BOOLEAN,
            Oxidante BOOLEAN,
            Peligro_ambiental BOOLEAN,
            Explosivo BOOLEAN,
            Gas_comprimido BOOLEAN,
            codigos_h TEXT,
            codigos_p TEXT,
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

    conn.commit()
    conn.close()
    print("Base de datos y tablas inicializadas correctamente.")

if __name__ == '__main__':
    inicializar_db()
