import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import database as db
import chemistry as chem
import labels
import auth
import reports
import subprocess

# --- INICIALIZACIÓN ---
if 'autenticado' not in st.session_state: st.session_state.autenticado = False
if 'user_data' not in st.session_state: st.session_state.user_data = None
if 'pc_data' not in st.session_state: st.session_state.pc_data = {}

COLOR_MAP = {
    "Rojo (Inflamable)": "#FF4B4B", "Azul (Tóxico)": "#1C83E1", "Amarillo (Oxidante)": "#FFD700",
    "Blanco (Corrosivo)": "#E0E0E0", "Verde (General)": "#28A745", "Gris (Especial)": "#6C757D"
}

st.set_page_config(page_title="Inventario Químico v8.6", layout="wide", page_icon="🧪")

# --- LOGIN ---
if not st.session_state.autenticado:
    st.title("🧪 Acceso al Sistema")
    u = st.text_input("Usuario")
    p = st.text_input("Password", type="password")
    if st.button("Entrar", type="primary"):
        user = auth.verificar_password(u, p)
        if user: st.session_state.autenticado = True; st.session_state.user_data = user; st.rerun()
        else: st.error("Acceso denegado")
    st.stop()

# --- BARRA LATERAL ---
st.sidebar.markdown(f"👤 **{st.session_state.user_data['nombre']}**")
h, t = db.obtener_estadisticas_auditoria()
if t > 0: st.sidebar.progress(h/t); st.sidebar.write(f"📊 Auditoría: {h}/{t}")
if st.sidebar.button("Salir"): st.session_state.autenticado = False; st.rerun()

tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas", "🛡️ Auditoría Física", "⚙️ Gestión", "🏷️ Etiquetas", "📋 Reportes"])

# --- TAB 1: REGISTRO ---
with tabs[0]:
    st.header("Registro de Materiales")
    c1, c2, c3 = st.columns([1.5, 1, 1.2])
    with c1:
        id_pc = st.text_input("Buscador PubChem")
        if st.button("🔍 Extraer"): st.session_state.pc_data = chem.consultar_pubchem_pro(id_pc)
    with c3:
        img = chem.obtener_url_imagen(st.session_state.pc_data.get('cid'), st.session_state.pc_data.get('smiles'))
        if img: st.image(img, width=150)

    with st.form("reg_v86"):
        col1, col2, col3 = st.columns(3)
        with col1:
            s_pref = chem.generar_id_ultimate({'nombre': st.session_state.pc_data.get('nombre'), 'codigos_h': st.session_state.pc_data.get('codigos_h')})
            l_val = st.text_input("Prefijo*", value=s_pref).upper()
            num = st.number_input("Numeral*", min_value=1, value=db.obtener_siguiente_numeral(l_val))
            nom = st.text_input("Nombre*", value=st.session_state.pc_data.get('nombre', ''))
        with col2:
            s_c, _ = chem.inferir_color_baker(st.session_state.pc_data.get('codigos_h', ''))
            color = st.selectbox("Color Baker*", list(COLOR_MAP.keys()), index=list(COLOR_MAP.keys()).index(s_c))
            f_cad = st.date_input("Caducidad")
            cod_h = st.text_area("Códigos H", value=st.session_state.pc_data.get('codigos_h', ''))
        with col3:
            area = st.text_input("Gaveta*")
            anaq = st.text_input("Nivel*")
            bot = st.number_input("Botellas*", min_value=0, value=1)
        if st.form_submit_button("💾 GUARDAR"):
            conn = db.get_connection()
            conn.execute('INSERT INTO reactivos (Letra, Numeral, Nombre, CAS_RN, SMILES, codigo_color, Area, Anaquel, Botellas, fecha_ingreso, fecha_caducidad, cid_pubchem, codigos_h) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)', 
                         (l_val, num, nom, st.session_state.pc_data.get('cas'), st.session_state.pc_data.get('smiles'), color, area, anaq, bot, date.today(), f_cad, st.session_state.pc_data.get('cid'), cod_h))
            conn.commit(); conn.close(); st.success("Guardado"); st.session_state.pc_data = {}

# --- TAB 2: VISOR MAESTRO ---
with tabs[1]:
    st.header("Inventario Maestro")
    conn = db.get_connection(); df_v = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    st.dataframe(df_v[['Letra', 'Numeral', 'Nombre', 'Area', 'Anaquel', 'Botellas']], use_container_width=True)
    st.divider()
    df_v['disp'] = df_v.apply(lambda r: f"{r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}", axis=1)
    sel = st.selectbox("Ver Detalle:", [""] + df_v['disp'].tolist())
    if sel:
        r = df_v[df_v['disp'] == sel].iloc[0]
        c1, c2 = st.columns([1, 2])
        with c1:
            img_v = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
            if img_v: st.image(img_v, width=300)
        with c2:
            st.subheader(r['Nombre'])
            st.write(f"**Ubicación:** {r['Area']} - {r['Anaquel']}")
            st.markdown(f"**Seguridad:** <span style='background-color:{COLOR_MAP.get(r['codigo_color'])}; padding:5px; border-radius:5px;'>{r['codigo_color']}</span>", unsafe_allow_html=True)
            if st.button("➕ Añadir Stock"):
                c = db.get_connection(); c.execute("UPDATE reactivos SET Botellas=Botellas+1 WHERE id=?", (r['id'],)); c.commit(); c.close(); st.rerun()

