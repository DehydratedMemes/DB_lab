import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import database as db
import chemistry as chem
import labels
import auth
import reports
import subprocess

# =========================================================
# 1. INICIALIZACIÓN Y CONFIGURACIÓN
# =========================================================
if 'autenticado' not in st.session_state: st.session_state.autenticado = False
if 'user_data' not in st.session_state: st.session_state.user_data = None
if 'pc_data' not in st.session_state: st.session_state.pc_data = {}

COLOR_MAP = {
    "Rojo (Inflamable)": "#FF4B4B", "Azul (Tóxico)": "#1C83E1", "Amarillo (Oxidante)": "#FFD700",
    "Blanco (Corrosivo)": "#E0E0E0", "Verde (General)": "#28A745", "Gris (Especial)": "#6C757D"
}

st.set_page_config(page_title="Inventario Químico v8.6.1", layout="wide", page_icon="🧪")

# --- LOGIN ---
if not st.session_state.autenticado:
    st.title("🧪 Acceso al Sistema")
    u = st.text_input("Usuario")
    p = st.text_input("Contraseña", type="password")
    if st.button("Entrar", type="primary"):
        user = auth.verificar_password(u, p)
        if user: 
            st.session_state.autenticado = True
            st.session_state.user_data = user
            st.rerun()
        else: st.error("Acceso denegado")
    st.stop()

# --- BARRA LATERAL ---
st.sidebar.markdown(f"👤 **{st.session_state.user_data['nombre']}**")
h_aud, t_aud = db.obtener_estadisticas_auditoria()
if t_aud > 0:
    st.sidebar.progress(h_aud/t_aud)
    st.sidebar.write(f"📊 Auditoría: {h_aud}/{t_aud}")
if st.sidebar.button("Cerrar Sesión"):
    st.session_state.autenticado = False
    st.rerun()

st.title("🧪 Gestión Profesional de Reactivos")

tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas", "🛡️ Auditoría Física", "⚙️ Gestión", "🏷️ Etiquetas", "📋 Reportes"])

