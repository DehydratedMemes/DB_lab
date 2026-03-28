import io
import segno
from aztec_code_generator import AztecCode

def generar_codigo(datos, tipo="QR"):
    contenido = f"ID:{datos.get('Letra','')}-{datos.get('Numeral','')}\n{datos.get('Nombre','')}\nCAS:{datos.get('CAS_RN','')}\nUbica:{datos.get('Area','')} {datos.get('Anaquel','')}"
    out = io.BytesIO()
    if tipo == "Aztec":
        try:
            az = AztecCode(contenido)
            az.save(out, module_size=4, format='PNG')
        except:
            qr = segno.make_qr(contenido); qr.save(out, kind='png', scale=5)
    else:
        qr = segno.make_qr(contenido); qr.save(out, kind='png', scale=5)
    return out.getvalue()