# --- TAB 4: AUDITORÍA FÍSICA ---
with tabs[3]:
    st.header("🛡️ Auditoría Física y Bitácora")
    sub_a1, sub_a2, sub_a3 = st.tabs(["🔍 Ejecutar Auditoría", "📜 Bitácora de Logs", "🚨 Reporte de Incidencias"])
    
    with sub_a1:
        scanned = st.text_input("🔍 ESCANEAR CÓDIGO / ID MANUAL")
        pendientes = db.obtener_pendientes_auditoria(limite=3)
        if scanned:
            try:
                p = scanned.split('-'); n_p = int(p[-1]); l_p = "-".join(p[:-1])
                conn = db.get_connection(); r_s = pd.read_sql_query("SELECT * FROM reactivos WHERE Letra=? AND Numeral=?", conn, params=(l_p, n_p)); conn.close()
                if not r_s.empty: pendientes = r_s
            except: st.error("ID Inválido")
        
        for _, r in pendientes.iterrows():
            with st.container(border=True):
                st.write(f"### {r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}")
                ca1, ca2, ca3 = st.columns(3)
                s_real = ca1.number_input("Stock Real", value=int(r['Botellas']), key=f"s_{r['id']}")
                ubi_ok = ca2.radio("¿Ubicación OK?", ["Sí", "No"], horizontal=True, key=f"u_{r['id']}")
                obs = ca3.text_input("Comentarios (Opcional)", key=f"o_{r['id']}")
                if st.button(f"Confirmar {r['id']}", key=f"b_{r['id']}", type="primary"):
                    db.registrar_auditoria_completa(r['id'], f"{r['Letra']}-{str(r['Numeral']).zfill(3)}", r['Nombre'], st.session_state.user_data['nombre'], s_real, r['Botellas'], (ubi_ok=="Sí"), obs)
                    st.rerun()

    with sub_a2:
        st.subheader("Cuaderno de Bitácora")
        st.dataframe(db.obtener_bitacora_auditoria(), use_container_width=True)

    with sub_a3:
        st.subheader("Discrepancias Detectadas")
        df_log = db.obtener_bitacora_auditoria()
        incidencias = df_log[df_log['incidencia'] == 1]
        if not incidencias.empty:
            st.error(f"Se han detectado {len(incidencias)} incidencias en el inventario actual.")
            st.dataframe(incidencias[['fecha', 'full_id', 'nombre_reactivo', 'stock_sistema', 'stock_real', 'comentarios']], use_container_width=True)
        else: st.success("No hay incidencias reportadas en este ciclo.")

# --- TAB 5: GESTIÓN ---
with tabs[4]:
    st.header("⚙️ Gestión del Sistema")
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        if st.button("💾 Generar Backup de Base de Datos"):
            f = db.crear_backup(); st.success(f"Copia creada: {f}")
        if st.button("🚀 Reparar GHS Masivamente"):
            subprocess.run(["python", "reparar_ghs_y_colores.py"]); st.rerun()
    with col_g2:
        st.subheader("Estadísticas de Riesgo")
        conn = db.get_connection(); df_s = pd.read_sql_query("SELECT codigo_color, COUNT(*) as cant FROM reactivos GROUP BY codigo_color", conn); conn.close()
        st.bar_chart(df_s.set_index('codigo_color'))

# --- TAB 6: ETIQUETAS ---
with tabs[5]:
    st.header("🏷️ Impresión de Etiquetas")
    conn = db.get_connection(); df_e = pd.read_sql_query("SELECT * FROM reactivos", conn); conn.close()
    if not df_e.empty:
        df_e['disp'] = df_e.apply(lambda r: f"{r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}", axis=1)
        sel_e = st.selectbox("Seleccione para Etiqueta:", df_e['disp'].tolist())
        fmt = st.radio("Formato:", ["Aztec", "QR"], horizontal=True)
        if sel_e:
            d_et = df_e[df_e['disp'] == sel_e].iloc[0].to_dict()
            img_et = labels.generar_codigo(d_et, fmt)
            st.image(img_et, width=300)
            st.download_button("Descargar Etiqueta", img_et, file_name="etiqueta.png")

# --- TAB 7: REPORTES ---
with tabs[6]:
    st.header("📋 Reportes Maestros")
    conn = db.get_connection(); df_r = pd.read_sql_query("SELECT * FROM reactivos ORDER BY Area, Anaquel", conn); conn.close()
    cols_pdf = st.multiselect("Columnas en PDF:", ['Nombre', 'CAS_RN', 'Area', 'Anaquel', 'Botellas'], default=['Nombre', 'CAS_RN', 'Area', 'Anaquel'])
    c_rep1, c_rep2 = st.columns(2)
    if c_rep1.button("🚀 Generar PDF Maestro"):
        pdf = reports.generar_pdf_horizontal(df_r, cols_pdf)
        st.download_button("📥 Descargar Reporte", pdf, file_name="Inventario_Maestro.pdf")
    if c_rep2.button("🎨 Generar Hoja de Etiquetas"):
        pdf_l = reports.generar_pdf_etiquetas(df_r)
        st.download_button("📥 Descargar Hoja Etiquetas", pdf_l, file_name="Hoja_Etiquetas.pdf")
