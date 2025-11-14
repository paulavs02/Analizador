# app.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from collections import Counter
from Analizador import analizar_comentarios
import os
import re

st.set_page_config(page_title="Analizador del Discurso", layout="wide")

st.title("🗣️ Analizador del Discurso – Comentarios en Redes Sociales")
st.markdown("Subí uno o varios archivos Excel con una columna llamada **Comentario** y (opcionalmente) otras columnas adicionales.")


# ===========================
#   CARGA DE ARCHIVOS
# ===========================
archivos = st.file_uploader(
    "📂 Subir uno o varios archivos Excel",
    type=["xlsx"],
    accept_multiple_files=True
)


# ===========================
#   BARRA LATERAL
# ===========================
st.sidebar.header("⚙️ Configuración de categorías")

expresiones_creativas = st.sidebar.text_area(
    "Expresiones creativas discriminatorias (una por línea)",
    "bodoque\nbts\ncapibara\ncapo\ncara de\ncoqueta\ncorea\ncorte\nf3o\nflequillo\nkim\nkin\nkisi\nkorea\nmarrano\nmilo\nñoño\npeluquero\npocoyo\npzk\nponja\nponjas\ntemu\nthiago\ntiago\nvirgo"
).splitlines()

referidas_a_justicia_politica = st.sidebar.text_area(
    "Términos de reclamo político / justicia",
    "acesino\nasecino\nasesino\nbala\nbukele\nchicas\nchivo\ncorrupto\ncrimen\nfemicidio\nhomicidio\nhumo\nimpunidad\njusticia\nmilei\nnoticia\nperejil\npena\npibas\npolicia\npolicias\npolitico"
).splitlines()

terminos_normalizados = st.sidebar.text_area(
    "Términos discriminatorios generales",
    "asco\nbasura\nbolita\nboliviano\ncebolla\nevo\nfruta\ngordo\niguales\nindio\nlacra\nladrillo\nmachu \nmachupichu\nmamani\nmarron\nmarrónes\nmercado\nnegro\nnegros\npapa\nperuca\nplaga\nquispe\nverdu\nverdulero\nverduleria\nvillero\nzapallito"
).splitlines()


# ===========================
#   DEFAULTS si borra todo
# ===========================
DEFAULT_EXPRESIONES = [
    "marrano","flequillo","coqueta","corea","korea","ponja","ponjas","peluquero",
    "milo","thiago","tiago","kim","kin","corte","capibara","pzk"
]
DEFAULT_RECLAMO = ["justicia","impunidad","politico","corrupto","manifestante","perejil"]
DEFAULT_TERMINOS = ["negro","indio","villero","gordo","boliviano","plaga","lacra","bolita"]

if not any(s.strip() for s in expresiones_creativas):
    expresiones_creativas = DEFAULT_EXPRESIONES
if not any(s.strip() for s in referidas_a_justicia_politica):
    referidas_a_justicia_politica = DEFAULT_RECLAMO
if not any(s.strip() for s in terminos_normalizados):
    terminos_normalizados = DEFAULT_TERMINOS


