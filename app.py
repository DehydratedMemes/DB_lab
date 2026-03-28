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

# --- CONFIGURACIÓN ---
db.inicializar_tablas_auditoria()
COLOR_MAP = {
    "Rojo (Inflamable)": "#FF4B4B", "Azul (Tóxico)": "#1C83E1", "Amarillo (Oxidante)": "#FFD700",
    "Blanco (Corrosivo)": "#E0E0E0", "Verde (General)": "#28A745", "Gris (Especial)": "#6C757D"
}

GRUPOS_ALMACENAMIENTO = [
    "A: Ácidos Inorgánicos (No Oxidantes)", "B: Ácidos Oxidantes (Nítrico, etc)", "C: Bases (Líquidas y Sólidas)",
    "D: Solventes Inflamables", "E: Solventes No Inflamables", "F: Agentes Oxidantes (Sólidos)",
    "G: Reactivos Sensibles al Agua/Aire", "H: Tóxicos y Venenos", "I: Sales y Sólidos Generales", "X: Requiere Aislamiento Especial"
]

st.set_page_config(page_title="Inventario Químico v8.4", layout="wide", page_icon="🧪")

# --- LOGIN ---
if 'autenticado' not in st.session_state: st.session_state.autenticado = False
if not st.session_state.autenticado:
    st.title("🧪 Acceso al Sistema")
    u = st.text_input("Usuario")
    p = st.text_input("Contraseña", type="password")
    if st.button("Entrar", type="primary"):
        user = auth.verificar_password(u, p)
        if user: st.session_state.autenticado = True; st.session_state.user_data = user; st.rerun()
        else: st.error("Acceso denegado")
    st.stop()

st.sidebar.markdown(f"👤 **{st.session_state.user_data['nombre']}**")
hechos, total_a = db.obtener_estadisticas_auditoria()
if total_a > 0: st.sidebar.progress(hechos / total_a); st.sidebar.write(f"📊 Auditoría: {hechos}/{total_a}")

tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas", "🛡️ Auditoría Física", "⚙️ Gestión", "🏷️ Etiquetas", "📋 Reportes"])

