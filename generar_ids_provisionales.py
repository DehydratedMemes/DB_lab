import sqlite3
import database as db
import chemistry as chem

def generar_ids_provisionales_ultimate():
    conn = db.get_connection()
    cursor = conn.cursor()
    
    print("Obteniendo registros para re-identificación con sistema Ultimate...")
    cursor.execute("SELECT id, Nombre, Naturaleza, codigos_h FROM reactivos")
    rows = cursor.fetchall()
    
    # Diccionario para llevar la cuenta de los numerales por prefijo Ultimate
    conteos = {}
    
    for rid, nombre, naturaleza, h_codes in rows:
        # 1. Preparar datos para el generador
        datos_temp = {
            'nombre': nombre,
            'naturaleza': naturaleza,
            'codigos_h': h_codes if h_codes else ""
        }
        
        # 2. Generar el prefijo Ultimate (ej. FI-NASF-S)
        prefijo_ultimate = chem.generar_id_ultimate(datos_temp)
        
        # 3. Manejar el correlativo por prefijo
        if prefijo_ultimate not in conteos:
            conteos[prefijo_ultimate] = 0
        
        conteos[prefijo_ultimate] += 1
        
        # 4. Formatear ID final con 3 dígitos (ej. FI-NASF-S-001)
        nuevo_id = f"{prefijo_ultimate}-{str(conteos[prefijo_ultimate]).zfill(3)}"
        
        cursor.execute("UPDATE reactivos SET id_provisional = ? WHERE id = ?", (nuevo_id, rid))
        
    conn.commit()
    conn.close()
    print(f"IDs Ultimate generados para {len(rows)} registros.")

if __name__ == "__main__":
    generar_ids_provisionales_ultimate()
