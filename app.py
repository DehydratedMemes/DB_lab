import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import database as db
import chemistry as chem
import labels
import auth
import reports
import urllib.parse
import subprocess
import os

# =========================================================
# 1. INICIALIZACIÓN DE ESTADO (CRÍTICO PARA EVITAR ERRORES)
# =========================================================
if 'autenticado' not in st.session_state:
    st.session_state.autenticado = False
if 'user_data' not in st.session_state:
    st.session_state.user_data = None
if 'pc_data' not in st.session_state:
    st.session_state.pc_data = {}

# Asegurar que las tablas de auditoría existan
db.inicializar_tablas_auditoria()

# --- CONFIGURACIÓN ---
COLOR_MAP = {
    "Rojo (Inflamable)": "#FF4B4B", "Azul (Tóxico)": "#1C83E1", "Amarillo (Oxidante)": "#FFD700",
    "Blanco (Corrosivo)": "#E0E0E0", "Verde (General)": "#28A745", "Gris (Especial)": "#6C757D"
}

GRUPOS_ALMACENAMIENTO = [
    "A: Ácidos Inorgánicos (No Oxidantes)", "B: Ácidos Oxidantes (Nítrico, etc)", "C: Bases (Líquidas y Sólidas)",
    "D: Solventes Inflamables", "E: Solventes No Inflamables", "F: Agentes Oxidantes (Sólidos)",
    "G: Reactivos Sensibles al Agua/Aire", "H: Tóxicos y Venenos", "I: Sales y Sólidos Generales", "X: Requiere Aislamiento Especial"
]

OPCIONES_NIVEL = ["Superior", "Inferior", "Nivel 1", "Nivel 2", "Nivel 3", "Refrigerador", "Desecador"]
OPCIONES_SECCION = ["General", "Frontal Izquierda", "Frontal Derecha", "Posterior Izquierda", "Posterior Derecha", "Centro", "Charola A", "Charola B"]

st.set_page_config(page_title="Inventario Químico v8.5.1", layout="wide", page_icon="🧪")

# =========================================================
# 2. CONTROL DE ACCESO
# =========================================================
if not st.session_state.autenticado:
    st.title("🧪 Acceso al Sistema de Inventario")
    with st.container(border=True):
        u = st.text_input("Usuario")
        p = st.text_input("Contraseña", type="password")
        if st.button("Iniciar Sesión", type="primary", use_container_width=True):
            user = auth.verificar_password(u, p)
            if user: 
                st.session_state.autenticado = True
                st.session_state.user_data = user
                st.rerun()
            else: st.error("Acceso denegado")
    st.stop()

# --- BARRA LATERAL ---
st.sidebar.markdown(f"👤 **{st.session_state.user_data['nombre']}**")
hechos, total_a = db.obtener_estadisticas_auditoria()
if total_a > 0: 
    st.sidebar.progress(hechos / total_a)
    st.sidebar.write(f"📊 Auditoría: {hechos}/{total_a}")

if st.sidebar.button("Cerrar Sesión"): 
    st.session_state.autenticado = False
    st.rerun()

# =========================================================
# 3. APLICACIÓN PRINCIPAL
# =========================================================
st.title("🧪 Control Inteligente de Laboratorio")

tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas", "🛡️ Auditoría Física", "⚙️ Gestión", "🏷️ Etiquetas", "📋 Reportes"])

