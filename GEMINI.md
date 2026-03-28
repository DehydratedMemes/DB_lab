# Contexto Maestro: Sistema de Inventario Químico Pro

## Identidad del Proyecto
- **Versión Actual:** 7.7.2 (Norma SIQ-LAB-7.7:2026)
- **Arquitectura:** Modular desacoplada (SoC).
  - `app.py`: Interfaz Streamlit.
  - `database.py`: Motor SQLite y Backups.
  - `chemistry.py`: Inteligencia química y APIs del NIH.
  - `auth.py`: Seguridad Bcrypt y WebAuthn.
  - `labels.py`: Generador de QR/Aztec.

## Reglas de Identificación (ID Ultimate)
- **Formato:** `[R][N]-[SIGLA]-[E]-[NUM]`
  - **R (Riesgo):** F (Flamable), C (Corrosivo), T (Tóxico), O (Oxidante), G (General).
  - **N (Naturaleza):** O (Orgánico), I (Inorgánico).
  - **SIGLA:** 4 letras basadas en el diccionario químico (ej. NACL, PABA).
  - **E (Estado):** S (Sólido), L (Líquido), P (Polvo).
  - **NUM:** Correlativo de 3 dígitos (zfill 3).

## Estándares de Seguridad
- **Colores J.T. Baker:** Rojo (Inflamable), Azul (Tóxico), Amarillo (Oxidante), Blanco (Corrosivo), Verde (General).
- **Auditoría de Ubicación:** El sistema alerta conflictos si incompatibles (Ácidos/Bases o Inflamables/Oxidantes) comparten Gaveta y Nivel.

## Diccionario Químico Clave
- **Prioridad Boro:** BA (Ácidos Borónicos), BE (Ésteres), BF (Trifluoroboratos), BH (Borohidruros).
- **Metales:** NA, KO, LI, CA, MG, AL, FE, PD, CU, ZN, AG, SN, PB, NI, CO, CR.
- **Orgánicos:** ME, ET, PR, BU (Alquilos), AM (Amino), AN (Anilina), BZ (Benceno), PY (Fenilo), HY (Hidroxi).

## Documentación
- El manual oficial se mantiene en `documentacion/manual_inventario.tex` y debe ser recompilado con `lualatex` tras cualquier cambio funcional.

## Mandatos del Desarrollador
1. Mantener siempre la modularidad (no crear scripts monolíticos).
2. Cada cambio en el código debe reflejarse en el manual de LaTeX.
3. Usar iconos FontAwesome en lugar de emojis en la documentación.
