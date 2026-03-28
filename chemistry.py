import requests
import re
import urllib.parse
import streamlit as st
from rdkit import Chem
from rdkit.Chem import Draw
import io
import base64

# --- DICCIONARIO MAESTRO ---
MAPEO_QUIMICO = {
    "boronic acid": "BA", "boronico": "BA", "boronate": "BE", "boronic ester": "BE", 
    "trifluoroborate": "BF", "borohydride": "BH", "borane": "BN", "boron": "BO",
    "sodium": "NA", "potassium": "KO", "lithium": "LI", "calcium": "CA", "magnesium": "MG",
    "aluminum": "AL", "iron": "FE", "copper": "CU", "zinc": "ZN", "silver": "AG",
    "chloride": "CL", "sulfate": "SF", "nitrate": "NT", "carbonate": "CB", "hydroxide": "HD",
    "amino": "AM", "aniline": "AN", "methyl": "ME", "ethyl": "ET", "benzene": "BZ", "phenyl": "PY"
}

def renderizar_rdkit(smiles):
    """Genera una imagen PNG con RDKit (Fondo blanco, alta resolución)."""
    try:
        mol = Chem.MolFromSmiles(str(smiles))
        if mol:
            # Configuración de dibujo profesional
            d = Draw.MolDraw2DCairo(400, 400)
            d.drawOptions().backgroundColour = (1, 1, 1, 1) # Blanco puro
            d.DrawMolecule(mol)
            d.FinishDrawing()
            return d.GetDrawingText()
    except Exception as e:
        print(f"DEBUG RDKit Error: {e}")
    return None

def obtener_url_imagen(cid=None, smiles=None):
    # Intentar RDKit primero para calidad local
    if smiles and str(smiles) != 'nan' and str(smiles) != 'None':
        img_bin = renderizar_rdkit(smiles)
        if img_bin: return img_bin # Retornar binario directamente
    
    # Fallback a PubChem si RDKit falla
    if cid and str(cid) != 'nan' and str(cid) != 'None':
        return f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/PNG"
    return None

def generar_id_ultimate(datos):
    nombre = str(datos.get('nombre', '')).lower()
    h = str(datos.get('codigos_h', '')).upper()
    riesgo = "G"
    if any(x in h for x in ["H224", "H225", "H226"]): riesgo = "F"
    elif "H314" in h: riesgo = "C"
    elif any(x in h for x in ["H300", "H310", "H330"]): riesgo = "T"
    elif any(x in h for x in ["H270", "H271", "H272"]): riesgo = "O"
    
    nat = "O" if ("org" in str(datos.get('naturaleza')).lower() or any(x in nombre for x in ["methyl", "ethyl", "benzene", "phenyl"])) else "I"
    
    encontrados = []
    for palabra in sorted(MAPEO_QUIMICO.keys(), key=len, reverse=True):
        if palabra in nombre:
            if MAPEO_QUIMICO[palabra] not in encontrados: encontrados.append(MAPEO_QUIMICO[palabra])
        if len(encontrados) == 2: break
    sigla = "".join(encontrados).ljust(4, 'X')[:4]
    
    # Determinar Estado
    est = "S"
    if any(x in nombre for x in ["solution", "liquid", "líquido"]): est = "L"
    elif "powder" in nombre or "polvo" in nombre: est = "P"
    
    return f"{riesgo}{nat}-{sigla}-{est}"

def consultar_pubchem_pro(identificador):
    datos = {'nombre': '', 'formula': '', 'pm': 0.0, 'smiles': '', 'codigos_h': '', 'codigos_p': '', 'cas': '', 'cid': '', 'msds_link': '', 'pictogramas': []}
    if not identificador: return datos
    
    try:
        url_cid = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{urllib.parse.quote(identificador)}/cids/JSON"
        r_cid = requests.get(url_cid, timeout=10).json()
        if 'IdentifierList' in r_cid:
            cid = r_cid['IdentifierList']['CID'][0]
            datos['cid'] = str(cid)
            
            # 1. Propiedades Básicas
            url_prop = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/property/Title,MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,ConnectivitySMILES/JSON"
            try:
                rp = requests.get(url_prop).json()['PropertyTable']['Properties'][0]
                datos['nombre'] = rp.get('Title', '')
                datos['formula'] = rp.get('MolecularFormula', '')
                datos['pm'] = round(float(rp.get('MolecularWeight', 0)), 2)
                # Intentar varios campos de SMILES
                datos['smiles'] = rp.get('IsomericSMILES') or rp.get('CanonicalSMILES') or rp.get('ConnectivitySMILES') or ''
            except: pass
            
            # 2. Datos de Vista (GHS y CAS)
            url_v = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
            try:
                v_res = requests.get(url_v, timeout=10)
                if v_res.status_code == 200:
                    v = v_res.json()
                    text_data = str(v)
                    datos['codigos_h'] = ", ".join(sorted(set(re.findall(r'\bH\d{3}[a-zA-Z]*\b', text_data))))
                    
                    # CAS Robusto
                    cas_match = re.search(r'\b\d{2,7}-\d{2}-\d\b', text_data)
                    if cas_match:
                        datos['cas'] = cas_match.group(0)
                    else:
                        cas_id = re.search(r'\b\d{2,7}-\d{2}-\d\b', identificador)
                        if cas_id: datos['cas'] = cas_id.group(0)
            except: pass
    except Exception as e:
        print(f"DEBUG PubChem Error: {e}")
        
    return datos

def inferir_color_baker(h_codes_str):
    h = h_codes_str.upper()
    if any(x in h for x in ["H224", "H225", "H226"]): return "Rojo (Inflamable)", "D: Solventes Inflamables"
    if any(x in h for x in ["H270", "H271", "H272"]): return "Amarillo (Reactivo/Oxidante)", "F: Agentes Oxidantes (Sólidos)"
    if "H314" in h: return "Blanco (Corrosivo)", "A: Ácidos Inorgánicos (No Oxidantes)"
    if any(x in h for x in ["H300", "H310", "H330"]): return "Azul (Tóxico)", "H: Tóxicos y Venenos"
    return "Verde (General)", "I: Sales y Sólidos Generales"

def consultar_por_cid(cid):
    return consultar_pubchem_pro(cid)
