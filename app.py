import streamlit as st
import pandas as pd
import plotly.express as px

# Configuración visual de la aplicación
st.set_page_config(page_title="Limpiador Inteligente Universal", layout="wide")

st.title("LimIntAdap and Dash of IAA")
st.markdown("Configura las reglas de tu archivo en tiempo real sin tocar el código.")

# --- PANEL DE CONFIGURACIÓN LATERAL ---
st.sidebar.header(" Configuración del Archivo")

# 1. Selector de tipo de archivo
tipo_estructura = st.sidebar.radio(
    "¿Cómo vienen ordenados tus datos?",
    ["Tabla Estándar (Filas y Columnas limpias)", "Reporte por Bloques de Texto (Formato Judicial/Complejo)"]
)

# 2. Carga de archivo dinámica
uploaded_file = st.sidebar.file_uploader("Sube tu archivo aquí", type=["txt", "csv", "xlsx"])

# 3. Parámetros personalizables por el usuario si el archivo es complejo
if tipo_estructura == "Reporte por Bloques de Texto (Formato Judicial/Complejo)":
    st.sidebar.subheader(" Palabras Clave a Buscar")
    clave_fecha = st.sidebar.text_input("Texto para identificar Fecha:", "Fecha de Ingreso")
    clave_estado = st.sidebar.text_input("Texto para identificar Estado:", "Estado del Bloque")
    clave_responsable = st.sidebar.text_input("Texto para identificar Responsable:", "Responsable")
    clave_tabla = st.sidebar.text_input("Texto donde inicia la tabla (Cabecera):", "Expediente,Especialista")
    separador_tabla = st.sidebar.selectbox("Separador de las columnas de la tabla:", [",", ";", "Tabulación"])

# --- PROCESAMIENTO INTELIGENTE ---
def parser_bloques_universal(texto, c_fecha, c_estado, c_resp, c_tabla, sep):
    lineas = texto.split('\n')
    datos_listos = []
    
    # Valores por defecto si no se encuentra la palabra clave
    f_act, e_act, r_act = "No especificado", "No especificado", "No especificado"
    leyendo_filas = False
    
    sep_dict = {",": ",", ";": ";", "Tabulación": "\t"}
    caracter_sep = sep_dict[sep]

    for linea in lineas:
        linea = linea.strip()
        if not linea:
            continue
            
        # Buscar dinámicamente lo que ingresó el usuario en pantalla
        if f"{c_fecha}:" in linea or c_fecha in linea and ":" in linea:
            f_act = linea.split(":", 1)[1].strip()
            continue
        if f"{c_estado}:" in linea or c_estado in linea and ":" in linea:
            e_act = linea.split(":", 1)[1].strip()
            continue
        if f"{c_resp}:" in linea or c_resp in linea and ":" in linea:
            r_act = linea.split(":", 1)[1].strip()
            continue
            
        # Detectar el encabezado configurado
        if any(palabra in linea for palabra in c_tabla.split(',')):
            leyendo_filas = True
            cabeceras = [c.strip() for c in linea.split(caracter_sep)]
            continue
            
        # Si cambia de bloque, detiene temporalmente la lectura de filas
        if "---" in linea:
            leyendo_filas = False
            continue
            
        # Extraer filas dinámicamente mapeando las cabeceras encontradas
        if leyendo_filas:
            partes = [p.strip() for p in linea.split(caracter_sep)]
            if len(partes) >= len(cabeceras):
                fila_dicc = {
                    "Propiedad_Fecha": f_act,
                    "Propiedad_Estado": e_act,
                    "Propiedad_Responsable": r_act
                }
                # Asignar cada dato a su columna correspondiente de forma automática
                for i, nombre_col in enumerate(cabeceras):
                    valor = partes[i]
                    # Convertir a número automáticamente si lo es
                    try:
                        if '.' in valor or ',' in valor:
                            valor = float(valor.replace(',', '.'))
                        else:
                            valor = int(valor)
                    except ValueError:
                        pass
                    fila_dicc[nombre_col] = valor
                    
                datos_listos.append(fila_dicc)
                
    return pd.DataFrame(datos_listos)

