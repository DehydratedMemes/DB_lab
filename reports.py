from fpdf import FPDF
import chemistry as chem
import labels
import io
import requests
from datetime import datetime

def limpiar_texto(texto):
    """Sustituye caracteres Unicode problemáticos por equivalentes ASCII."""
    if not texto: return ""
    replacements = {
        "\u2212": "-", # Unicode Minus
        "\u2013": "-", # En-dash
        "\u2014": "-", # Em-dash
        "\u03b1": "alfa", "\u03b2": "beta", "\u03b3": "gamma",
        "\u2122": "(TM)", "\u00ae": "(R)", "\u00a9": "(C)"
    }
    for old, new in replacements.items():
        texto = texto.replace(old, new)
    # Eliminar cualquier otro carácter no-latin1
    return texto.encode('latin-1', 'ignore').decode('latin-1')

class InventarioPDF(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 16)
        self.cell(0, 10, 'REPORTE MAESTRO DE INVENTARIO QUÍMICO - SIQ-LAB', ln=True, align='C')
        self.set_font('helvetica', 'I', 10)
        self.cell(0, 10, f'Generado el: {datetime.now().strftime("%d/%m/%Y %H:%M")}', ln=True, align='C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Página {self.page_no()}', align='C')

def generar_pdf_horizontal(df):
    pdf = InventarioPDF(orientation='L', unit='mm', format='Letter')
    pdf.add_page()
    
    # Encabezados
    pdf.set_fill_color(0, 51, 102)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('helvetica', 'B', 9)
    
    cols = [('ID', 25), ('Nombre', 65), ('CAS/Fórm', 40), ('Estructura', 45), ('Ubicación', 45), ('Stock', 15), ('Aztec', 25)]
    for text, width in cols:
        pdf.cell(width, 10, text, border=1, align='C', fill=True)
    pdf.ln()
    
    pdf.set_text_color(0, 0, 0)
    pdf.set_font('helvetica', '', 8)
    
    for idx, r in df.iterrows():
        h = 30
        if pdf.get_y() + h > 190:
            pdf.add_page()
            # Re-imprimir cabeceras
            pdf.set_fill_color(0, 51, 102); pdf.set_text_color(255, 255, 255); pdf.set_font('helvetica', 'B', 9)
            for text, width in cols: pdf.cell(width, 10, text, border=1, align='C', fill=True)
            pdf.ln(); pdf.set_text_color(0, 0, 0); pdf.set_font('helvetica', '', 8)

        x, y = pdf.get_x(), pdf.get_y()
        
        # 1. ID
        pdf.cell(25, h, f"{r['Letra']}-{str(r['Numeral']).zfill(3)}", border=1, align='C')
        
        # 2. Nombre (Limpiado)
        pdf.set_xy(x + 25, y)
        pdf.multi_cell(65, h/3, limpiar_texto(r['Nombre']), border=1, align='L')
        
        # 3. CAS / Fórm
        pdf.set_xy(x + 90, y)
        pdf.multi_cell(40, h/2, f"CAS: {r['CAS_RN']}\n{limpiar_texto(r['Formula'])}", border=1, align='C')
        
        # 4. Estructura
        pdf.set_xy(x + 130, y)
        pdf.cell(45, h, '', border=1)
        url = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
        if url:
            try:
                img_data = requests.get(url, timeout=5).content
                pdf.image(io.BytesIO(img_data), x + 132, y + 2, w=40, h=26)
            except: pass
            
        # 5. Ubicación
        pdf.set_xy(x + 175, y)
        pdf.multi_cell(45, h/3, f"{limpiar_texto(r['Area'])}\n{limpiar_texto(r['Anaquel'])}", border=1, align='C')
        
        # 6. Stock
        pdf.set_xy(x + 220, y)
        pdf.cell(15, h, str(r['Botellas']), border=1, align='C')
        
        # 7. Aztec
        pdf.set_xy(x + 235, y)
        pdf.cell(25, h, '', border=1)
        try:
            az = labels.generar_codigo(r, "Aztec")
            pdf.image(io.BytesIO(az), x + 237, y + 2, w=21, h=21)
        except: pass
        
        pdf.set_xy(x, y + h)

    return pdf.output()