# ================= TAB 1: REGISTRO =================
with tabs[0]:
    st.header("Entrada de Materiales")
    c_s1, c_s2, c_s3 = st.columns([1.5, 1, 1.2])
    with c_s1:
        ident = st.text_input("Buscador PubChem")
        if st.button("🔍 Extraer"): st.session_state.pc_data = chem.consultar_pubchem_pro(ident)
    with c_s3:
        img_bin = chem.obtener_url_imagen(st.session_state.pc_data.get('cid'), st.session_state.pc_data.get('smiles'))
        if img_bin: st.image(img_bin, width=150)
        for p_url in st.session_state.pc_data.get('pictogramas', []): st.image(p_url, width=40)

    with st.form("reg_form_v84"):
        col1, col2, col3 = st.columns(3)
        with col1:
            sug_pref = chem.generar_id_ultimate({'nombre': st.session_state.pc_data.get('nombre'), 'codigos_h': st.session_state.pc_data.get('codigos_h')})
            l_val = st.text_input("Prefijo ID*", value=sug_pref).upper()
            num = st.number_input("Numeral*", min_value=1, value=db.obtener_siguiente_numeral(l_val))
            st.info(f"ID Sugerido: {l_val}-{str(num).zfill(3)}")
            nom = st.text_input("Nombre*", value=st.session_state.pc_data.get('nombre', ''))
            cas = st.text_input("CAS", value=st.session_state.pc_data.get('cas', ''))
        with col2:
            sug_c, sug_g = chem.inferir_color_baker(st.session_state.pc_data.get('codigos_h', ''))
            color = st.selectbox("Color*", list(COLOR_MAP.keys()), index=list(COLOR_MAP.keys()).index(sug_c))
            grupo = st.selectbox("Grupo*", GRUPOS_ALMACENAMIENTO, index=GRUPOS_ALMACENAMIENTO.index(sug_g))
            f_cad = st.date_input("Caducidad")
            cod_h = st.text_area("Códigos H", value=st.session_state.pc_data.get('codigos_h', ''))
        with col3:
            area = st.selectbox("Gaveta*", ["..."] + db.obtener_valores_unicos("Area") + ["NUEVA"])
            area_f = st.text_input("Conf. Gaveta:") if area == "NUEVA" else (area if area != "..." else "")
            anaq = st.text_input("Nivel*")
            bot = st.number_input("Botellas*", min_value=0, value=1)
        if st.form_submit_button("💾 GUARDAR"):
            conn = db.get_connection()
            conn.execute('''INSERT INTO reactivos (Letra, Numeral, Nombre, CAS_RN, SMILES, Formula, PM, codigo_color, grupo_almacenamiento, Area, Anaquel, Botellas, fecha_ingreso, fecha_caducidad, cid_pubchem, codigos_h) 
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', 
                         (l_val, num, nom, cas, st.session_state.pc_data.get('smiles'), st.session_state.pc_data.get('formula'), st.session_state.pc_data.get('pm'), color, grupo, area_f, anaq, bot, date.today(), f_cad, st.session_state.pc_data.get('cid'), cod_h))
            conn.commit(); conn.close(); st.success("Registrado")

# ================= TAB 2: VISOR MAESTRO =================
with tabs[1]:
    st.header("Inventario Maestro")
    conn = db.get_connection(); df_v = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    df_v['disp'] = df_v.apply(lambda r: f"{r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}", axis=1)
    sel = st.selectbox("Seleccionar reactivo:", [""] + df_v['disp'].tolist())
    if sel:
        r = df_v[df_v['disp'] == sel].iloc[0]
        c1, c2, c3 = st.columns([1.5, 2, 1])
        with c1:
            img = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
            if img: st.image(img, width=300)
        with c2:
            st.subheader(r['Nombre'])
            st.write(f"**Ubicación:** {r['Area']} - {r['Anaquel']}")
            st.markdown(f"**Seguridad:** <span style='background-color:{COLOR_MAP.get(r['codigo_color'], '#ccc')}; padding:5px; border-radius:5px;'>{r['codigo_color']}</span>", unsafe_allow_html=True)
        with c3:
            st.metric("Stock", f"{r['Botellas']} und")
            if st.button("➕ Añadir"):
                conn = db.get_connection(); conn.execute("UPDATE reactivos SET Botellas=Botellas+1 WHERE id=?", (r['id'],)); conn.commit(); conn.close(); st.rerun()

# ================= TAB 3: ALERTAS =================
with tabs[2]:
    st.header("📢 Auditoría de Seguridad")
    conn = db.get_connection()
    df_inv = pd.read_sql_query("SELECT * FROM reactivos WHERE Botellas > 0", conn); conn.close()
    for (area, ana), g in df_inv.groupby(['Area', 'Anaquel']):
        grps = g['grupo_almacenamiento'].fillna('').tolist()
        conflict = ""
        if any(x.startswith(('A','B')) for x in grps) and any(x.startswith('C') for x in grps): conflict = "Ácido + Base"
        if any(x.startswith('D') for x in grps) and any(x.startswith(('F','B')) for x in grps): conflict = "Inflamable + Oxidante"
        if conflict: st.error(f"🛑 **{conflict}** en {area} | {ana}: {', '.join(g['Nombre'].tolist())}")

# ================= TAB 4: AUDITORÍA FÍSICA =================
with tabs[3]:
    st.header("🛡️ Auditoría")
    scanned = st.text_input("🔍 ESCANEAR CÓDIGO (O escribir ID)")
    pendientes = db.obtener_pendientes_auditoria(limite=3)
    # Lógica de escaneo o manual
    for _, r in pendientes.iterrows():
        with st.container(border=True):
            st.write(f"### {r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}")
            if st.button(f"Confirmar {r['id']}", key=f"conf_{r['id']}"):
                db.registrar_resultado_auditoria(r['id'], st.session_state.user_data['nombre'], r['Botellas'], True, "")
                st.rerun()

# ================= TAB 7: REPORTES =================
with tabs[6]:
    st.header("Reportes PDF")
    conn = db.get_connection(); df_r = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    cols_sel = st.multiselect("Columnas a incluir:", ['Nombre', 'CAS_RN', 'Formula', 'Area', 'Anaquel', 'Botellas'], default=['Nombre', 'CAS_RN', 'Area', 'Anaquel'])
    if st.button("🚀 Generar PDF"):
        pdf = reports.generar_pdf_horizontal(df_r, cols_sel)
        st.download_button("Bajar PDF", pdf, file_name="Inventario.pdf")
