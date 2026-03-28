import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import database as db
import chemistry as chem
import labels
import auth
import subprocess

# --- CONFIGURACIÓN ---
COLOR_MAP = {
    "Rojo (Inflamable)": "#FF4B4B", "Azul (Tóxico)": "#1C83E1", "Amarillo (Reactivo/Oxidante)": "#FFD700",
    "Blanco (Corrosivo)": "#E0E0E0", "Verde (General)": "#28A745", "Gris (Especial)": "#6C757D"
}

GRUPOS_ALMACENAMIENTO = [
    "A: Ácidos Inorgánicos (No Oxidantes)", "B: Ácidos Oxidantes (Nítrico, etc)", "C: Bases (Líquidas y Sólidas)",
    "D: Solventes Inflamables", "E: Solventes No Inflamables", "F: Agentes Oxidantes (Sólidos)",
    "G: Reactivos Sensibles al Agua/Aire", "H: Tóxicos y Venenos", "I: Sales y Sólidos Generales", "X: Requiere Aislamiento Especial"
]

# Sugerencias de Niveles (Manteniendo compatibilidad con Superior/Inferior)
OPCIONES_NIVEL = ["Superior", "Inferior", "Nivel 1", "Nivel 2", "Nivel 3", "Refrigerador", "Desecador"]
OPCIONES_SECCION = ["General", "Frontal Izquierda", "Frontal Derecha", "Posterior Izquierda", "Posterior Derecha", "Centro", "Charola A", "Charola B"]

st.set_page_config(page_title="Inventario Químico Pro v7.6", layout="wide", page_icon="🧪")

# --- AUTENTICACIÓN ---
if 'autenticado' not in st.session_state: st.session_state.autenticado = False

if not st.session_state.autenticado:
    st.title("🧪 Acceso al Sistema de Inventario")
    with st.container(border=True):
        u = st.text_input("Usuario")
        p = st.text_input("Password", type="password")
        if st.button("Iniciar Sesión", type="primary", use_container_width=True):
            user = auth.verificar_password(u, p)
            if user: st.session_state.autenticado = True; st.session_state.user_data = user; st.rerun()
            else: st.error("Error de credenciales")
    st.stop()

# --- BARRA LATERAL ---
st.sidebar.markdown(f"👤 **{st.session_state.user_data['nombre']}**")
conn = db.get_connection()
hoy_str = date.today().strftime('%Y-%m-%d')
n_cad = conn.execute(f"SELECT COUNT(*) FROM reactivos WHERE fecha_caducidad < '{hoy_str}' AND Botellas > 0").fetchone()[0]
n_out = conn.execute("SELECT COUNT(*) FROM reactivos WHERE Botellas = 0").fetchone()[0]
conn.close()
if n_cad > 0: st.sidebar.error(f"⌛ {n_cad} Caducados")
if n_out > 0: st.sidebar.warning(f"🚨 {n_out} Agotados")
if st.sidebar.button("Cerrar Sesión"): st.session_state.autenticado = False; st.rerun()

# --- APP PRINCIPAL ---
st.title("🧪 Control de Laboratorio")
if 'pc_data' not in st.session_state: st.session_state.pc_data = {}

tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas y Seguridad", "⚙️ Gestión", "🏷️ Etiquetas"])

