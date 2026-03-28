import sqlite3
import bcrypt
import json

DB_NAME = 'inventario.db'

def inicializar_usuarios():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    # Tabla de usuarios con soporte para seguridad avanzada y WebAuthn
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

def registrar_usuario(username, password, nombre, rol="Operador"):
    salt = bcrypt.gensalt()
    hash_password = bcrypt.hashpw(password.encode('utf-8'), salt)
    
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("INSERT INTO usuarios (username, password_hash, nombre_completo, rol) VALUES (?, ?, ?, ?)",
                     (username, hash_password, nombre, rol))
        conn.commit()
        print(f"\n✅ Usuario '{username}' registrado. Use la app para vincular su Apple Passkey.")
    except sqlite3.IntegrityError:
        print(f"\n❌ Error: El usuario '{username}' ya existe.")
    finally:
        conn.close()

if __name__ == "__main__":
    inicializar_usuarios()
    print("="*40)
    print("GESTIÓN DE USUARIOS - INVENTARIO v6.1")
    print("="*40)
    user = input("Nombre de usuario: ").strip()
    if user:
        pwd = input("Contraseña: ").strip()
        nom = input("Nombre completo: ").strip()
        registrar_usuario(user, pwd, nom)
