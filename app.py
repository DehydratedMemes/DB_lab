import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import database as db
import chemistry as chem
import labels
import auth
import urllib.parse
import subprocess

# --- CONFIGURACIÓN ---
db.inicializar_tablas_auditoria() # Asegurar que las tablas existan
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

st.set_page_config(page_title="Inventario Químico Ultimate v8.0", layout="wide", page_icon="🧪")

# --- AUTENTICACIÓN ---
if 'autenticado' not in st.session_state: st.session_state.autenticado = False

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
    progreso = hechos / total_a
    st.sidebar.write(f"📊 Auditoría: {hechos}/{total_a}")
    st.sidebar.progress(progreso)

if st.sidebar.button("Cerrar Sesión"): 
    st.session_state.autenticado = False
    st.rerun()

st.title("🧪 Control Inteligente de Laboratorio")
if 'pc_data' not in st.session_state: st.session_state.pc_data = {}

tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas y Seguridad", "🛡️ Auditoría Física", "⚙️ Gestión", "🏷️ Etiquetas"])

# ================= TAB 1: REGISTRO =================
with tabs[0]:
    st.header("Entrada de Materiales")
    c_s1, c_s2, c_s3 = st.columns([1.5, 1, 1.2])
    with c_s1:
        ident = st.text_input("Buscador (Nombre/CAS/SigmaID)")
        if st.button("🔍 Extraer"):
            with st.spinner("Consultando PubChem..."):
                st.session_state.pc_data = chem.consultar_pubchem_pro(ident)
    with c_s2:
        cid_in = st.text_input("PubChem CID")
        if st.button("🆔 Buscar CID"):
            if cid_in.isdigit(): st.session_state.pc_data = chem.consultar_por_cid(cid_in)
    with c_s3:
        url_img = chem.obtener_url_imagen(st.session_state.pc_data.get('cid'), st.session_state.pc_data.get('smiles'))
        if url_img: st.image(url_img, width=150)
        pics = st.session_state.pc_data.get('pictogramas', [])
        if pics:
            cols_p = st.columns(len(pics))
            for i, p_url in enumerate(pics): cols_p[i].image(p_url, width=40)

    with st.form("reg_master"):
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("🆔 Código")
            sug_pref = chem.generar_id_ultimate({'nombre': st.session_state.pc_data.get('nombre', 'XX'), 'codigos_h': st.session_state.pc_data.get('codigos_h', ''), 'naturaleza': 'I'})
            l_val = st.text_input("Prefijo ID*", value=sug_pref).upper()
            num = st.number_input("Numeral*", min_value=1, value=db.obtener_siguiente_numeral(l_val))
            st.success(f"ID Sugerido: **{l_val}-{str(num).zfill(3)}**")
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
            sec = st.selectbox("Sección", OPCIONES_SECCION)
            bot = st.number_input("Botellas*", min_value=0, value=1)
        
        if st.form_submit_button("💾 GUARDAR"):
            if not l_val or not nom: st.error("Faltan datos")
            else:
                conn = db.get_connection()
                conn.execute('''INSERT INTO reactivos (Letra, Numeral, Nombre, CAS_RN, SMILES, Formula, PM, codigo_color, grupo_almacenamiento, Area, Anaquel, ubicacion_especifica, Botellas, fecha_ingreso, fecha_caducidad, cid_pubchem, codigos_h) 
                                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', 
                             (l_val, num, nom, cas, st.session_state.pc_data.get('smiles'), st.session_state.pc_data.get('formula'), st.session_state.pc_data.get('pm'), color, grupo, area_f, anaq, sec, bot, date.today(), f_cad, st.session_state.pc_data.get('cid'), cod_h))
                conn.commit(); conn.close(); st.success("✅ Registrado")

# ================= TAB 2: VISOR =================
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
    sel = st.selectbox("Seleccionar reactivo para ver detalles:", [""] + df_v['disp'].tolist())
    
    if sel:
        r = df_v[df_v['disp'] == sel].iloc[0]
        c1, c2, c3 = st.columns([1.5, 2, 1])
        with c1:
            url = chem.obtener_url_imagen(r['cid_pubchem'], r['SMILES'])
            if url: st.image(url, width=350)
            else: st.info("📷 Estructura no disponible")
        with c2:
            st.markdown(f"## {r['Nombre']}")
            st.write(f"**Ubicación:** {r['Area']} > {r['Anaquel']} > {r.get('ubicacion_especifica', 'General')}")
            st.write(f"**CAS:** `{r['CAS_RN']}` | **Fórmula:** `{r['Formula']}`")
            st.write(f"**GHS:** {r['codigos_h']}")
            st.markdown(f"**Seguridad Baker:** <span style='background-color:{COLOR_MAP.get(r['codigo_color'], '#ccc')}; color:black; padding:5px 15px; border-radius:10px;'>{r['codigo_color']}</span>", unsafe_allow_html=True)
        with c3:
            st.metric("Existencia", f"{r['Botellas']} und")
            st.write("Actualización rápida:")
            col_b1, col_b2 = st.columns(2)
            if col_b1.button("➕ Añadir"):
                conn = db.get_connection(); conn.execute("UPDATE reactivos SET Botellas=Botellas+1 WHERE id=?", (r['id'],)); conn.commit(); conn.close()
                st.rerun()
            if col_b2.button("➖ Retirar") and r['Botellas'] > 0:
                conn = db.get_connection(); conn.execute("UPDATE reactivos SET Botellas=Botellas-1 WHERE id=?", (r['id'],)); conn.commit(); conn.close()
                st.rerun()

# ================= TAB 3: ALERTAS =================
with tabs[2]:
    st.header("📢 Centro de Auditoría de Seguridad")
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
        st.subheader("🛡️ Conflictos de Incompatibilidad")
        conn = db.get_connection()
        df_inv = pd.read_sql_query("SELECT Nombre, Area, Anaquel, grupo_almacenamiento FROM reactivos WHERE Botellas > 0", conn)
        conn.close()
        for (area, ana), group in df_inv.groupby(['Area', 'Anaquel']):
            grps = group['grupo_almacenamiento'].fillna('').tolist()
            conflict = ""
            if any(x.startswith(('A','B')) for x in grps) and any(x.startswith('C') for x in grps): conflict = "Ácido + Base"
            if any(x.startswith('D') for x in grps) and any(x.startswith(('F','B')) for x in grps): conflict = "Inflamable + Oxidante"
            if conflict:
                with st.container(border=True):
                    st.error(f"💥 **{conflict}** en {area} | {ana}")
                    st.write(f"Involucrados: {', '.join(group['Nombre'].tolist())}")

# ================= TAB 4: AUDITORÍA FÍSICA =================
with tabs[3]:
    st.header("🛡️ Auditoría de Inventario Real")
    st.info("Valide que los reactivos se encuentran físicamente en su lugar y que la cantidad es correcta.")
    
    pendientes = db.obtener_pendientes_auditoria(limite=3)
    
    if not pendientes.empty:
        for idx, r in pendientes.iterrows():
            with st.container(border=True):
                col_r1, col_r2, col_r3 = st.columns([2, 1, 1])
                with col_r1:
                    st.markdown(f"### {r['Letra']}-{str(r['Numeral']).zfill(3)} | {r['Nombre']}")
                    st.write(f"📍 Ubicación registrada: **{r['Area']} - {r['Anaquel']}**")
                    st.write(f"📦 Stock en sistema: **{r['Botellas']}**")
                
                with col_r2:
                    st.write("**Verificación:**")
                    ubi_ok = st.radio(f"¿Ubicación correcta? (ID:{r['id']})", ["Sí", "No"], horizontal=True)
                    stock_real = st.number_input(f"Stock Real (ID:{r['id']})", min_value=0, value=int(r['Botellas']))
                
                with col_r3:
                    st.write("**Acciones:**")
                    obs = st.text_input(f"Observaciones (ID:{r['id']})")
                    if st.button(f"Confirmar Verificación (ID:{r['id']})", type="primary"):
                        reset = db.registrar_resultado_auditoria(r['id'], st.session_state.user_data['nombre'], stock_real, (ubi_ok == "Sí"), obs)
                        if reset: st.balloons(); st.success("¡Ciclo de inventario completo finalizado!")
                        st.rerun()
    else:
        st.success("✅ ¡Felicidades! Todo el inventario ha sido revisado en este ciclo.")
        if st.button("Iniciar Nuevo Ciclo de Auditoría"):
            conn = db.get_connection(); conn.execute("UPDATE progreso_auditoria SET completado = 0"); conn.commit(); conn.close()
            st.rerun()

# ================= TAB 5: GESTIÓN =================
with tabs[4]:
    st.header("Mantenimiento")
    if st.button("💾 Backup"):
        f = db.crear_backup(); st.success(f"Guardado: {f}")
    if st.button("🚀 Reparar GHS"):
        subprocess.run(["python", "reparar_ghs_y_colores.py"]); st.rerun()

import reports

# ... (en la parte de los tabs)
tabs = st.tabs(["📝 Registro", "📊 Visor Maestro", "⚠️ Alertas y Seguridad", "🛡️ Auditoría Física", "⚙️ Gestión", "🏷️ Etiquetas", "📋 Reportes"])

# ================= TAB 7: REPORTES =================
with tabs[6]:
    st.header("Generación de Reportes para Impresión")
    st.write("Descargue el catálogo maestro del inventario en formato horizontal, optimizado para carpetas físicas de seguridad.")
    
    conn = db.get_connection()
    df_all = pd.read_sql_query("SELECT * FROM reactivos ORDER BY Area, Anaquel, Letra, Numeral", conn)
    conn.close()
    
    if not df_all.empty:
        col_rep1, col_rep2 = st.columns(2)
        with col_rep1:
            st.info(f"Se generará un reporte con {len(df_all)} reactivos.")
            if st.button("🚀 Generar PDF Maestro (Horizontal)", type="primary"):
                with st.spinner("Descargando estructuras y generando códigos Aztec..."):
                    pdf_bytes = reports.generar_pdf_horizontal(df_all)
                    st.download_button(
                        label="📥 Descargar PDF de Inventario",
                        data=pdf_bytes,
                        file_name=f"Inventario_Maestro_{date.today()}.pdf",
                        mime="application/pdf"
                    )
        with col_rep2:
            st.subheader("Configuración de Impresión")
            st.write("- Orientación: **Horizontal (Landscape)**")
            st.write("- Tamaño: **Carta (Letter)**")
            st.write("- Contenido: ID, Nombre, CAS, Estructura, Ubicación, Stock y Aztec.")
    else:
        st.warning("No hay datos para generar reportes.")