# ================= TAB 1: REGISTRO =================
with tabs[0]:
    st.header("Entrada de Materiales")
    c_s1, c_s2, c_s3 = st.columns([1.5, 1, 1])
    with c_s1:
        ident = st.text_input("Buscador (Nombre/CAS/SigmaID)")
        if st.button("🔍 Extraer por Identificador"):
            st.session_state.pc_data = chem.consultar_pubchem_pro(ident)
    with c_s2:
        cid_input = st.text_input("Buscar por PubChem CID")
        if st.button("🆔 Extraer por CID"):
            if cid_input.isdigit():
                st.session_state.pc_data = chem.consultar_por_cid(cid_input)
            else:
                st.error("El CID debe ser un número.")
    with c_s3:
        url_img = chem.obtener_url_imagen(st.session_state.pc_data.get('cid'), st.session_state.pc_data.get('smiles'))
        if url_img: st.image(url_img, width=150)

    with st.form("reg_v76"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("🆔 Código e ID")
            
            # 1. Sugerir el prefijo inteligente (Ultimate)
            datos_temp = {
                'codigos_h': st.session_state.pc_data.get('codigos_h', ''),
                'naturaleza': st.session_state.pc_data.get('naturaleza', 'Otro'),
                'nombre': st.session_state.pc_data.get('nombre', 'XX')
            }
            prefijo_ultimate = chem.generar_id_ultimate(datos_temp)
            
            letras = db.obtener_valores_unicos("Letra")
            l_sel = st.selectbox("Letra Área*", ["Seleccionar..."] + letras + ["NUEVA"],
                                 index=letras.index(prefijo_ultimate) + 1 if prefijo_ultimate in letras else 0)
            
            l_val = st.text_input("Prefijo Final:", value=prefijo_ultimate if l_sel == "Seleccionar..." else (l_sel if l_sel != "NUEVA" else "")).upper()
            
            num = st.number_input("Numeral*", min_value=1, value=db.obtener_siguiente_numeral(l_val))
            
            # Vista previa del ID Pro
            st.success(f"ID Sugerido: **{l_val}-{str(num).zfill(3)}**")
            nom = st.text_input("Nombre*", value=st.session_state.pc_data.get('nombre', ''))
            cas = st.text_input("CAS RN", value=st.session_state.pc_data.get('cas', ''))
            smiles = st.text_input("SMILES", value=st.session_state.pc_data.get('smiles', ''))
        with col2:
            st.subheader("🛡️ Seguridad")
            sug_color, sug_grupo = chem.inferir_color_baker(st.session_state.pc_data.get('codigos_h', ''))
            color = st.selectbox("Color Baker*", list(COLOR_MAP.keys()), index=list(COLOR_MAP.keys()).index(sug_color))
            grupo = st.selectbox("Grupo Almacén*", GRUPOS_ALMACENAMIENTO, index=GRUPOS_ALMACENAMIENTO.index(sug_grupo))
            f_cad = st.date_input("Caducidad", value=date.today() + timedelta(days=365))
            cod_h = st.text_area("Códigos H", value=st.session_state.pc_data.get('codigos_h', ''))
        with col3:
            st.subheader("📦 Ubicación")
            ars = db.obtener_valores_unicos("Area")
            area_val = st.selectbox("Gaveta/Gabinete*", ["..."] + ars + ["NUEVA"])
            area_final = st.text_input("Conf. Gaveta:") if area_val == "NUEVA" else (area_val if area_val != "..." else "")
            
            anaqueles_existentes = db.obtener_valores_unicos("Anaquel")
            anaq_sel = st.selectbox("Anaquel/Nivel*", ["Seleccionar..."] + sorted(list(set(anaqueles_existentes + OPCIONES_NIVEL))))
            anaq_final = st.text_input("Conf. Nivel:") if anaq_sel == "Seleccionar..." else anaq_sel
            
            seccion_val = st.selectbox("Sección (Opcional)", OPCIONES_SECCION)
            bot = st.number_input("Botellas*", min_value=0, value=1)
        
        if st.form_submit_button("💾 GUARDAR", type="primary", use_container_width=True):
            if not l_val or not nom or not area_final: st.error("Faltan obligatorios")
            else:
                conn = db.get_connection()
                conn.execute('''INSERT INTO reactivos (Letra, Numeral, Nombre, CAS_RN, SMILES, Formula, PM, codigo_color, grupo_almacenamiento, Area, Anaquel, ubicacion_especifica, Botellas, fecha_ingreso, fecha_caducidad, Link_MSDS, cid_pubchem, codigos_h) 
                                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', 
                             (l_val, num, nom, cas, smiles, st.session_state.pc_data.get('formula'), st.session_state.pc_data.get('pm'), color, grupo, area_final, anaq_final, seccion_val, bot, date.today(), f_cad, st.session_state.pc_data.get('msds_link'), st.session_state.pc_data.get('cid'), cod_h))
                conn.commit(); conn.close(); st.success("✅ Registrado"); st.session_state.pc_data = {}

# ================= TAB 2: VISOR =================
with tabs[1]:
    st.header("Inventario Maestro")
    mostrar_ocultos = st.checkbox("Mostrar campos técnicos")
    conn = db.get_connection(); df_v = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    cols = ['Letra', 'Numeral', 'Nombre', 'Area', 'Anaquel', 'Botellas', 'codigo_color']
    if mostrar_ocultos: cols = df_v.columns.tolist()
    st.dataframe(df_v[cols], use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.subheader("🔍 Ficha Detallada")
    df_v['disp'] = df_v.apply(lambda r: f"{r['Letra']}-{r['Numeral']} | {r['Nombre']}", axis=1)
    sel_v = st.selectbox("Seleccionar:", [""] + df_v['disp'].tolist())
    if sel_v:
        r = df_v[df_v['disp'] == sel_v].iloc[0]
        c1, c2 = st.columns([1, 2])
        with c1:
            url = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
            if url: st.image(url, width=300)
        with c2:
            st.markdown(f"## {r['Nombre']}")
            
            # --- NUEVO ID PROVISIONAL ---
            if 'id_provisional' in r and r['id_provisional']:
                st.warning(f"⚠️ **ID Semántico Provisional (por aprobar):** {r['id_provisional']}")
            
            st.write(f"**Ubicación:** {r['Area']} > {r['Anaquel']} > {r.get('ubicacion_especifica', 'General')}")
            st.write(f"**CAS:** {r['CAS_RN']} | **GHS:** {r.get('codigos_h', 'N/A')}")
            st.markdown(f"**Color J.T. Baker:** <span style='background-color:{COLOR_MAP.get(r['codigo_color'], '#ccc')}; color:black; padding:5px; border-radius:5px;'>{r['codigo_color']}</span>", unsafe_allow_html=True)
            if st.button("➕ Añadir Botella"):
                conn = db.get_connection(); conn.execute("UPDATE reactivos SET Botellas=Botellas+1 WHERE id=?", (r['id'],)); conn.commit(); conn.close(); st.rerun()

# ================= TAB 3: ALERTAS =================
with tabs[2]:
    st.header("📢 Auditoría de Seguridad")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.subheader("📋 Logística")
        conn = db.get_connection(); hoy = date.today()
        df_cad = pd.read_sql_query(f"SELECT Letra, Numeral, Nombre, fecha_caducidad FROM reactivos WHERE fecha_caducidad < '{hoy}' AND Botellas > 0", conn)
        df_out = pd.read_sql_query("SELECT Letra, Numeral, Nombre, Area, Anaquel FROM reactivos WHERE Botellas = 0", conn)
        conn.close()
        if not df_cad.empty: st.error(f"⌛ **{len(df_cad)} Caducados**"); st.dataframe(df_cad, hide_index=True)
        if not df_out.empty: st.warning(f"🚨 **{len(df_out)} Agotados**"); st.dataframe(df_out, hide_index=True)

    with c2:
        st.subheader("🛡️ Conflictos por Ubicación Física")
        conn = db.get_connection()
        df_inv = pd.read_sql_query("SELECT Nombre, Area, Anaquel, grupo_almacenamiento FROM reactivos WHERE Botellas > 0", conn)
        conn.close()
        if not df_inv.empty:
            found = False
            for (area, ana), group in df_inv.groupby(['Area', 'Anaquel']):
                grps = group['grupo_almacenamiento'].fillna('').tolist()
                noms = group['Nombre'].tolist()
                conflict = ""
                if any(x.startswith(('A','B')) for x in grps) and any(x.startswith('C') for x in grps):
                    conflict = "Ácidos + Bases"
                if any(x.startswith('D') for x in grps) and any(x.startswith(('F','B')) for x in grps):
                    conflict = "Inflamables + Oxidantes"
                
                if conflict:
                    found = True
                    with st.container(border=True):
                        st.error(f"💥 **{conflict}** en Gaveta: {area} | Anaquel: {ana}")
                        st.write(f"Involucrados: {', '.join(noms)}")
            if not found: st.success("✅ Almacenamiento correcto según datos actuales.")

# ================= TAB 4: GESTIÓN =================
with tabs[3]:
    st.header("Mantenimiento")
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        if st.button("💾 Crear Backup"):
            f = db.crear_backup(); st.success(f"Guardado: {f}")
        if st.button("🚀 Reparar GHS"):
            subprocess.run(["python", "reparar_ghs_y_colores.py"]); st.rerun()
    with col_g2:
        if st.button("🏷️ Generar IDs Semánticos Provisorios"):
            subprocess.run(["python", "generar_ids_provisionales.py"]); st.success("IDs generados. Ver en Ficha Detallada."); st.rerun()

# ================= TAB 5: ETIQUETAS =================
with tabs[4]:
    st.header("Etiquetas")
    conn = db.get_connection(); df_e = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    if not df_e.empty:
        df_e['disp'] = df_e.apply(lambda r: f"{r['Letra']}-{r['Numeral']} {r['Nombre']}", axis=1)
        sel_e = st.selectbox("Seleccione:", df_e['disp'].tolist())
        if sel_e:
            d = df_e[df_e['disp'] == sel_e].iloc[0].to_dict()
            img = labels.generar_codigo(d, "QR"); st.image(img, width=200); st.download_button("Bajar", img, file_name="etiqueta.png")
