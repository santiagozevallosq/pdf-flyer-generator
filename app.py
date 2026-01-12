import streamlit as st
import fitz  # PyMuPDF
import pandas as pd
import requests
import tempfile
import os
from urllib.parse import urlparse, parse_qs

# ================= CONFIG =================
COL_IMAGEN = "Imagen"
TIMEOUT = 20

IMG_X = 150
IMG_Y = 170
IMG_W = 420
IMG_H = IMG_W * 1.27777777777

# ================= FUNCIONES =================
def normalize_image_url(url: str) -> str:
    url = url.strip()

    if "drive.google.com/uc" in url and "export=download" in url:
        return url

    if "drive.google.com/file/d/" in url:
        file_id = url.split("/file/d/")[1].split("/")[0]
        return f"https://drive.google.com/uc?export=download&id={file_id}"

    if "drive.google.com" in url:
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        if "id" in qs:
            return f"https://drive.google.com/uc?export=download&id={qs['id'][0]}"

    if url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        return url

    raise ValueError("URL de imagen no válida")


def download_image(url: str) -> bytes:
    url = normalize_image_url(url)
    r = requests.get(url, timeout=TIMEOUT)
    r.raise_for_status()

    if "image" not in r.headers.get("Content-Type", ""):
        raise ValueError("El enlace no devuelve una imagen")

    return r.content


def generate_pdf(pdf_bytes, excel_file):
    df = pd.read_excel(excel_file)
    df[COL_IMAGEN] = df[COL_IMAGEN].astype(str).str.strip()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_in:
        tmp_in.write(pdf_bytes)
        pdf_input_path = tmp_in.name

    output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf").name

    doc = fitz.open(pdf_input_path)

    if len(doc) != len(df):
        raise ValueError("El número de páginas del PDF no coincide con el Excel")

    for i, row in df.iterrows():
        page = doc[i]
        img_bytes = download_image(row[COL_IMAGEN])

        rect = fitz.Rect(
            IMG_X,
            page.rect.height - IMG_Y - IMG_H,
            IMG_X + IMG_W,
            page.rect.height - IMG_Y
        )

        page.insert_image(rect, stream=img_bytes)

    doc.save(output_path)
    doc.close()

    return output_path

# ================= STREAMLIT UI =================
st.set_page_config(page_title="Generador de Flyers PDF", layout="centered")

st.title("🧩 Generador automático de Flyers PDF")
st.write("Sube tu PDF base (Canva) y el Excel con las imágenes.")

pdf_file = st.file_uploader("📄 PDF base", type=["pdf"])
excel_file = st.file_uploader("📊 Excel (data.xlsx)", type=["xlsx"])

if st.button("▶️ Generar PDF"):
    if not pdf_file or not excel_file:
        st.error("Debes subir ambos archivos")
    else:
        try:
            with st.spinner("Procesando..."):
                output_path = generate_pdf(pdf_file.read(), excel_file)

            with open(output_path, "rb") as f:
                st.success("PDF generado correctamente")
                st.download_button(
                    label="📥 Descargar PDF final",
                    data=f,
                    file_name="final_con_imagen.pdf",
                    mime="application/pdf"
                )

        except Exception as e:
            st.error(str(e))
