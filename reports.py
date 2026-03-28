from fpdf import FPDF
import chemistry as chem
import labels
import io
import requests
from datetime import datetime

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
    
    # Encabezados de Tabla
    pdf.set_fill_color(0, 51, 102) # Iso Blue
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('helvetica', 'B', 9)
    
    cols = [
        ('ID', 25), ('Nombre', 65), ('CAS/Fórmula', 40), 
        ('Estructura', 45), ('Ubicación', 45), ('Stock', 15), ('Aztec', 25)
    ]
    
    for text, width in cols:
        pdf.cell(width, 10, text, border=1, align='C', fill=True)
    pdf.ln()
    
    pdf.set_text_color(0, 0, 0)
    pdf.set_font('helvetica', '', 8)
    
    for idx, r in df.iterrows():
        # Calcular altura dinámica si el nombre es largo (no implementado por simplicidad, usando fila fija)
        h = 30 
        
        # Guardar posición actual
        x, y = pdf.get_x(), pdf.get_y()
        
        # Si llegamos al final de la página, añadir otra
        if y + h > 190:
            pdf.add_page()
            y = pdf.get_y()
            # Re-imprimir cabeceras no es necesario con este diseño simple
        
        # 1. ID
        full_id = f"{r['Letra']}-{str(r['Numeral']).zfill(3)}"
        pdf.cell(25, h, full_id, border=1, align='C')
        
        # 2. Nombre (Multi-línea si es necesario)
        pdf.set_xy(x + 25, y)
        pdf.multi_cell(65, h/3, r['Nombre'], border=1, align='L')
        
        # 3. CAS / Fórmula
        pdf.set_xy(x + 90, y)
        txt_cas = f"CAS: {r['CAS_RN']}\n{r['Formula']}"
        pdf.multi_cell(40, h/2, txt_cas, border=1, align='C')
        
        # 4. Estructura (PubChem Image)
        pdf.set_xy(x + 130, y)
        pdf.cell(45, h, '', border=1) # Marco
        url = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
        if url:
            try:
                img_data = requests.get(url, timeout=5).content
                img_file = io.BytesIO(img_data)
                pdf.image(img_file, x + 132, y + 2, w=40, h=26)
            except:
                pdf.text(x + 135, y + 15, "N/A")
        
        # 5. Ubicación
        pdf.set_xy(x + 175, y)
        txt_ubi = f"{r['Area']}\n{r['Anaquel']}\n{r['ubicacion_especifica']}"
        pdf.multi_cell(45, h/3, txt_ubi, border=1, align='C')
        
        # 6. Stock
        pdf.set_xy(x + 220, y)
        pdf.cell(15, h, str(r['Botellas']), border=1, align='C')
        
        # 7. Aztec Code
        pdf.set_xy(x + 235, y)
        pdf.cell(25, h, '', border=1) # Marco
        try:
            az_bytes = labels.generar_codigo(r, "Aztec")
            az_file = io.BytesIO(az_bytes)
            pdf.image(az_file, x + 237, y + 2, w=21, h=21)
        except:
            pdf.text(x + 240, y + 15, "ERR")
            
        pdf.set_xy(x, y + h) # Mover al inicio de la siguiente fila

    return pdf.output()