# =========================================================
# TAB 1: REGISTRO
# =========================================================
with tabs[0]:
    st.header("Entrada de Materiales")
    c1, c2, c3 = st.columns([1.5, 1, 1.2])
    with c1:
        query = st.text_input("Buscador (Nombre/CAS/SigmaID)")
        if st.button("🔍 Buscar en PubChem"):
            st.session_state.pc_data = chem.consultar_pubchem_pro(query)
    with c3:
        img_prev = chem.obtener_url_imagen(st.session_state.pc_data.get('cid'), st.session_state.pc_data.get('smiles'))
        if img_prev: st.image(img_prev, width=150)

    with st.form("form_reg_final"):
        col1, col2, col3 = st.columns(3)
        with col1:
            s_pref = chem.generar_id_ultimate({'nombre': st.session_state.pc_data.get('nombre'), 'codigos_h': st.session_state.pc_data.get('codigos_h')})
            l_val = st.text_input("Prefijo ID*", value=s_pref).upper()
            num = st.number_input("Numeral*", min_value=1, value=db.obtener_siguiente_numeral(l_val))
            nom = st.text_input("Nombre Reactivo*", value=st.session_state.pc_data.get('nombre', ''))
        with col2:
            s_c, _ = chem.inferir_color_baker(st.session_state.pc_data.get('codigos_h', ''))
            color = st.selectbox("Color Baker*", list(COLOR_MAP.keys()), index=list(COLOR_MAP.keys()).index(s_c))
            f_cad = st.date_input("Caducidad", value=date.today() + timedelta(days=365))
            cod_h = st.text_area("Códigos H", value=st.session_state.pc_data.get('codigos_h', ''))
        with col3:
            area = st.selectbox("Gaveta*", ["..."] + db.obtener_valores_unicos("Area") + ["NUEVA"])
            area_f = st.text_input("Confirmar Gaveta:") if area == "NUEVA" else (area if area != "..." else "")
            anaq = st.text_input("Nivel / Estante*")
            bot = st.number_input("Botellas iniciales*", min_value=0, value=1)
        
        if st.form_submit_button("💾 GUARDAR REGISTRO"):
            if not l_val or not nom: st.error("Faltan campos obligatorios")
            else:
                c = db.get_connection()
                c.execute('INSERT INTO reactivos (Letra, Numeral, Nombre, CAS_RN, SMILES, codigo_color, Area, Anaquel, Botellas, fecha_ingreso, fecha_caducidad, cid_pubchem, codigos_h) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                          (l_val, num, nom, st.session_state.pc_data.get('cas'), st.session_state.pc_data.get('smiles'), color, area_f, anaq, bot, date.today(), f_cad, st.session_state.pc_data.get('cid'), cod_h))
                c.commit(); c.close(); st.success("✅ Guardado"); st.session_state.pc_data = {}

# =========================================================
# TAB 2: VISOR MAESTRO
# =========================================================
with tabs[1]:
    st.header("Inventario de Laboratorio")
    c_db = db.get_connection(); df_v = pd.read_sql_query("SELECT * FROM reactivos", c_db); c_db.close()
    st.dataframe(df_v[['Letra', 'Numeral', 'Nombre', 'Area', 'Anaquel', 'Botellas', 'codigo_color']], use_container_width=True, hide_index=True)
    
    st.divider()
    df_v['disp'] = df_v.apply(lambda r: f"{r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}", axis=1)
    sel = st.selectbox("Seleccione para ver Ficha Técnica:", [""] + df_v['disp'].tolist())
    if sel:
        r = df_v[df_v['disp'] == sel].iloc[0]
        fc1, fc2, fc3 = st.columns([1.2, 2, 1])
        with fc1:
            img_v = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
            if img_v: st.image(img_v, width=300)
        with fc2:
            st.markdown(f"### {r['Nombre']}")
            st.write(f"**Ubicación:** {r['Area']} - {r['Anaquel']}")
            bg_c = COLOR_MAP.get(r['codigo_color'], "#ccc")
            st.markdown(f"**Seguridad:** <span style='background-color:{bg_c}; color:black; padding:5px; border-radius:5px;'>{r['codigo_color']}</span>", unsafe_allow_html=True)
        with fc3:
            st.metric("Stock Actual", f"{r['Botellas']} und")
            if st.button("➕ Añadir 1"):
                cx = db.get_connection(); cx.execute("UPDATE reactivos SET Botellas=Botellas+1 WHERE id=?", (r['id'],)); cx.commit(); cx.close(); st.rerun()

# =========================================================
# TAB 4: AUDITORÍA FÍSICA
# =========================================================
with tabs[3]:
    st.header("🛡️ Auditoría Física y Bitácora")
    sub1, sub2, sub3 = st.tabs(["🔍 Escaneo/Manual", "📜 Log de Actividad", "🚨 Incidencias"])
    
    with sub1:
        sc = st.text_input("🔍 ESCANEAR O ID MANUAL (Ej: FI-NACL-S-001)")
        pends = db.obtener_pendientes_auditoria(limite=3)
        if sc:
            try:
                parts = sc.split('-'); n_val = int(parts[-1]); l_val = "-".join(parts[:-1])
                c_sc = db.get_connection(); r_sc = pd.read_sql_query("SELECT * FROM reactivos WHERE Letra=? AND Numeral=?", c_sc, params=(l_val, n_val)); c_sc.close()
                if not r_sc.empty: pends = r_sc
            except: st.error("ID Inválido")
        
        for _, r in pends.iterrows():
            with st.container(border=True):
                st.write(f"### {r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}")
                ca1, ca2, ca3 = st.columns(3)
                s_r = ca1.number_input("Stock Real", value=int(r['Botellas']), key=f"sr_{r['id']}")
                u_ok = ca2.radio("¿Ubicación OK?", ["Sí", "No"], horizontal=True, key=f"uok_{r['id']}")
                obs = ca3.text_input("Comentarios", key=f"obs_{r['id']}")
                if st.button(f"Confirmar Verificación {r['id']}", type="primary"):
                    db.registrar_auditoria_completa(r['id'], f"{r['Letra']}-{str(r['Numeral']).zfill(3)}", r['Nombre'], st.session_state.user_data['nombre'], s_r, r['Botellas'], (u_ok=="Sí"), obs)
                    st.rerun()

    with sub2:
        st.dataframe(db.obtener_bitacora_auditoria(), use_container_width=True)
    with sub3:
        df_log = db.obtener_bitacora_auditoria()
        st.dataframe(df_log[df_log['incidencia'] == 1], use_container_width=True)

# =========================================================
# TAB 5: GESTIÓN
# =========================================================
with tabs[4]:
    st.header("⚙️ Gestión del Sistema")
    if st.button("💾 Crear Backup Seguro"):
        f = db.crear_backup(); st.success(f"Archivo guardado: {f}")
    if st.button("🚀 Reparar GHS"):
        subprocess.run(["python", "reparar_ghs_y_colores.py"]); st.rerun()

# =========================================================
# TAB 6: ETIQUETAS
# =========================================================
with tabs[5]:
    st.header("🏷️ Generador de Etiquetas")
    c_et = db.get_connection(); df_et = pd.read_sql_query("SELECT * FROM reactivos", c_et); c_et.close()
    if not df_et.empty:
        df_et['disp'] = df_et.apply(lambda r: f"{r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}", axis=1)
        s_et = st.selectbox("Seleccione reactivo:", df_et['disp'].tolist(), key="et_sel")
        if s_et:
            r_et = df_et[df_et['disp'] == s_et].iloc[0].to_dict()
            img_et = labels.generar_codigo(r_et, "Aztec")
            st.image(img_et, width=300)
            st.download_button("Descargar Aztec", img_et, file_name="etiqueta.png")

# =========================================================
# TAB 7: REPORTES
# =========================================================
with tabs[6]:
    st.header("📋 Reportes de Impresión")
    c_r = db.get_connection(); df_rep = pd.read_sql_query("SELECT * FROM reactivos", c_r); c_r.close()
    cols_p = st.multiselect("Columnas PDF:", ['Nombre', 'CAS_RN', 'Area', 'Anaquel', 'Botellas'], default=['Nombre', 'Area', 'Anaquel'])
    if st.button("🚀 Generar PDF Maestro"):
        pdf = reports.generar_pdf_horizontal(df_rep, cols_p)
        st.download_button("📥 Descargar Inventario", pdf, file_name="Inventario.pdf")
    if st.button("🎨 Generar Hoja de Etiquetas"):
        pdf_l = reports.generar_pdf_etiquetas(df_rep)
        st.download_button("📥 Descargar Etiquetas", pdf_l, file_name="Etiquetas.pdf")