# --- TAB 1: REGISTRO ---
with tabs[0]:
    st.header("Entrada de Materiales")
    c_s1, c_s2, c_s3 = st.columns([1.5, 1, 1.2])
    with c_s1:
        ident = st.text_input("Buscador PubChem (Nombre/CAS/SigmaID)")
        if st.button("🔍 Extraer Datos"):
            with st.spinner("Consultando PubChem..."):
                st.session_state.pc_data = chem.consultar_pubchem_pro(ident)
    with c_s2:
        cid_in = st.text_input("PubChem CID")
        if st.button("🆔 Buscar por CID"):
            if cid_in.isdigit():
                st.session_state.pc_data = chem.consultar_por_cid(cid_in)
    with c_s3:
        # Previsualización inteligente (RDKit o PubChem)
        img_prev = chem.obtener_url_imagen(st.session_state.pc_data.get('cid'), st.session_state.pc_data.get('smiles'))
        if img_prev: st.image(img_prev, width=150, caption="Estructura Detectada")
        
    with st.form("reg_master_v851"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("🆔 Código")
            # Inferencia de prefijo ID
            datos_t = {'nombre': st.session_state.pc_data.get('nombre', 'XX'), 'codigos_h': st.session_state.pc_data.get('codigos_h', ''), 'naturaleza': 'I'}
            sug_pref = chem.generar_id_ultimate(datos_t)
            l_val = st.text_input("Prefijo ID*", value=sug_pref).upper()
            num = st.number_input("Numeral*", min_value=1, value=db.obtener_siguiente_numeral(l_val))
            st.success(f"ID Sugerido: {l_val}-{str(num).zfill(3)}")
            nom = st.text_input("Nombre*", value=st.session_state.pc_data.get('nombre', ''))
            cas = st.text_input("CAS", value=st.session_state.pc_data.get('cas', ''))
        with col2:
            st.subheader("🛡️ Seguridad")
            sug_c, sug_g = chem.inferir_color_baker(st.session_state.pc_data.get('codigos_h', ''))
            color = st.selectbox("Color Baker*", list(COLOR_MAP.keys()), index=list(COLOR_MAP.keys()).index(sug_c))
            grupo = st.selectbox("Grupo*", GRUPOS_ALMACENAMIENTO, index=GRUPOS_ALMACENAMIENTO.index(sug_g))
            f_cad = st.date_input("Caducidad")
            cod_h = st.text_area("Códigos H", value=st.session_state.pc_data.get('codigos_h', ''))
        with col3:
            st.subheader("📦 Ubicación")
            area = st.selectbox("Gaveta*", ["..."] + db.obtener_valores_unicos("Area") + ["NUEVA"])
            area_f = st.text_input("Conf. Gaveta:") if area == "NUEVA" else (area if area != "..." else "")
            anaq = st.selectbox("Nivel*", sorted(list(set(db.obtener_valores_unicos("Anaquel") + OPCIONES_NIVEL))))
            bot = st.number_input("Botellas*", min_value=0, value=1)
        if st.form_submit_button("💾 GUARDAR"):
            if not l_val or not nom: st.error("Error: Faltan datos obligatorios")
            else:
                conn = db.get_connection()
                conn.execute('''INSERT INTO reactivos (Letra, Numeral, Nombre, CAS_RN, SMILES, Formula, PM, codigo_color, grupo_almacenamiento, Area, Anaquel, Botellas, fecha_ingreso, fecha_caducidad, cid_pubchem, codigos_h) 
                                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', 
                             (l_val, num, nom, cas, st.session_state.pc_data.get('smiles'), st.session_state.pc_data.get('formula'), st.session_state.pc_data.get('pm'), color, grupo, area_f, anaq, bot, date.today(), f_cad, st.session_state.pc_data.get('cid'), cod_h))
                conn.commit(); conn.close(); st.success("✅ Registrado")
                st.session_state.pc_data = {}

# --- TAB 2: VISOR ---
with tabs[1]:
    st.header("Inventario Maestro")
    tec = st.checkbox("Mostrar campos técnicos")
    conn = db.get_connection(); df_v = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    cols = ['Letra', 'Numeral', 'Nombre', 'Area', 'Anaquel', 'Botellas', 'codigo_color']
    if tec: cols = df_v.columns.tolist()
    st.dataframe(df_v[cols], use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.subheader("🔍 Ficha Técnica Detallada")
    df_v['disp'] = df_v.apply(lambda r: f"{r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}", axis=1)
    sel = st.selectbox("Seleccionar reactivo:", [""] + df_v['disp'].tolist(), key="v_sel")
    if sel:
        r = df_v[df_v['disp'] == sel].iloc[0]
        c1, c2, c3 = st.columns([1.5, 2, 1])
        with c1:
            img_v = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
            if img_v: st.image(img_v, width=350)
        with c2:
            st.markdown(f"## {r['Nombre']}")
            st.write(f"**Ubicación:** {r['Area']} > {r['Anaquel']}")
            st.write(f"**GHS:** {r['codigos_h']}")
            st.markdown(f"**Seguridad:** <span style='background-color:{COLOR_MAP.get(r['codigo_color'], '#ccc')}; padding:5px; border-radius:10px; color:black;'>{r['codigo_color']}</span>", unsafe_allow_html=True)
        with c3:
            st.metric("Stock", f"{r['Botellas']} und")
            if st.button("➕ Añadir"):
                conn = db.get_connection(); conn.execute("UPDATE reactivos SET Botellas=Botellas+1 WHERE id=?", (r['id'],)); conn.commit(); conn.close(); st.rerun()
            if st.button("➖ Retirar") and r['Botellas'] > 0:
                conn = db.get_connection(); conn.execute("UPDATE reactivos SET Botellas=Botellas-1 WHERE id=?", (r['id'],)); conn.commit(); conn.close(); st.rerun()

# --- TAB 3: ALERTAS ---
with tabs[2]:
    st.header("📢 Auditoría de Seguridad y Alertas")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.subheader("📋 Logística")
        conn = db.get_connection(); hoy = date.today()
        df_cad = pd.read_sql_query(f"SELECT Letra, Numeral, Nombre, fecha_caducidad FROM reactivos WHERE fecha_caducidad < '{hoy}' AND Botellas > 0", conn)
        df_out = pd.read_sql_query("SELECT Letra, Numeral, Nombre, Area, Anaquel FROM reactivos WHERE Botellas = 0", conn)
        conn.close()
        if not df_cad.empty: st.error(f"⌛ {len(df_cad)} Caducados"); st.dataframe(df_cad)
        if not df_out.empty: st.warning(f"🚨 Agotados"); st.dataframe(df_out)
    with c2:
        st.subheader("🛡️ Incompatibilidades Críticas")
        conn = db.get_connection(); df_inv = pd.read_sql_query("SELECT * FROM reactivos WHERE Botellas > 0", conn); conn.close()
        for (area, ana), group in df_inv.groupby(['Area', 'Anaquel']):
            grps = group['grupo_almacenamiento'].fillna('').tolist()
            conf = ""
            if any(x.startswith(('A','B')) for x in grps) and any(x.startswith('C') for x in grps): conf = "Ácido + Base"
            if any(x.startswith('D') for x in grps) and any(x.startswith(('F','B')) for x in grps): conf = "Inflamable + Oxidante"
            if conf: st.error(f"🛑 **{conf}** en {area} | {ana}: {', '.join(group['Nombre'].tolist())}")

# --- TAB 4: AUDITORÍA FÍSICA ---
with tabs[3]:
    st.header("🛡️ Auditoría Real")
    scanned = st.text_input("🔍 ESCANEAR CÓDIGO O ID")
    pendientes = db.obtener_pendientes_auditoria(limite=3)
    if scanned:
        try:
            p = scanned.split('-'); np_val = int(p[-1]); lp_val = "-".join(p[:-1])
            conn = db.get_connection(); r_s = pd.read_sql_query("SELECT * FROM reactivos WHERE Letra=? AND Numeral=?", conn, params=(lp_val, np_val)); conn.close()
            if not r_s.empty: pendientes = r_s
        except: st.error("ID no reconocido")
    for _, r in pendientes.iterrows():
        with st.container(border=True):
            st.write(f"### {r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}")
            col_a1, col_a2 = st.columns(2)
            st_r = col_a1.number_input(f"Stock Real", value=int(r['Botellas']), key=f"aud_{r['id']}")
            if col_a2.button(f"Confirmar {r['id']}", key=f"bt_aud_{r['id']}", type="primary"):
                db.registrar_resultado_auditoria(r['id'], st.session_state.user_data['nombre'], st_r, True, "")
                st.rerun()

# --- TAB 7: REPORTES ---
with tabs[6]:
    st.header("Reportes PDF")
    conn = db.get_connection(); df_r = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    c_sel = st.multiselect("Columnas PDF:", ['Nombre', 'CAS_RN', 'Formula', 'Area', 'Anaquel', 'Botellas'], default=['Nombre', 'CAS_RN', 'Area', 'Anaquel'])
    if st.button("🚀 Generar PDF"):
        pdf = reports.generar_pdf_horizontal(df_r, c_sel)
        st.download_button("Bajar PDF", pdf, file_name="Inventario.pdf")