# ===========================
#   PROCESAMIENTO
# ===========================
if archivos:

    dfs = []
    for archivo in archivos:

        # Leer todas las hojas del Excel
        excel_data = pd.read_excel(archivo, sheet_name=None)
        df_temp = pd.concat(excel_data.values(), ignore_index=True)

        # --- CREAR COLUMNA DE RED SOCIAL DESDE EL NOMBRE DEL ARCHIVO ---
        nombre = os.path.splitext(archivo.name)[0]          # quita .xlsx
        nombre = re.sub(r'[^a-zA-Z]+', '', nombre).lower()  # deja solo letras
        df_temp["red_social"] = nombre

        # Guardar nombre original del archivo
        df_temp["archivo_origen"] = archivo.name

        dfs.append(df_temp)

    # Unir todos los archivos
    df = pd.concat(dfs, ignore_index=True)

    # Normalizar columnas
    df.columns = df.columns.str.strip().str.lower()

    # Eliminar columnas duplicadas
    df = df.loc[:, ~df.columns.duplicated()].copy()

    st.success(f"Se cargaron {len(archivos)} archivos con un total de {len(df)} filas.")

    # ANALIZAR
    df_resultado = analizar_comentarios(
        df, expresiones_creativas, referidas_a_justicia_politica, terminos_normalizados
    )

    df_resultado["categoria_discriminatoria"] = df_resultado["categoria_discriminatoria"].fillna("No clasificado")


    # ===========================
    #   TABLAS
    # ===========================
    st.subheader("📛 Comentarios discriminatorios detectados")
    st.dataframe(df_resultado[df_resultado['categoria_discriminatoria'] == "Discriminación"])


    # ===========================
    #   GRÁFICOS
    # ===========================
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    ax1, ax2, ax3, ax4 = axes.flatten()


    # -----------------------------------
    # 1️⃣ COMENTARIOS DISCRIMINATORIOS POR RED
    # -----------------------------------
    discri_por_red = df_resultado[df_resultado["es_discriminatorio"]].groupby("red_social").size()

    ax1.bar(discri_por_red.index, discri_por_red.values)
    ax1.set_title("Comentarios discriminatorios por red")
    ax1.set_ylabel("Cantidad")
    ax1.tick_params(axis='x', rotation=45)


    # -----------------------------------
    # 2️⃣ COMENTARIOS DE BURLA / EXPRESIONES CREATIVAS POR RED
    # -----------------------------------
    burlas_por_red = df_resultado[df_resultado["es_expresion_creativa"]].groupby("red_social").size()

    ax2.bar(burlas_por_red.index, burlas_por_red.values)
    ax2.set_title("Comentarios de burla / expresiones creativas por red")
    ax2.set_ylabel("Cantidad")
    ax2.tick_params(axis='x', rotation=45)


    # 3️⃣ PALABRAS MÁS FRECUENTES (solo en comentarios discriminatorios)
    todas_palabras = []

    # Stopwords básicas (evita conectores, artículos, etc.)
    stopwords = set([
        "de","la","que","el","en","y","a","los","se","del","las","un","por","con",
        "no","una","su","para","es","al","lo","como","más","pero","sus","le","ya",
        "o","este","sí","porque","esta","son","entre","cuando","muy","sin","sobre",
        "también","me","hasta","hay","donde","han","uno","ese","les","ni","contra",
        "otros","ese","eso","esa","pues","qué","mi","tu","te","le","les","nos"
    ])

    # Palabras que quiero excluir manualmente (como usuarios repetidos)
    palabras_prohibidas = set(["elmauro", "crisiorda", "porquettarg", "tiene", "pais", "q", "claudiosavoia", "porquetendencia"])

    # Palabra raíz que queremos unificar (perej, perejil, perejin…)
    raiz_perej = "perej"


    # --- SUBSET: comentarios relevantes para este gráfico ---
    subset = df_resultado[
        df_resultado["es_discriminatorio"] |
        df_resultado["es_expresion_creativa"] |
        df_resultado["comentario_normalizado"].str.contains(r"\bperej", na=False)
    ]["comentario_normalizado"].dropna()


    # --- PROCESAR CADA COMENTARIO ---
    for c in subset:
        palabras = re.findall(r'\b[a-záéíóúüñ]+', c.lower())

        for p in palabras:

            # ignorar stopwords y prohibidas
            if p in stopwords or p in palabras_prohibidas:
                continue

            # si la palabra empieza con "perej", unificar como "perej" siempre
            if p.startswith(raiz_perej):
                todas_palabras.append(raiz_perej)
                continue  # NO agregamos la palabra original ("perejil")

            # de lo contrario, palabra normal
            todas_palabras.append(p)


    # --- incluir la raíz aunque aparezca pocas veces ---
    todas_palabras.append(raiz_perej)


    # --- CONTAR Y GRAFICAR ---
    contador = Counter(todas_palabras).most_common(15)

    if contador:
        palabras, frec = zip(*contador)
        ax3.bar(palabras, frec)
        ax3.set_title("Palabras discriminatorias más frecuentes")
        ax3.tick_params(axis='x', rotation=45)
    else:
        ax3.text(0.5, 0.5, "No hay palabras para mostrar", ha="center")


    # -----------------------------------
    # 4️⃣ TORTA DE CATEGORÍAS
    # -----------------------------------
    categorias_counts = df_resultado['categoria_discriminatoria'].value_counts()

    ax4.pie(
        categorias_counts.values,
        labels=categorias_counts.index,
        autopct='%1.1f%%',
        startangle=90
    )
    ax4.set_title("Distribución de categorías")


    st.pyplot(fig)


    # ===========================
    #   EXPORTACIÓN
    # ===========================
    os.makedirs("resultados", exist_ok=True)

    nombre_salida = "resultados/analisis_combinado.csv"
    df_resultado.to_csv(nombre_salida, index=False, encoding='utf-8-sig')

    st.success(f"✅ Resultados combinados guardados en: {nombre_salida}")

else:
    st.info("⬆️ Esperando que subas uno o varios archivos Excel...")
