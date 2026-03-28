import requests
import re
import urllib.parse

def consultar_smiles_fallback(identificador):
    try:
        url = f"https://cactus.nci.nih.gov/chemical/structure/{identificador}/smiles"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200: return resp.text.strip()
    except: pass
    return ""

def inferir_color_baker(h_codes_str):
    """Mapea códigos H de PubChem al sistema Saf-T-Data de J.T. Baker."""
    h = h_codes_str.upper()
    
    # 1. ROJO (Inflamable): H224, H225, H226
    if any(x in h for x in ["H224", "H225", "H226"]):
        return "Rojo (Inflamable)", "D: Solventes Inflamables"
    
    # 2. AMARILLO (Oxidante/Reactivo): H270, H271, H272
    if any(x in h for x in ["H270", "H271", "H272", "H240", "H241"]):
        return "Amarillo (Reactivo/Oxidante)", "F: Agentes Oxidantes (Sólidos)"
    
    # 3. BLANCO (Corrosivo): H314
    if "H314" in h:
        return "Blanco (Corrosivo)", "A: Ácidos Inorgánicos (No Oxidantes)"
    
    # 4. AZUL (Tóxico): H300, H310, H330, H301, H311, H331
    if any(x in h for x in ["H300", "H310", "H330", "H301", "H311", "H331"]):
        return "Azul (Tóxico)", "H: Tóxicos y Venenos"
    
    # 5. VERDE (General)
    return "Verde (General)", "I: Sales y Sólidos Generales"

def consultar_por_cid(cid):
    """Consulta datos directamente usando el PubChem CID."""
    datos = {'nombre': '', 'formula': '', 'pm': 0.0, 'smiles': '', 'codigos_h': '', 'codigos_p': '', 'cas': '', 'cid': str(cid), 'msds_link': f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}#datasheet=LCSS"}
    try:
        # 1. Propiedades Básicas
        url_prop = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/property/Title,MolecularFormula,MolecularWeight,CanonicalSMILES/JSON"
        resp_prop = requests.get(url_prop, timeout=8).json()
        if 'PropertyTable' in resp_prop:
            rp = resp_prop['PropertyTable']['Properties'][0]
            datos.update({
                'nombre': rp.get('Title'), 
                'formula': rp.get('MolecularFormula'), 
                'pm': float(rp.get('MolecularWeight', 0)), 
                'smiles': rp.get('CanonicalSMILES')
            })
        
        # 2. GHS y CAS via PUG View
        url_view = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
        resp_view = requests.get(url_view, timeout=10).json()
        text_data = str(resp_view)
        
        cas_m = re.search(r'\b\d{2,7}-\d{2}-\d\b', text_data)
        if cas_m: datos['cas'] = cas_m.group(0)
        
        datos['codigos_h'] = ", ".join(sorted(set(re.findall(r'\bH\d{3}[a-zA-Z]*\b', text_data))))
        datos['codigos_p'] = ", ".join(sorted(set(re.findall(r'\bP\d{3}[a-zA-Z]*\b', text_data))))
    except Exception as e:
        print(f"Error consultando CID {cid}: {e}")
    return datos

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
            datos.update({'nombre': rp.get('Title'), 'formula': rp.get('MolecularFormula'), 'pm': float(rp.get('MolecularWeight', 0)), 'smiles': rp.get('CanonicalSMILES')})
            
            # GHS via PUG View (Extrayendo pictogramas reales)
            url_view = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
            view_data = requests.get(url_view).json()
            text_data = str(view_data)
            
            # Buscar pictogramas en la estructura JSON de PUG View
            try:
                for section in view_data['Record']['Section']:
                    if section.get('TOCHeading') == 'Safety and Hazards':
                        for sub in section['Section']:
                            if sub.get('TOCHeading') == 'Hazards Identification':
                                for ghs in sub['Section']:
                                    if ghs.get('TOCHeading') == 'GHS Classification':
                                        for info in ghs['Information']:
                                            if info.get('Name') == 'Pictogram':
                                                for markup in info['Value']['StringWithMarkup']:
                                                    for disp in markup['Markup']:
                                                        if 'URL' in disp:
                                                            datos['pictogramas'].append(disp['URL'])
            except: pass

            cas_m = re.search(r'\b\d{2,7}-\d{2}-\d\b', text_data)
            if cas_m: datos['cas'] = cas_m.group(0)
            datos['codigos_h'] = ", ".join(sorted(set(re.findall(r'\bH\d{3}[a-zA-Z]*\b', text_data))))
            datos['codigos_p'] = ", ".join(sorted(set(re.findall(r'\bP\d{3}[a-zA-Z]*\b', text_data))))
    except: pass
    if not datos['smiles']: datos['smiles'] = consultar_smiles_fallback(identificador)
    return datos

def obtener_url_imagen(cid=None, smiles=None):
    if cid and str(cid) != 'None' and str(cid) != 'nan':
        return f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/PNG"
    if smiles and str(smiles) != 'None' and str(smiles) != 'nan':
        return f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/{urllib.parse.quote(smiles)}/PNG"
    return None
