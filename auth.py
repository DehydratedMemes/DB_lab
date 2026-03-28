import sqlite3
import bcrypt

DB_NAME = 'inventario.db'

def verificar_password(username, password):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash, nombre_completo, id FROM usuarios WHERE username = ?", (username,))
    res = cursor.fetchone()
    conn.close()
    if res:
        hash_almacenado = res[0]
        try:
            target_hash = hash_almacenado if isinstance(hash_almacenado, bytes) else hash_almacenado.encode('utf-8')
            if bcrypt.checkpw(password.encode('utf-8'), target_hash):
                return {"nombre": res[1], "id": res[2], "username": username}
        except: return None
    return None
