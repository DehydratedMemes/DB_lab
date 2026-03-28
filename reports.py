from fpdf import FPDF
import chemistry as chem
import labels
import io
import requests
from datetime import datetime

class InventarioPDF(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 16)
        self.cell(0, 10, 'REPORTE PERSONALIZADO DE INVENTARIO - SIQ-LAB', ln=True, align='C')
        self.ln(5)

def generar_pdf_horizontal(df, columnas_sel):
    pdf = InventarioPDF(orientation='L', unit='mm', format='Letter')
    pdf.add_page()
    
    # Definir anchos
    anchos_base = {
        'Letra': 20, 'Numeral': 15, 'Nombre': 60, 'CAS_RN': 35, 
        'Formula': 30, 'PM': 15, 'Area': 30, 'Anaquel': 25, 
        'Botellas': 15, 'SMILES': 40
    }
    
    # Encabezados
    pdf.set_fill_color(0, 51, 102); pdf.set_text_color(255, 255, 255); pdf.set_font('helvetica', 'B', 8)
    for col in columnas_sel:
        pdf.cell(anchos_base.get(col, 20), 10, col, border=1, align='C', fill=True)
    pdf.cell(40, 10, 'Estructura', border=1, align='C', fill=True)
    pdf.cell(20, 10, 'Aztec', border=1, align='C', fill=True)
    pdf.ln()
    
    pdf.set_text_color(0, 0, 0); pdf.set_font('helvetica', '', 7)
    
    for _, r in df.iterrows():
        h = 25
        if pdf.get_y() + h > 190: pdf.add_page()
        
        x_start = pdf.get_x()
        y_start = pdf.get_y()
        
        # Datos seleccionados
        for col in columnas_sel:
            val = str(r.get(col, ''))
            pdf.cell(anchos_base.get(col, 20), h, val[:30], border=1, align='C')
        
        # Imagen RDKit/PubChem
        x_img = pdf.get_x()
        pdf.cell(40, h, '', border=1)
        img_data = chem.obtener_url_imagen(r.get('cid_pubchem'), r.get('SMILES'))
        if img_data:
            try:
                # Si es binario (RDKit) o URL
                if isinstance(img_data, bytes): img_file = io.BytesIO(img_data)
                else: img_file = io.BytesIO(requests.get(img_data, timeout=3).content)
                pdf.image(img_file, x_img + 2, y_start + 2, w=36, h=21)
            except: pass
            
        # Aztec
        x_az = pdf.get_x()
        pdf.cell(20, h, '', border=1)
        try:
            az = labels.generar_codigo(r, "Aztec")
            pdf.image(io.BytesIO(az), x_az + 2, y_start + 2, w=16, h=16)
        except: pass
        
        pdf.ln(h)
        
    return bytes(pdf.output())