# --- EJECUCIÓN PRINCIPAL ---
if uploaded_file is not None:
    df = pd.DataFrame()
    
    # PASO A: LEER EL ARCHIVO SEGÚN SU FORMATO
    if tipo_estructura == "Tabla Estándar (Filas y Columnas limpias)":
        if uploaded_file.name.endswith('.xlsx'):
            df = pd.read_excel(uploaded_file)
        else:
            df = pd.read_csv(uploaded_file)
            
    else: # Es un archivo complejo por bloques
        if uploaded_file.name.endswith('.xlsx'):
            excel_data = pd.read_excel(uploaded_file, header=None)
            lineas_string = []
            for _, fila in excel_data.iterrows():
                valores = [str(v).strip() if pd.notna(v) else "" for v in fila]
                lineas_string.append(",".join(valores))
            texto_puro = "\n".join(lineas_string)
        else:
            texto_puro = uploaded_file.read().decode("utf-8")
            
        # Aplicamos el limpiador con los parámetros que tú escribiste en la web
        df = parser_bloques_universal(texto_puro, clave_fecha, clave_estado, clave_responsable, clave_tabla, separador_tabla)

    # PASO B: MOSTRAR DATOS Y BOTÓN DE LIMPIEZA ADICIONAL
    if not df.empty:
        st.subheader(" Tabla de Datos Detectada")
        st.dataframe(df, use_container_width=True)
        
        # Botón para limpiar nulos o duplicados de forma genérica
        if st.sidebar.button(" Ejecutar Limpieza Estándar (Duplicados y Nulos)"):
            df.drop_duplicates(inplace=True)
            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = df[col].fillna(df[col].mean())
                else:
                    df[col] = df[col].fillna("Desconocido")
            st.sidebar.success("¡Operación completada con éxito!")

        # PASO C: CREACIÓN DEL DASHBOARD INTERACTIVO DINÁMICO
        st.divider()
        st.header("Dashboard Interactivo Personalizable")
        
        # Dejamos que el usuario elija qué quiere ver en los ejes de los gráficos
        columnas_disponibles = df.columns.tolist()
        cols_numericas = [c for c in columnas_disponibles if pd.api.types.is_numeric_dtype(df[c])]
        cols_categoricas = [c for c in columnas_disponibles if c not in cols_numericas]
        
        control_c1, control_c2 = st.columns(2)
        with control_c1:
            eje_x = st.selectbox("Selecciona columna para el Eje X (Categorías):", cols_categoricas if cols_categoricas else columnas_disponibles)
        with control_c2:
            eje_y = st.selectbox("Selecciona columna para el Eje Y (Valores/Monto):", cols_numericas if cols_numericas else columnas_disponibles)

        # Filtro interactivo de la columna del Eje X
        valores_unicos = df[eje_x].unique().tolist()
        seleccionados = st.multiselect(f"Filtrar valores de {eje_x}:", valores_unicos, default=valores_unicos[:4] if len(valores_unicos) > 4 else valores_unicos)
        
        df_filtrado = df[df[eje_x].isin(seleccionados)]

        # Mostrar métricas automáticas
        m1, m2 = st.columns(2)
        m1.metric("Total Registros Seleccionados", f"{len(df_filtrado):,}")
        if eje_y in cols_numericas:
            m2.metric(f"Suma Total de {eje_y}", f"{df_filtrado[eje_y].sum():,.2f}")
        else:
            m2.metric("Suma Total", "No aplica (Eje Y no es numérico)")

        # Dibujar Gráficos Dinámicos
        g1, g2 = st.columns(2)
        with g1:
            fig_bar = px.bar(df_filtrado, x=eje_x, y=eje_y, color=eje_x, title=f"Gráfico de Barras: {eje_y} por {eje_x}")
            st.plotly_chart(fig_bar, use_container_width=True)
        with g2:
            fig_pie = px.pie(df_filtrado, names=eje_x, values=eje_y if eje_y in cols_numericas else None, title=f"Composición Porcentual de {eje_x}")
            st.plotly_chart(fig_pie, use_container_width=True)

    else:
        st.warning(" No se pudieron extraer datos del archivo con la configuración actual. Revisa las palabras clave en la barra lateral.")
else:
    st.info(" Bienvenido. Selecciona el tipo de estructura a la izquierda y sube un archivo plano o de Excel para iniciar.")
