import requests
import re
import urllib.parse

# --- DICCIONARIO DE SIGLAS QUÍMICAS ULTIMATE ---
MAPEO_QUIMICO = {
    # Familia del BORO (Subfamilias detalladas)
    "boronic acid": "BA", "boronico": "BA",
    "boronate": "BE", "boronic ester": "BE", "pinacol borane": "BE",
    "trifluoroborate": "BF", "fluoroborate": "FB",
    "borohydride": "BH", "borohidruro": "BH",
    "borane": "BN", "diborane": "BN",
    "boron": "BO", "boric": "BO", "borate": "BO", "borato": "BO",
    
    # METALES / CATIONES
    "sodium": "NA", "sodio": "NA", "potassium": "KO", "potasio": "KO",
    "lithium": "LI", "litio": "LI", "calcium": "CA", "calcio": "CA",
    "magnesium": "MG", "magnesio": "MG", "aluminum": "AL", "iron": "FE",
    "copper": "CU", "zinc": "ZN", "silver": "AG", "tin": "SN", "lead": "PB",
    "palladium": "PD", "nickel": "NI", "cobalt": "CO", "chromium": "CR",
    "bismuth": "BI", "barium": "BA", "cerium": "CE", "antimony": "SB",
    "ammonium": "NH", "tetrabutylammonium": "TB",
    
    # ANIONES / CONTRAIONES
    "chloride": "CL", "cloruro": "CL", "sulfate": "SF", "sulfato": "SF",
    "nitrate": "NT", "nitrato": "NT", "carbonate": "CB", "hydroxide": "HD",
    "acetate": "AC", "acetato": "AC", "phosphate": "PH", "bromide": "BR",
    "iodide": "IO", "oxide": "OX", "fluoride": "FL", "oxalate": "OL",
    "triflate": "TF", "perchlorate": "PC", "cyanide": "CN",
    
    # GRUPOS ORGÁNICOS / FUNCIONALES (NUEVA EXPANSIÓN)
    "amino": "AM", "aniline": "AN", "anilina": "AN",
    "methyl": "ME", "metil": "ME", "ethyl": "ET", "etil": "ET",
    "propyl": "PR", "isopropyl": "IP", "butyl": "BU", "butil": "BU",
    "methoxy": "MX", "metoxi": "MX", "ethoxy": "EX", "etoxi": "EX",
    "nitro": "NI", "hydroxy": "HY", "hidroxi": "HY",
    "phenyl": "PY", "fenil": "PY", "benzene": "BZ", "benceno": "BZ",
    "phenol": "PN", "fenol": "PN", "aldehyde": "AD", "aldehido": "AD",
    "ketone": "KE", "cetona": "KE", "alcohol": "OH",
    "pyridine": "PI", "piridina": "PI", "naphthol": "NP", "naftol": "PN",
    "anthracene": "AT", "antraceno": "AT", "biphenyl": "BP", "bifenilo": "BP",
    "glycol": "GL", "glicol": "GL", "phthalate": "FT", "ftalato": "FT",
    "anhydride": "AH", "anhidrido": "AH", "estér": "ES", "ester": "ES",
    "ether": "ER", "eter": "ER", "thiol": "SH", "tiol": "SH",
    "fluoro": "FL", "chloro": "CL", "bromo": "BR", "iodo": "IO"
}

def generar_id_ultimate(datos):
    """Genera un ID semántico basado en el diccionario extendido."""
    nombre = str(datos.get('nombre', '')).lower()
    h = datos.get('codigos_h', '').upper()
    
    # 1. Riesgo (F, C, T, O, G)
    riesgo = "G"
    if any(x in h for x in ["H224", "H225", "H226"]): riesgo = "F"
    elif "H314" in h: riesgo = "C"
    elif any(x in h for x in ["H300", "H310", "H330"]): riesgo = "T"
    elif any(x in h for x in ["H270", "H271", "H272"]): riesgo = "O"
    
    # 2. Naturaleza (O, I)
    nat_texto = str(datos.get('naturaleza', 'Otro')).lower()
    nat = "O" if ("org" in nat_texto or any(x in nombre for x in ["methyl", "ethyl", "butyl", "benzene", "phenyl"])) else "I"
    
    # 3. Siglas Químicas (Busca los 2 términos más largos que coincidan)
    encontrados = []
    # Ordenar por longitud descendente para evitar que 'boron' atrape 'fluoroborate'
    terminos_ordenados = sorted(MAPEO_QUIMICO.keys(), key=len, reverse=True)
    
    for termino in terminos_ordenados:
        if termino in nombre:
            sigla = MAPEO_QUIMICO[termino]
            if sigla not in encontrados:
                encontrados.append(sigla)
        if len(encontrados) == 2: break
    
    sigla_final = "".join(encontrados)
    if len(sigla_final) == 2: sigla_final += "XX"
    elif len(sigla_final) == 0: sigla_final = "XXXX"
    
    # 4. Estado Físico
    estado = "S"
    if any(x in nombre for x in ["solution", "liquid", "solución", "líquido", "ethanol", "ether"]): estado = "L"
    elif "powder" in nombre or "polvo" in nombre: estado = "P"
    
    return f"{riesgo}{nat}-{sigla_final}-{estado}"

