#Analizador
import pandas as pd
import re

def analizar_comentarios(df, expresiones_creativas, referidas_a_justicia_politica, terminos_normalizados):

    # ---------------------------------------------------------
    # 1) Normalizar nombres de columnas
    # ---------------------------------------------------------
    columnas_originales = df.columns.tolist()
    df.columns = df.columns.str.strip().str.lower()

    # ---------------------------------------------------------
    # 2) Detectar columna del comentario
    # ---------------------------------------------------------
    if "comentario" in df.columns:
        col = "comentario"
    elif "comment" in df.columns:
        col = "comment"
    else:
        raise KeyError(
            f"No existe una columna llamada 'Comentario' o 'Comment'. "
            f"Columnas encontradas: {columnas_originales}"
        )

    # ---------------------------------------------------------
    # 3) Normalización básica
    # ---------------------------------------------------------
    df["comentario_normalizado"] = (
        df[col].astype(str).str.lower()
    )

    # ---------------------------------------------------------
    # 4) Limpieza de listas vacías: usar defaults si están vacías
    # ---------------------------------------------------------
    DEFAULT_EXPRESIONES = [
        "bodoque","bts","capibara","capo","cara de","coqueta","corea","corte","f3o",
        "flequillo","kim","kin","kisi","korea","marrano","milo","ñoño","peluquero",
        "pocoyo","pzk","ponja","ponjas","temu","thiago","tiago","virgo"
    ]
    DEFAULT_RECLAMO = ["acesino","asecino","asesino","bala","bukele","chicas","chivo","corrupto",
        "crimen","femicidio","homicidio","humo","impunidad","justicia","milei",
        "noticia","perejil","pena","pibas","policia","policias","politico"
    ]
    
    DEFAULT_TERMINOS = ["asco","basura","bolita","boliviano","cebolla","evo","fruta","gordo","iguales",
        "indio","lacra","ladrillo","machu","machupichu","mamani","marron","marrónes",
        "mercado","negro","negros","papa","peruca","plaga","quispe","verdu",
        "verdulero","verduleria","villero","zapallito"
    ]

    if not any(s.strip() for s in expresiones_creativas):
        expresiones_creativas = DEFAULT_EXPRESIONES
    if not any(s.strip() for s in referidas_a_justicia_politica):
        referidas_a_justicia_politica = DEFAULT_RECLAMO
    if not any(s.strip() for s in terminos_normalizados):
        terminos_normalizados = DEFAULT_TERMINOS

    # ---------------------------------------------------------
    # 5) Señales (booleans)
    # ---------------------------------------------------------
    df["es_discriminatorio"] = df["comentario_normalizado"].apply(
        lambda x: any(t in x for t in terminos_normalizados)
    )

    df["es_expresion_creativa"] = df["comentario_normalizado"].apply(
        lambda x: any(t in x for t in expresiones_creativas)
    )

    df["es_politico_justicia"] = df["comentario_normalizado"].apply(
        lambda x: any(t in x for t in referidas_a_justicia_politica)
    )

    # ---------------------------------------------------------
    # 6) Función de categorización con jerarquías
    # ---------------------------------------------------------
    def categorizar(texto, row):

        # 1️⃣ Discriminación (incluye expresiones creativas)
        if row["es_discriminatorio"] or row["es_expresion_creativa"]:
            return "Discriminación"

        # 2️⃣ Burlas por aspecto (esta detecta palabras sueltas con regex)
        if re.search(r'\b(cara de|parece|aspecto|cara|feo|horrible)\b', texto):
            return "Burlas / aspecto"

        # 3️⃣ Política / justicia
        if row["es_politico_justicia"]:
            return "Reclamo político / justicia"

        # 4️⃣ No clasificado
        return "No clasificado"

    # ---------------------------------------------------------
    # 7) Aplicar clasificación (siempre devuelve la columna)
    # ---------------------------------------------------------
    df["categoria_discriminatoria"] = df.apply(
        lambda r: categorizar(r["comentario_normalizado"], r),
        axis=1
    )

    return df