# ... (restante de funciones de consulta PubChem igual)
def consultar_smiles_fallback(identificador):
    try:
        url = f"https://cactus.nci.nih.gov/chemical/structure/{identificador}/smiles"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200: return resp.text.strip()
    except: pass
    return ""

def consultar_pubchem_pro(identificador):
    datos = {'nombre': '', 'formula': '', 'pm': 0.0, 'smiles': '', 'codigos_h': '', 'codigos_p': '', 'cas': '', 'cid': '', 'msds_link': '', 'pictogramas': []}
    url_cid = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{identificador}/cids/JSON"
    try:
        resp_cid = requests.get(url_cid, timeout=10)
        if resp_cid.status_code == 200:
            cid = resp_cid.json().get('IdentifierList', {}).get('CID', [])[0]
            datos['cid'] = str(cid)
            datos['msds_link'] = f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}#datasheet=LCSS"
            url_prop = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/property/Title,MolecularFormula,MolecularWeight,CanonicalSMILES/JSON"
            rp = requests.get(url_prop).json()['PropertyTable']['Properties'][0]
            pm_val = float(rp.get('MolecularWeight', 0))
            datos.update({'nombre': rp.get('Title'), 'formula': rp.get('MolecularFormula'), 'pm': round(pm_val, 2), 'smiles': rp.get('CanonicalSMILES')})
            url_view = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
            v = requests.get(url_view).json(); text_data = str(v)
            cas_m = re.search(r'\b\d{2,7}-\d{2}-\d\b', text_data)
            if cas_m: datos['cas'] = cas_m.group(0)
            datos['codigos_h'] = ", ".join(sorted(set(re.findall(r'\bH\d{3}[a-zA-Z]*\b', text_data))))
            datos['codigos_p'] = ", ".join(sorted(set(re.findall(r'\bP\d{3}[a-zA-Z]*\b', text_data))))
            try:
                for s in v['Record']['Section']:
                    if s.get('TOCHeading') == 'Safety and Hazards':
                        for sub in s['Section']:
                            if sub.get('TOCHeading') == 'Hazards Identification':
                                for g in sub['Section']:
                                    if g.get('TOCHeading') == 'GHS Classification':
                                        for i in g['Information']:
                                            if i.get('Name') == 'Pictogram':
                                                for m in i['Value']['StringWithMarkup']:
                                                    for d in m['Markup']:
                                                        if 'URL' in d: datos['pictogramas'].append(d['URL'])
            except: pass
    except: pass
    if not datos['smiles']: datos['smiles'] = consultar_smiles_fallback(identificador)
    return datos

def obtener_url_imagen(cid=None, smiles=None):
    if cid and str(cid) != 'None' and str(cid) != 'nan':
        return f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/PNG"
    if smiles and str(smiles) != 'None' and str(smiles) != 'nan':
        return f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/{urllib.parse.quote(smiles)}/PNG"
    return None

def inferir_color_baker(h_codes_str):
    h = h_codes_str.upper()
    if any(x in h for x in ["H224", "H225", "H226"]): return "Rojo (Inflamable)", "D: Solventes Inflamables"
    if any(x in h for x in ["H270", "H271", "H272"]): return "Amarillo (Reactivo/Oxidante)", "F: Agentes Oxidantes (Sólidos)"
    if "H314" in h: return "Blanco (Corrosivo)", "A: Ácidos Inorgánicos (No Oxidantes)"
    if any(x in h for x in ["H300", "H310", "H330"]): return "Azul (Tóxico)", "H: Tóxicos y Venenos"
    return "Verde (General)", "I: Sales y Sólidos Generales"

def consultar_por_cid(cid):
    datos = {'nombre': '', 'formula': '', 'pm': 0.0, 'smiles': '', 'codigos_h': '', 'codigos_p': '', 'cas': '', 'cid': str(cid), 'msds_link': f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}#datasheet=LCSS", 'pictogramas': []}
    try:
        url_prop = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/property/Title,MolecularFormula,MolecularWeight,CanonicalSMILES/JSON"
        rp = requests.get(url_prop).json()['PropertyTable']['Properties'][0]
        pm_val = float(rp.get('MolecularWeight', 0))
        datos.update({'nombre': rp.get('Title'), 'formula': rp.get('MolecularFormula'), 'pm': round(pm_val, 2), 'smiles': rp.get('CanonicalSMILES')})
        url_view = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
        v = requests.get(url_view).json(); text_data = str(v)
        cas_m = re.search(r'\b\d{2,7}-\d{2}-\d\b', text_data)
        if cas_m: datos['cas'] = cas_m.group(0)
        datos['codigos_h'] = ", ".join(sorted(set(re.findall(r'\bH\d{3}[a-zA-Z]*\b', text_data))))
        datos['codigos_p'] = ", ".join(sorted(set(re.findall(r'\bP\d{3}[a-zA-Z]*\b', text_data))))
    except: pass
    return datos
