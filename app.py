import streamlit as st
import streamlit.components.v1 as components
from pypdf import PdfReader
from tutor_core import (
    TutorCore, estructura_unidades, interpretar_alcance, clases_de_evaluacion, plan_control,
    texto_pregunta_alcance, texto_aclaracion_alcance, clases_relevantes,
)
try:
    import perfil_estudio as PF  # "Mi mapa de estudio": cuestionario de perfil de estudio
except Exception:
    PF = None
import json
import os
import re
import base64
import zlib
import hashlib
import html
import random
import requests
from io import BytesIO
from datetime import datetime, date, timedelta
from PIL import Image as PILImage
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage

# Configuración de página
st.set_page_config(
    page_title="CogniMorph - Tutor IA DMYF UDLA",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

EXTENSIONES_AUDIO = (".mp3", ".m4a", ".wav", ".ogg")
EXTENSIONES_VIDEO = (".mp4", ".mov", ".webm")

LEEME_MATERIALES_TEXTO = """# Materiales de apoyo (audio/video) — cómo agregarlos

1. Copia tus archivos de audio o video a esta misma carpeta ("materiales").
   Formatos soportados: .mp3, .m4a, .wav, .ogg (audio) y .mp4, .mov, .webm (video).

2. Abre el archivo "materiales.json" (un nivel arriba, junto a cronograma.json) y agrega una
   entrada por cada archivo, siguiendo este formato (puedes copiar y adaptar este ejemplo):

[
  {
    "id": "podcast_potencial_accion",
    "tipo": "podcast",
    "archivo": "podcast_potencial_accion.m4a",
    "tema": "Potencial de acción",
    "titulo": "Podcast: cómo se genera el potencial de acción",
    "descripcion": "Resumen conversacional de 8 minutos sobre las fases del potencial de acción."
  }
]

Campos:
- "id": identificador único, sin espacios ni tildes (lo usa el tutor internamente; el estudiante
  nunca lo ve). No lo repitas entre materiales.
- "tipo": "cancion", "podcast" o "video" — libre, solo ayuda al tutor a nombrarlo bien al
  ofrecerlo (ej. "tienes una canción..." vs "tienes un video...").
- "archivo": el nombre EXACTO del archivo dentro de esta carpeta "materiales" (no la ruta
  completa, solo el nombre del archivo).
- "tema": palabra o frase clave del contenido al que corresponde. El tutor lo usa para saber
  cuándo ofrecerlo — mientras más se parezca a como nombras los temas en tus clases, mejor.
- "titulo" y "descripcion": lo que el tutor le muestra al estudiante cuando lo ofrece.

Material en varias partes (ej. un video largo dividido en 3): en vez de una entrada por parte, usa UNA
sola entrada con "partes" (el estudiante las ve en pestañas, en orden, y cuenta como UN material para
las insignias). "archivo" debe ser el de la primera parte:

  {
    "id": "hito1_video",
    "tipo": "video",
    "archivo": "Hito1 - Video - Parte 1.mp4",
    "partes": [
      {"titulo": "Los huesos", "archivo": "Hito1 - Video - Parte 1.mp4"},
      {"titulo": "Puntos craneométricos", "archivo": "Hito1 - Video - Parte 2.mp4"}
    ],
    "tema": "Neurocráneo",
    "titulo": "Video: Neurocráneo",
    "descripcion": "..."
  }

El tutor SOLO puede ofrecer materiales que estén en materiales.json — nunca inventa uno. Si un
archivo no existe o el "archivo" no coincide con el nombre real, el material simplemente no se
podrá reproducir (se avisa en el chat, no rompe la app).

Nota de compatibilidad: los .m4a se reproducen bien en Chrome, Edge y Safari; en Firefox pueden
dar problemas según el códec — si buscas máxima compatibilidad de audio, mp3 es más seguro.
"""

# --- AUTO-CREACIÓN DE ESTRUCTURA DE DATOS INICIAL ---
def inicializar_archivos_datos():
    os.makedirs(DATA_DIR, exist_ok=True)
    
    materias_setup = {
        "MYF205": {
            "nombre": "MYF205 - Anatomía de Cabeza y Cuello",
            "cronograma": [
                {"evento": "Control 1: Osteología Craneal y Forámenes", "fecha": "12 de Septiembre", "ponderacion": "15%"},
                {"evento": "Taller Práctico 1: Músculos Mímica y Masticación", "fecha": "26 de Septiembre", "ponderacion": "10%"},
                {"evento": "Solemne 1: Pares Craneales V, VII y Vascularización", "fecha": "10 de Octubre", "ponderacion": "35%"},
                {"evento": "Examen Final Integrado", "fecha": "28 de Noviembre", "ponderacion": "40%"}
            ],
            "estudiantes": [
                {"id": "21045892", "nombre": "Juan Pérez", "carrera": "Fonoaudiología", "promedio_previo": 3.4, "riesgo": "ALTO", "tema_debil": "Forámenes de la base del cráneo y Nervio Trigémino"},
                {"id": "20874519", "nombre": "Camila Soto", "carrera": "Fonoaudiología", "promedio_previo": 4.5, "riesgo": "MEDIO", "tema_debil": "Músculos suprahioideos e infrahioideos"},
                {"id": "21980341", "nombre": "María Silva", "carrera": "Fonoaudiología", "promedio_previo": 6.2, "riesgo": "BAJO", "tema_debil": "Ninguno"}
            ]
        },
        "MYF2069": {
            "nombre": "MYF2069 - Fisiología General",
            "cronograma": [
                {"evento": "Control 1: Homeostasis y Transporte de Membrana", "fecha": "15 de Septiembre", "ponderacion": "15%"},
                {"evento": "Taller 1: Potencial de Acción y Sinapsis", "fecha": "29 de Septiembre", "ponderacion": "10%"},
                {"evento": "Solemne 1: Fisiología Muscular y Cardiovascular", "fecha": "14 de Octubre", "ponderacion": "35%"},
                {"evento": "Examen Final Integrado", "fecha": "02 de Diciembre", "ponderacion": "40%"}
            ],
            "estudiantes": [
                {"id": "21045892", "nombre": "Juan Pérez", "carrera": "Licenciatura en Ciencias de la Actividad Física", "promedio_previo": 3.6, "riesgo": "ALTO", "tema_debil": "Biofísica del Potencial de Acción y Bomba Na+/K+"},
                {"id": "20874519", "nombre": "Camila Soto", "carrera": "Licenciatura en Ciencias de la Actividad Física", "promedio_previo": 4.8, "riesgo": "MEDIO", "tema_debil": "Transmisión Sináptica y Neurotransmisores"},
                {"id": "21980341", "nombre": "María Silva", "carrera": "Licenciatura en Ciencias de la Actividad Física", "promedio_previo": 6.0, "riesgo": "BAJO", "tema_debil": "Ninguno"}
            ]
        }
    }

    for cod, info in materias_setup.items():
        mat_folder = os.path.join(DATA_DIR, cod)
        pdf_folder = os.path.join(mat_folder, "clases_pdf")
        os.makedirs(pdf_folder, exist_ok=True)

        cron_file = os.path.join(mat_folder, "cronograma.json")
        if not os.path.exists(cron_file):
            with open(cron_file, "w", encoding="utf-8") as f:
                json.dump(info["cronograma"], f, indent=4, ensure_ascii=False)

        alumn_file = os.path.join(mat_folder, "alumnos_riesgo.json")
        if not os.path.exists(alumn_file):
            with open(alumn_file, "w", encoding="utf-8") as f:
                json.dump(info["estudiantes"], f, indent=4, ensure_ascii=False)

        # Carpeta + índice para material de apoyo (audio/video). Se crea vacía: el tutor no
        # ofrece nada hasta que el profesor agregue archivos y sus entradas en materiales.json.
        materiales_folder = os.path.join(mat_folder, "materiales")
        os.makedirs(materiales_folder, exist_ok=True)

        materiales_file = os.path.join(mat_folder, "materiales.json")
        if not os.path.exists(materiales_file):
            with open(materiales_file, "w", encoding="utf-8") as f:
                json.dump([], f, indent=4, ensure_ascii=False)

        leeme_file = os.path.join(materiales_folder, "LEEME_materiales.md")
        if not os.path.exists(leeme_file):
            with open(leeme_file, "w", encoding="utf-8") as f:
                f.write(LEEME_MATERIALES_TEXTO)

inicializar_archivos_datos()

# --- FUNCIONES DE IMÁGENES ---
def buscar_imagen_inteligente(palabras_clave):
    directorios = [BASE_DIR, os.getcwd()]
    extensiones = ('.png', '.jpg', '.jpeg', '.webp', '.svg')
    for d in directorios:
        if os.path.exists(d):
            try:
                for archivo in os.listdir(d):
                    nombre_min = archivo.lower()
                    if nombre_min.endswith(extensiones):
                        for kw in palabras_clave:
                            if kw.lower() in nombre_min:
                                return os.path.join(d, archivo)
            except Exception:
                pass
    return None

def get_base64_image(image_path):
    if image_path and os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return None

ruta_udla = buscar_imagen_inteligente(["udla", "universidad"])
ruta_cognimorph = buscar_imagen_inteligente(["cogni", "morph", "banner"]) or buscar_imagen_inteligente(["dmyf"])
def _preparar_avatar_cuadrado(ruta):
    """
    El avatar del chat es un cuadrito/círculo pequeño. Si la imagen no es cuadrada (el hexágono de
    DMYF es vertical, 529x613), Streamlit la recorta y se ve incompleta. Acá se centra la imagen
    completa en un lienzo cuadrado blanco con un margen, para que el hexágono se vea entero.
    Además se elige SIEMPRE un archivo "avatar" (antes podía tomar el logo horizontal cognimorph.png
    según el orden en que el sistema listara los archivos).
    """
    try:
        from PIL import Image
        im = Image.open(ruta).convert("RGBA")
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        w, h = im.size
        lado = int(max(w, h) * 1.12)
        lienzo = Image.new("RGBA", (lado, lado), (255, 255, 255, 255))
        lienzo.paste(im, ((lado - w) // 2, (lado - h) // 2), im)
        return lienzo.resize((256, 256), Image.LANCZOS).convert("RGB")
    except Exception:
        return ruta

_ruta_avatar_origen = (
    buscar_imagen_inteligente(["avatar"])
    or buscar_imagen_inteligente(["icono", "hex"])
    or buscar_imagen_inteligente(["dmyf"])
)
ruta_avatar = _preparar_avatar_cuadrado(_ruta_avatar_origen) if _ruta_avatar_origen else "🧠"

logo_udla_b64 = get_base64_image(ruta_udla)
udla_img_html = f'<img src="data:image/png;base64,{logo_udla_b64}" style="height: 38px;">' if logo_udla_b64 else '<span style="color:#EA580C; font-weight:bold; font-size:1.4rem;">UDLA</span>'

# --- ESTILOS VISUALES INSTITUCIONALES (CSS UDLA CORREGIDO) ---
st.markdown(f"""
<style>
    /* Ocultar menú superior pero mantener visible el botón de abrir sidebar */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    
    header[data-testid="stHeader"] {{
        background: transparent !important;
        height: 0px !important;
    }}
    
    /* Botón flotante para recuperar/abrir la barra lateral */
    [data-testid="stSidebarCollapsedControl"] {{
        display: block !important;
        visibility: visible !important;
        color: #EA580C !important;
        background-color: white !important;
        border: 1.5px solid #EA580C !important;
        border-radius: 8px !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.15) !important;
        top: 12px !important;
        left: 12px !important;
        z-index: 1000000 !important;
    }}
    
    .block-container {{
        padding-top: 0rem;
        padding-bottom: 6rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }}

    .udla-header {{
        background-color: #2D2D2D;
        color: white;
        padding: 12px 25px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-left: -2rem;
        margin-right: -2rem;
        margin-top: -1rem;
        margin-bottom: 25px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.15);
    }}
    .udla-header h1 {{
        font-size: 1.45rem;
        font-weight: 700;
        margin: 0;
        color: #FFFFFF !important;
    }}
    .udla-logo-box {{
        background-color: white;
        padding: 6px 16px;
        border-radius: 6px;
        display: flex;
        align-items: center;
    }}

    section[data-testid="stSidebar"] {{
        background-color: #FAFAFA;
        border-right: 3px solid #EA580C;
    }}
    .sidebar-card-title {{
        font-size: 1.05rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        gap: 8px;
    }}

    .active-subject-badge {{
        background-color: #EBF5FF;
        border: 1px solid #D0E7FF;
        color: #1E40AF;
        padding: 10px 18px;
        border-radius: 8px;
        font-size: 0.92rem;
        font-weight: 600;
        margin-bottom: 15px;
        display: inline-block;
        width: 100%;
    }}

    .alert-card-riesgo {{
        background-color: #FEF2F2;
        border: 1.5px solid #EF4444;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 20px;
        color: #991B1B;
    }}

    /* Tarjeta que invita a la prueba (estilo claro, a tono con el resto de la página) */
    .cognimorph-banner-control {{
        background: #EEF2FF;
        border: 2px solid #C7D2FE;
        border-radius: 18px;
        padding: 14px 20px;
        margin-bottom: 14px;
        color: #312E81;
        box-shadow: 0 5px 0 #C7D2FE;
    }}
    .cognimorph-banner-control .titulo-banner {{
        font-size: 1.02rem;
        font-weight: 800;
        margin-bottom: 4px;
        color: #3730A3;
    }}
    .cognimorph-banner-control .texto-banner {{
        font-size: 0.9rem;
        color: #475569;
    }}
    .st-key-cognimorph_selector_alcance {{
        background: #FFFFFF; border: 2px solid #C7D2FE; border-radius: 18px; padding: 14px 18px 8px; margin: 6px 0 14px;
        box-shadow: 0 5px 0 #E0E7FF;
    }}

    /* Términos pareados (render_pareados): por defecto el selectbox de Streamlit corta con "..."
       cualquier definición que no quepa en una sola línea — con definiciones largas, el estudiante
       no alcanza a leer la alternativa completa. Esto fuerza que tanto el valor ya elegido (cerrado)
       como cada opción de la lista desplegable (abierta) puedan ocupar más de una línea. */
    div[data-baseweb="select"] > div {{
        height: auto !important;
        min-height: 42px !important;
    }}
    div[data-baseweb="select"] > div > div {{
        white-space: normal !important;
        word-break: break-word !important;
        line-height: 1.3 !important;
    }}
    div[data-baseweb="popover"] li,
    div[data-baseweb="popover"] div[role="option"] {{
        white-space: normal !important;
        word-break: break-word !important;
        line-height: 1.3 !important;
        min-height: 38px !important;
    }}

    .stButton>button {{
        border: 1.5px solid #EA580C;
        border-radius: 8px;
        color: #EA580C;
        background-color: white;
        font-weight: 600;
        font-size: 0.85rem;
        padding: 8px 12px;
        width: 100%;
        transition: all 0.25s ease;
    }}
    .stButton>button:hover {{
        background-color: #EA580C;
        color: white;
        border-color: #EA580C;
        box-shadow: 0 4px 10px rgba(234, 88, 12, 0.25);
    }}

    .stChatInput {{
        margin-bottom: 40px !important;
    }}

    /* Avatar del chat: más grande, circular y sin recortar la imagen (cubre versiones de Streamlit
       donde el avatar es el <img> mismo o un contenedor con <img> adentro) */
    [data-testid="stChatMessageAvatarImage"],
    [data-testid="stChatMessageAvatarAssistant"],
    [data-testid="stChatMessageAvatarUser"] {{
        width: 2.9rem !important;
        height: 2.9rem !important;
        box-sizing: border-box !important;
        background: #FFFFFF !important;
        border: 2px solid #FDBA74 !important;
        border-radius: 50% !important;
        overflow: hidden !important;
    }}
    [data-testid="stChatMessageAvatarImage"],
    [data-testid="stChatMessageAvatarAssistant"] img {{
        object-fit: contain !important;
        padding: 3px !important;
    }}
    [data-testid="stChatMessageAvatarAssistant"] img {{
        width: 100% !important;
        height: 100% !important;
    }}

    .udla-footer {{
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: #2D2D2D;
        color: #FFFFFF;
        padding: 12px 35px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.92rem;
        font-weight: 600;
        z-index: 999999;
        box-shadow: 0 -2px 6px rgba(0,0,0,0.25);
    }}

    /* Reproductor flotante de materiales de apoyo (audio/video) — ver render_material() */
    .st-key-cognimorph_reproductor_flotante {{
        position: fixed !important;
        bottom: 190px;
        right: 22px;
        width: 350px;
        max-width: 90vw;
        max-height: 52vh;
        overflow-y: auto;
        background-color: #FFFFFF;
        border: 2px solid #EA580C;
        border-radius: 14px;
        padding: 14px 16px 6px 16px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.28);
        z-index: 1000010;
    }}
    .cognimorph-flotante-titulo {{
        font-weight: 800;
        color: #7C2D12;
        font-size: 0.95rem;
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 2px;
    }}
    .cognimorph-flotante-item-titulo {{
        font-weight: 700;
        color: #1E293B;
        font-size: 0.95rem;
    }}
    .cognimorph-flotante-item-desc {{
        color: #57534E;
        font-size: 0.82rem;
        margin-bottom: 4px;
    }}
    .cognimorph-flotante-hint {{
        color: #C2410C;
        font-size: 0.78rem;
        font-weight: 700;
        margin: 4px 0 10px 0;
    }}
    .st-key-cognimorph_reproductor_flotante .stButton>button {{
        border: none;
        color: #9A3412;
        background-color: #FFEDD5;
        font-weight: 700;
        padding: 2px 10px;
        width: auto;
        font-size: 0.85rem;
    }}
    .st-key-cognimorph_reproductor_flotante .stButton>button:hover {{
        background-color: #EA580C;
        color: white;
        box-shadow: none;
    }}

    /* Tarjeta llamativa dentro del chat cuando se ofrece/abre un material de apoyo */
    .cognimorph-tarjeta-material {{
        background: linear-gradient(135deg, #FFF7ED 0%, #FFEDD5 100%);
        border: 2.5px solid #EA580C;
        border-radius: 14px;
        padding: 16px 20px;
        margin: 12px 0;
        box-shadow: 0 4px 14px rgba(234,88,12,0.22);
        animation: cognimorph-pulso-material 1.6s ease-in-out 3;
    }}
    @keyframes cognimorph-pulso-material {{
        0%, 100% {{ box-shadow: 0 4px 14px rgba(234,88,12,0.22); }}
        50% {{ box-shadow: 0 4px 26px rgba(234,88,12,0.55); }}
    }}
    .cognimorph-tarjeta-material .badge-material {{
        display: inline-block;
        background-color: #EA580C;
        color: #FFFFFF;
        font-size: 0.7rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        padding: 3px 11px;
        border-radius: 999px;
        margin-bottom: 10px;
        text-transform: uppercase;
    }}
    .cognimorph-tarjeta-material .fila-titulo-material {{
        display: flex;
        align-items: center;
        gap: 10px;
    }}
    .cognimorph-tarjeta-material .icono-material {{
        font-size: 2.1rem;
        line-height: 1;
    }}
    .cognimorph-tarjeta-material .titulo-material {{
        font-weight: 800;
        color: #7C2D12;
        font-size: 1.15rem;
    }}
    .cognimorph-tarjeta-material .desc-material {{
        color: #9A3412;
        font-size: 0.92rem;
        margin-top: 6px;
    }}
    .cognimorph-tarjeta-material .cta-material {{
        display: inline-block;
        margin-top: 12px;
        font-size: 0.88rem;
        color: #FFFFFF;
        background-color: #EA580C;
        font-weight: 700;
        padding: 8px 14px;
        border-radius: 8px;
    }}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&display=swap');
    .stApp { font-family: 'Nunito', 'Segoe UI', system-ui, sans-serif; background-color: #F1F5FF;
        background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='80' height='92'><path d='M40 4l34 20v44L40 88 6 68V24z' fill='none' stroke='%23DDE6FF' stroke-width='2'/></svg>"); }
    section[data-testid="stSidebar"] { background-color: #EEF2FF !important; border-right: none !important; }
    section[data-testid="stSidebar"] > div { padding-top: 0.5rem; }
    .block-container { padding-top: 1.2rem !important; }

    /* Tarjetas 3D */
    .logo-card, .logo-udla-card, .gam-card,
    .st-key-card_asignatura, .st-key-card_estudiante, .st-key-card_guia {
        background: #FFFFFF; border-radius: 22px; box-shadow: 0 6px 0 #E0E7FF; padding: 12px 14px; margin-bottom: 14px;
    }
    .logo-card img { width: 100%; display: block; }
    .logo-udla-card { text-align: center; margin-top: 10px; }
    .sidebar-card-title { color: #4338CA; font-weight: 800; font-size: 0.98rem; margin-bottom: 6px; }

    /* Nivel / XP */
    .gam-nivel { display: flex; align-items: center; gap: 12px; }
    .gam-nivel-num { width: 54px; height: 54px; flex: none; border-radius: 50%; display: grid; place-items: center;
        background: linear-gradient(135deg, #F97316, #FBBF24); color: #fff; font-weight: 900; font-size: 1.5rem; box-shadow: 0 4px 0 #C2410C; }
    .gam-nivel-info { flex: 1; font-size: 0.95rem; color: #1E293B; }
    .gam-nivel-info span { font-size: 0.74rem; color: #64748B; }
    .gam-xp { height: 10px; background: #E0E7FF; border-radius: 99px; margin: 5px 0 3px; overflow: hidden; }
    .gam-xp i { display: block; height: 100%; background: #22C55E; border-radius: 99px; transition: width .6s ease; }
    .gam-titulo { color: #4338CA; font-weight: 800; font-size: 0.95rem; margin-bottom: 8px; }
    .gam-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    .gam-ins { text-align: center; border-radius: 14px; padding: 8px 2px 6px; }
    .gam-ins span { font-size: 1.7rem; line-height: 1.1; display: block; }
    .gam-ins small { display: block; font-size: 0.64rem; font-weight: 700; line-height: 1.15; margin-top: 3px; }
    .gam-ins.on { background: linear-gradient(135deg, #FFF7ED, #FFEDD5); border: 2px solid #FDBA74; color: #9A3412; }
    .gam-ins.off { background: #F1F5F9; border: 2px dashed #CBD5E1; color: #94A3B8; }
    .gam-ins.off span { filter: grayscale(1); opacity: .6; font-size: 1.4rem; }
    .gam-reto { background: #EEF2FF; border: 2px solid #C7D2FE; font-size: 0.86rem; color: #312E81; box-shadow: 0 6px 0 #C7D2FE; }
    section[data-testid="stSidebar"] [data-testid="stExpander"] { background: #FFFFFF; border: none !important; border-radius: 18px;
        box-shadow: 0 6px 0 #E0E7FF; margin-bottom: 14px; }
    section[data-testid="stSidebar"] [data-testid="stExpander"] summary { font-weight: 800; color: #4338CA; }

    /* Ruta del curso: todas las clases por unidad */
    .ruta-clases { margin-bottom: 14px; }
    .ruta-titulo { font-weight: 800; color: #4338CA; font-size: 0.92rem; margin-bottom: 8px; }
    .ruta-titulo span { font-weight: 600; font-size: 0.72rem; color: #64748B; margin-left: 6px; }
    .ruta-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 10px; }
    .ruta-unidad { background: #FFFFFF; border-radius: 16px; padding: 8px 10px 10px; box-shadow: 0 5px 0 #E0E7FF; }
    .ruta-unidad.actual { border: 2px solid #F97316; box-shadow: 0 5px 0 #FDBA74; }
    .ruta-u-titulo { font-weight: 800; color: #3730A3; font-size: 0.82rem; margin-bottom: 5px; }
    .ruta-clase { font-size: 0.74rem; line-height: 1.25; border-radius: 9px; padding: 4px 7px; margin-bottom: 4px; color: #475569; background: #F8FAFC; }
    .ruta-clase.ok { background: #DCFCE7; color: #166534; }
    .ruta-clase.ahora { background: linear-gradient(135deg, #F97316, #FB923C); color: #fff; font-weight: 700; }
    .ruta-eval-fecha { font-size: 0.7rem; color: #64748B; font-weight: 600; white-space: nowrap; }
    .ruta-eval-fecha.proxima { color: #C2410C; font-weight: 800; }
    .ruta-eval-cab { display: flex; align-items: baseline; justify-content: space-between; gap: 14px; white-space: nowrap; margin-bottom: 4px; }
    .ruta-evaluaciones { margin-bottom: 14px; }
    /* cada fila = un bloque: CAT n, CAT n+3 (EPOE n) y MiniEPOE n */
    .ruta-chips { display: flex; flex-wrap: wrap; gap: 5px; }
    .ruta-chip { font-size: 0.78rem; border-radius: 9px; padding: 4px 11px; color: #334155; background: #E8ECF4; }
    /* evaluación ya realizada: se pinta toda la tarjeta (se entiende que sus clases ya se revisaron) */
    .ruta-unidad.hecha { background: #DCFCE7; box-shadow: 0 5px 0 #BBF7D0; }
    .ruta-unidad.hecha .ruta-u-titulo { color: #166534; }
    .ruta-unidad.hecha .ruta-eval-fecha { color: #3F6F4F; }
    .ruta-unidad.hecha .ruta-chip { background: rgba(255,255,255,.75); color: #166534; }
    /* inline-grid + 1fr: las 3 columnas miden lo mismo, ajustadas a la tarjeta con más contenido horizontal */
    .ruta-grid.ruta-grid-eval { display: inline-grid; grid-template-columns: repeat(3, 1fr); gap: 8px; max-width: 100%; }
    .ruta-grid-eval .ruta-unidad { padding: 6px 10px 7px; border-radius: 14px; box-shadow: 0 4px 0 #E0E7FF; }
    .ruta-grid-eval .ruta-unidad.actual { box-shadow: 0 4px 0 #FDBA74; }
    .ruta-grid-eval .ruta-unidad.hecha { box-shadow: 0 4px 0 #BBF7D0; }
    .ruta-grid-eval .ruta-chips { gap: 4px; }
    .ruta-grid-eval .ruta-chip { padding: 2px 9px; font-size: 0.74rem; }
    @media (max-width: 640px) { .ruta-grid.ruta-grid-eval { display: grid; grid-template-columns: 1fr; } .ruta-eval-cab { white-space: normal; } }

    /* Riesgo del estudiante (solo ?admin=1): la tarjeta cambia de color según el nivel */
    .riesgo-marca { border-radius: 12px; padding: 7px 10px; font-size: 0.82rem; margin-top: 4px; line-height: 1.3; }
    .riesgo-marca span { font-size: 0.74rem; opacity: .85; }
    .riesgo-marca.alto { background: #FEE2E2; color: #991B1B; border: 2px solid #FCA5A5; }
    .riesgo-marca.medio { background: #FEF3C7; color: #92400E; border: 2px solid #FCD34D; }
    .riesgo-marca.bajo { background: #DCFCE7; color: #166534; border: 2px solid #86EFAC; }
    .st-key-card_estudiante:has(.riesgo-marca.alto) { background: #FFF1F2 !important; box-shadow: 0 6px 0 #FECACA !important; }
    .st-key-card_estudiante:has(.riesgo-marca.medio) { background: #FFFBEB !important; box-shadow: 0 6px 0 #FDE68A !important; }
    .st-key-card_estudiante:has(.riesgo-marca.bajo) { background: #F0FDF4 !important; box-shadow: 0 6px 0 #BBF7D0 !important; }

    /* Asignatura activa */
    .active-subject-badge { background: #FFFFFF !important; border: 2px solid #C7D2FE !important; color: #3730A3 !important;
        border-radius: 16px !important; box-shadow: 0 5px 0 #E0E7FF; }

    /* Botones */
    .stButton>button, .stDownloadButton>button { border: 2px solid #C7D2FE !important; color: #4338CA !important; background: #FFFFFF !important;
        border-radius: 14px !important; box-shadow: 0 4px 0 #E0E7FF; font-weight: 800 !important; }
    .stButton>button:hover, .stDownloadButton>button:hover { background: #F97316 !important; color: #FFFFFF !important;
        border-color: #EA580C !important; box-shadow: 0 4px 0 #C2410C !important; transform: translateY(-1px); }

    /* Chat */
    [data-testid="stChatMessage"] { background: #FFFFFF; border-radius: 22px; box-shadow: 0 5px 0 #E0E7FF; padding: 14px 18px; margin-bottom: 12px; }
    [data-testid="stChatMessage"]:has([aria-label="Chat message from user"]),
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { background: #4F46E5; box-shadow: 0 5px 0 #3730A3; }
    [data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) [data-testid="stChatMessageContent"] *,
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) * { color: #FFFFFF !important; }
    [data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent !important; }
    [data-testid="stChatInput"] { border-radius: 20px !important; box-shadow: 0 5px 0 #E0E7FF; border: 2px solid #C7D2FE; background: #FFFFFF; }
    .udla-footer { background-color: #312E81 !important; }
    /* ===== Menús desplegables (Ruta del curso / Rutas de evaluaciones) ===== */
    .st-key-menu_ruta_curso, .st-key-menu_ruta_eval { margin-bottom: 10px; }
    .st-key-menu_ruta_curso [data-testid="stExpander"], .st-key-menu_ruta_eval [data-testid="stExpander"] {
        background: #FFFFFF; border: 2px solid #C7D2FE !important; border-radius: 18px; box-shadow: 0 5px 0 #E0E7FF; overflow: hidden; }
    .st-key-menu_ruta_curso [data-testid="stExpander"] summary, .st-key-menu_ruta_eval [data-testid="stExpander"] summary {
        padding: 14px 20px; color: #3730A3; cursor: pointer; transition: background .15s; }
    .st-key-menu_ruta_curso [data-testid="stExpander"] summary:hover, .st-key-menu_ruta_eval [data-testid="stExpander"] summary:hover {
        background: #EEF2FF; }
    .st-key-menu_ruta_curso [data-testid="stExpander"] summary p, .st-key-menu_ruta_eval [data-testid="stExpander"] summary p {
        font-size: 1.12rem; line-height: 1.3; margin: 0; }
    .st-key-menu_ruta_curso [data-testid="stExpander"] summary p span, .st-key-menu_ruta_eval [data-testid="stExpander"] summary p span {
        font-size: 0.82rem; font-weight: 600; }
    .st-key-menu_ruta_curso [data-testid="stExpander"] details[open] summary, .st-key-menu_ruta_eval [data-testid="stExpander"] details[open] summary {
        border-bottom: 2px solid #E0E7FF; }

    /* ===== Saludo: textos clicables ===== */
    .st-key-saludo_acciones { gap: 0.05rem !important; margin: 4px 0 8px; }
    .st-key-saludo_acciones .stButton { margin: 0; }
    .st-key-saludo_acciones .stButton > button { line-height: 1.3 !important; }
    .st-key-saludo_acciones .stButton > button { background: transparent !important; border: none !important; box-shadow: none !important;
        color: #1E293B !important; font-weight: 600 !important; justify-content: flex-start !important; text-align: left !important;
        padding: 5px 10px !important; min-height: 0 !important; width: 100%; border-radius: 10px !important; transform: none !important; }
    .st-key-saludo_acciones .stButton > button p { text-align: left; font-size: 1rem; }
    .st-key-saludo_acciones .stButton > button:hover { background: #FFF7ED !important; color: #C2410C !important; box-shadow: none !important;
        transform: none !important; cursor: pointer; }
    .st-key-saludo_acciones .stButton > button:hover p { text-decoration: underline; }
    .st-key-apertura_botones { flex-direction: row !important; flex-wrap: wrap; gap: 8px !important; margin: 8px 0 2px; }
    .st-key-apertura_botones .stButton > button { border-radius: 999px !important; border: 2px solid #C7D2FE !important; background: #FFFFFF !important;
        color: #3730A3 !important; font-weight: 700 !important; padding: 6px 16px !important; min-height: 0 !important; box-shadow: 0 3px 0 #E0E7FF !important; }
    .st-key-apertura_botones .stButton > button:hover { border-color: #F97316 !important; color: #C2410C !important; background: #FFF7ED !important; }
    .saludo-detalle { margin: 0 0 12px 44px; font-size: 0.86rem; color: #64748B; line-height: 1.35; border-left: 3px solid #C7D2FE; padding-left: 10px; }
    @media (max-width: 640px) { .saludo-detalle { margin-left: 10px; } }

    /* ===== Mi mapa de estudio ===== */
    .st-key-card_perfil { background: #FFFFFF; border-radius: 22px; box-shadow: 0 6px 0 #E0E7FF; padding: 12px 14px; margin-bottom: 14px; }
    .st-key-perfil_hero { background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 55%, #F97316 130%); border-radius: 22px;
        padding: 18px 22px 16px; margin-bottom: 14px; box-shadow: 0 6px 0 #3730A3; color: #FFFFFF; }
    .pf-hero-t { font-size: 1.25rem; font-weight: 900; margin-bottom: 4px; color: #FFFFFF; }
    .pf-hero-s { font-size: 0.93rem; color: #E0E7FF; margin-bottom: 10px; line-height: 1.35; max-width: 880px; }
    .pf-hero-s b { color: #FFFFFF; }
    .pf-hero-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
    .pf-hero-chips span { background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.35); border-radius: 99px;
        padding: 2px 11px; font-size: 0.78rem; font-weight: 700; color: #FFFFFF; }
    .pf-brujula { display: inline-block; animation: pf-giro 3.2s ease-in-out infinite; transform-origin: 50% 50%; }
    @keyframes pf-giro { 0%,100% { transform: rotate(-14deg); } 50% { transform: rotate(18deg); } }
    @media (prefers-reduced-motion: reduce) { .pf-brujula { animation: none; } }
    .st-key-perfil_hero .stButton>button { background: #FFFFFF !important; color: #C2410C !important; border: 2px solid #FFEDD5 !important;
        box-shadow: 0 4px 0 #C2410C !important; font-size: 1rem !important; padding: 0.45rem 1.2rem !important; }
    .st-key-perfil_hero .stButton>button:hover { background: #FFF7ED !important; color: #9A3412 !important; }

    .st-key-perfil_panel { background: #FFFFFF; border: 2px solid #C7D2FE; border-radius: 22px; padding: 16px 20px 12px;
        margin-bottom: 16px; box-shadow: 0 6px 0 #E0E7FF; }
    .pf-prog { display: flex; gap: 6px; margin-bottom: 10px; }
    .pf-paso { flex: 1; height: 8px; border-radius: 99px; background: #E0E7FF; }
    .pf-paso.hecho { background: #22C55E; } .pf-paso.actual { background: linear-gradient(90deg, #F97316, #FBBF24); }
    .pf-q-cab { display: flex; gap: 10px; align-items: center; margin-bottom: 4px; }
    .pf-q-cab > span { font-size: 1.8rem; }
    .pf-q-t { font-weight: 900; color: #3730A3; font-size: 1.05rem; }
    .pf-q-s { color: #475569; font-size: 0.9rem; }
    .pf-escala { font-size: 0.76rem; color: #64748B; background: #F1F5F9; border-radius: 10px; padding: 5px 10px; margin: 6px 0 8px; }
    .pf-escala b { color: #4338CA; }
    .st-key-perfil_panel [data-testid="stRadio"] { border-top: 1px solid #EEF2FF; padding: 6px 0 2px; }
    .st-key-perfil_panel [data-testid="stRadio"] label p { font-size: 0.92rem; }
    .st-key-perfil_panel [data-testid="stRadio"] > label { font-weight: 700; color: #1E293B; }

    .pf-carta { background: linear-gradient(135deg, #EEF2FF, #FFF7ED); border: 2px solid #C7D2FE; border-radius: 20px; padding: 14px 16px 12px; margin-bottom: 12px; }
    .pf-cab { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }
    .pf-cab-ic { font-size: 2.2rem; }
    .pf-cab-t { font-weight: 900; font-size: 1.3rem; color: #3730A3; line-height: 1.1; }
    .pf-cab-s { color: #64748B; font-size: 0.82rem; }
    .pf-aviso { background: #FEF3C7; border: 2px solid #FCD34D; color: #92400E; border-radius: 12px; padding: 6px 10px; font-size: 0.82rem; margin-bottom: 8px; }
    .pf-dos { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; }
    .pf-dest { background: #FFFFFF; border-radius: 16px; padding: 10px 12px; }
    .pf-dest small { display: block; font-weight: 800; font-size: 0.74rem; letter-spacing: .02em; margin-bottom: 2px; }
    .pf-dest b { display: block; font-size: 1.02rem; color: #1E293B; margin-bottom: 3px; }
    .pf-dest span { font-size: 0.84rem; color: #475569; line-height: 1.3; display: block; }
    .pf-super { border: 2px solid #86EFAC; } .pf-super small { color: #166534; }
    .pf-mision { border: 2px solid #FDBA74; } .pf-mision small { color: #C2410C; }
    .pf-bloque { background: #FFFFFF; border-radius: 18px; padding: 10px 14px 10px; margin-bottom: 10px; box-shadow: 0 4px 0 #E0E7FF; }
    .pf-bt { font-weight: 900; color: #4338CA; font-size: 0.98rem; margin-bottom: 6px; }
    .pf-bt-recs { margin: 8px 0 6px; font-size: 1.05rem; }
    .pf-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
    .pf-chip { background: #FFEDD5; color: #9A3412; border: 2px solid #FDBA74; border-radius: 99px; padding: 2px 12px; font-weight: 800; font-size: 0.85rem; }
    .pf-fila { display: grid; grid-template-columns: minmax(150px, 1.1fr) 2fr 105px; gap: 8px; align-items: center; padding: 3px 0; }
    .pf-fila.pf-top .pf-et { color: #C2410C; font-weight: 800; }
    .pf-et { font-size: 0.86rem; color: #334155; }
    .pf-barra { height: 10px; background: #E8ECF4; border-radius: 99px; overflow: hidden; }
    .pf-barra i { display: block; height: 100%; border-radius: 99px; background: #818CF8; }
    .pf-barra i.alta { background: #22C55E; } .pf-barra i.media { background: #818CF8; } .pf-barra i.baja { background: #FB923C; } .pf-barra i.neutra { background: #94A3B8; }
    .pf-val { font-size: 0.74rem; font-weight: 800; text-align: right; color: #475569; }
    .pf-val.alta { color: #166534; } .pf-val.baja { color: #C2410C; }
    .pf-nota { font-size: 0.76rem; color: #64748B; margin-top: 6px; line-height: 1.3; }
    .pf-rec-g { font-size: 0.7rem; font-weight: 800; color: #6366F1; text-transform: uppercase; letter-spacing: .03em; }
    .pf-rec-t { font-weight: 900; color: #1E293B; font-size: 0.98rem; margin: 2px 0; }
    .pf-rec-x { font-size: 0.84rem; color: #475569; margin-bottom: 6px; line-height: 1.3; }
    div[class*="st-key-pf_rec_"]:not([class*="btn"]) { background: #F8FAFF; border: 2px solid #E0E7FF; border-radius: 16px; padding: 10px 12px 6px; margin-bottom: 8px; }
    @media (max-width: 640px) { .pf-fila { grid-template-columns: 1fr 1fr; } .pf-fila .pf-barra { grid-column: 1 / 2; } .pf-fila .pf-val { grid-column: 2 / 3; text-align: left; } .pf-et { grid-column: 1 / 3; } }
</style>
""", unsafe_allow_html=True)

# --- CARGAR RECURSOS DEL CURSO AUTOMÁTICAMENTE ---
def cargar_cronograma(cod_materia):
    ruta = os.path.join(DATA_DIR, cod_materia, "cronograma.json")
    if os.path.exists(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def cargar_contenidos_evaluaciones(cod_materia):
    """
    Lee data/{cod_materia}/contenidos_evaluaciones.json: el detalle de QUÉ contenidos (unidades/
    temas) entran en cada instrumento de evaluación (CAT, EPOE, Ejercicios, etc.). Esto es
    DISTINTO del cronograma.json (que trae las FECHAS) — el profesor dejó explícito que un
    documento no se correlaciona directamente con el otro (nombres/agrupaciones distintas), así
    que se cargan y se le entregan al tutor como dos fuentes separadas: cronograma.json para
    fechas, este archivo para contenidos. Si no existe (como en MYF2069 por ahora), devuelve []
    y el tutor simplemente no tiene esa fuente disponible para esa asignatura.
    """
    ruta = os.path.join(DATA_DIR, cod_materia, "contenidos_evaluaciones.json")
    if os.path.exists(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _alias_evaluacion(nombre):
    """
    A partir de un nombre de evaluación como "CAT 4 (EPOE 1)", genera las formas alternativas con
    las que un estudiante podría referirse a ella en el chat: el nombre completo, lo que está
    entre paréntesis ("EPOE 1"), lo que está antes del paréntesis ("CAT 4"), y lo que está antes
    de ":" si lo hay (ej. "Ejercicio 1" en "Ejercicio 1: MiniEpoe").
    """
    alias = {nombre}
    m = re.search(r"^(.*?)\s*\(([^)]+)\)\s*$", nombre)
    if m:
        alias.add(m.group(1).strip())
        alias.add(m.group(2).strip())
    if ":" in nombre:
        alias.add(nombre.split(":")[0].strip())
    return {a for a in alias if a}


def _buscar_evaluacion_contenidos(contenidos_evaluaciones, texto):
    """
    Busca, dentro de un mensaje de chat, si el estudiante mencionó el nombre (o algún alias, ver
    _alias_evaluacion) de alguna evaluación de contenidos_evaluaciones.json. Devuelve la entrada
    completa {"evaluacion", "ponderacion", "contenidos"} si hay una coincidencia de nombre COMPLETA
    (como palabra/frase exacta, con límites de palabra — así "CAT 1" nunca matchea dentro de
    "CAT 10"), o None si no hay ninguna. Nunca "adivina" por parecido parcial, para no mezclar el
    contenido de una evaluación con el de otra.
    """
    if not contenidos_evaluaciones or not texto:
        return None
    texto_norm = re.sub(r"\s+", " ", texto)
    for entrada in contenidos_evaluaciones:
        nombre = entrada.get("evaluacion") or ""
        if not nombre:
            continue
        for alias in _alias_evaluacion(nombre):
            tokens = alias.split()
            if not tokens:
                continue
            patron = r"\b" + r"\s+".join(re.escape(t) for t in tokens) + r"\b"
            if re.search(patron, texto_norm, re.IGNORECASE):
                return entrada
    return None


def cargar_estudiantes(cod_materia):
    ruta = os.path.join(DATA_DIR, cod_materia, "alumnos_riesgo.json")
    if os.path.exists(ruta):
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def cargar_materiales(cod_materia):
    """
    Lee data/{cod_materia}/materiales.json (índice de audio/video de apoyo) y resuelve la ruta
    completa de cada archivo dentro de la carpeta materiales/. Nunca revienta la app: un JSON mal
    formado, una entrada incompleta o un archivo que todavía no existe simplemente no se ofrece
    (o se avisa al reproducirlo), no interrumpen el resto del tutor.

    Devuelve (lista_materiales, aviso): "aviso" es None si todo está en orden, o un mensaje breve
    para mostrar en la barra lateral si algo necesita revisión (JSON corrupto, entradas incompletas,
    o archivos cuyo nombre en "archivo" no coincide con ningún archivo real en la carpeta). Antes
    este tipo de problema se tragaba en silencio (devolvía [] o ignoraba la entrada sin avisar),
    lo que hacía muy difícil notar por qué el tutor "no encontraba" un material que sí existía.
    """
    ruta_json = os.path.join(DATA_DIR, cod_materia, "materiales.json")
    ruta_carpeta = os.path.join(DATA_DIR, cod_materia, "materiales")
    if not os.path.exists(ruta_json):
        return [], None

    try:
        with open(ruta_json, "r", encoding="utf-8") as f:
            entradas = json.load(f)
    except Exception as e:
        return [], f"materiales.json tiene un error de formato y no se pudo leer ({e})."

    if not isinstance(entradas, list):
        return [], "materiales.json debería contener una lista [ ... ] de materiales; revisa su estructura."

    materiales = []
    incompletas = 0
    for entrada in entradas:
        if not isinstance(entrada, dict) or not entrada.get("id") or not entrada.get("archivo"):
            incompletas += 1
            continue
        ruta_completa = os.path.join(ruta_carpeta, entrada["archivo"])
        extra = {}
        # Un material puede venir en varias PARTES (ej. un video largo dividido en 3): "partes" es una
        # lista de {"titulo", "archivo"}. Cuenta como UN solo material (un id) para el tutor y las insignias.
        if isinstance(entrada.get("partes"), list):
            partes = []
            for parte in entrada["partes"]:
                if isinstance(parte, dict) and parte.get("archivo"):
                    ruta_p = os.path.join(ruta_carpeta, parte["archivo"])
                    partes.append({**parte, "ruta_completa": ruta_p, "existe": os.path.exists(ruta_p)})
            if partes:
                extra = {
                    "partes": partes,
                    "ruta_completa": partes[0]["ruta_completa"],
                    "existe": any(p["existe"] for p in partes),
                }
        materiales.append({
            **entrada,
            **({"ruta_completa": ruta_completa, "existe": os.path.exists(ruta_completa)} if not extra else {}),
            **extra,
        })

    avisos = []
    if incompletas:
        avisos.append(f"{incompletas} entrada(s) sin 'id' y/o 'archivo' válidos (se ignoraron).")

    faltantes = []
    for m in materiales:
        if m.get("partes"):
            faltantes += [p["archivo"] for p in m["partes"] if not p["existe"]]
        elif not m["existe"]:
            faltantes.append(m["archivo"])
    if faltantes:
        muestra = ", ".join(faltantes[:3]) + ("…" if len(faltantes) > 3 else "")
        avisos.append(
            f"{len(faltantes)} archivo(s) listado(s) en materiales.json no se encontraron en la "
            f"carpeta 'materiales' (revisa que el nombre coincida EXACTO, mayúsculas/tildes incluidas): {muestra}"
        )

    return materiales, ("; ".join(avisos) if avisos else None)


def buscar_material_por_id(materiales_disponibles, material_id):
    for m in materiales_disponibles or []:
        if m.get("id") == material_id:
            return m
    return None


def _numero_clase_pdf(nombre_archivo):
    """
    Número de clase de un PDF según su nombre: "C4. Cavidad nasal...pdf" -> 4, "U3_C7. Fisiología
    vascular...pdf" -> 7, "C0_Presentación...pdf" -> 0. None si el nombre no trae un "C<número>".
    """
    m = re.search(r"(?:^|[^A-Za-z0-9])[Cc](\d+)(?!\d)", nombre_archivo)
    return int(m.group(1)) if m else None


def cargar_textos_pdfs_materia(cod_materia, solo_clases=None, tope_por_archivo=None):
    """
    Lee los PDF de data/{cod_materia}/clases_pdf/ y arma un solo bloque de texto para el tutor,
    pero CADA clase queda claramente separada y etiquetada con su nombre de archivo (ej.
    "=== CLASE (archivo: C4. Cavidad nasal y fosas_REV.pdf) ==="). Antes esto se concatenaba todo
    junto, sin separador ni orden garantizado (os.listdir no garantiza orden) y con un tope de
    15.000 caracteres TOTAL repartidos entre todos los PDF — con 12 archivos eso daba ~1.250
    caracteres por clase, así que el tutor terminaba adivinando/mezclando contenidos (reportado:
    preguntó por la Clase 4 y respondió con contenido de la Clase 7). Ahora:
    - Se ordenan los archivos por número de clase (C1, C2, ... C12, no alfabético C1,C10,C11,C12,C2...),
      también cuando el nombre empieza con la unidad ("U3_C7_...").
    - Cada PDF tiene su propio tope generoso (no compite por un total compartido tan chico).
    - El nombre del archivo va SIEMPRE antes de su contenido, para que el tutor pueda citar de
      qué clase específica viene cada dato.
    - solo_clases (lista de números, ej. [6, 7, 8]): si se entrega, se leen SOLO esas clases — así
      una prueba de la Clase 6 o de la Unidad 4 se arma únicamente con ese contenido.
    - tope_por_archivo: máximo de caracteres por PDF (por defecto 12.000); se reduce cuando se envían
      muchas clases a la vez para no pasarse del límite de tokens por minuto de la API gratuita.
    """
    carpeta_pdfs = os.path.join(DATA_DIR, cod_materia, "clases_pdf")
    TOPE_POR_ARCHIVO = tope_por_archivo or 12000  # caracteres por PDF — antes era ~1.250 compartido entre todos
    TOPE_TOTAL = 200000  # tope de seguridad global, muy por encima de lo que se necesita en la práctica

    if not os.path.exists(carpeta_pdfs):
        return ""

    def _clave_orden_natural(nombre_archivo):
        n = _numero_clase_pdf(nombre_archivo)
        return (n if n is not None else 9999, nombre_archivo.lower())

    archivos_pdf = sorted(
        (a for a in os.listdir(carpeta_pdfs) if a.lower().endswith(".pdf")),
        key=_clave_orden_natural,
    )
    if solo_clases:
        permitidas = set(solo_clases)
        archivos_pdf = [a for a in archivos_pdf if _numero_clase_pdf(a) in permitidas]

    secciones = []
    total_acumulado = 0
    for arch in archivos_pdf:
        if total_acumulado >= TOPE_TOTAL:
            break
        try:
            reader = PdfReader(os.path.join(carpeta_pdfs, arch))
            texto_pdf = ""
            for p in reader.pages:
                texto_pdf += (p.extract_text() or "") + "\n"
            texto_pdf = texto_pdf[:TOPE_POR_ARCHIVO]
        except Exception:
            continue
        seccion = f"=== CLASE (archivo: {arch}) ===\n{texto_pdf}"
        secciones.append(seccion)
        total_acumulado += len(seccion)

    return "\n\n".join(secciones)[:TOPE_TOTAL]

# --- SEGUIMIENTO DE PROGRESO Y QUIZZES ---
class StudentTracker:
    def __init__(self, storage_file="progreso_estudiante.json"):
        self.storage_file = os.path.join(BASE_DIR, storage_file)
        self.data = self._load_data()

    def _load_data(self):
        default = {"sesiones_chat": 0, "quizzes_intentos": 0, "ultimo_puntaje": None}
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for k, v in default.items():
                        if k not in data:
                            data[k] = v
                    return data
            except Exception:
                pass
        return default

    def save(self):
        with open(self.storage_file, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=4, ensure_ascii=False)

    def registrar_consulta(self):
        self.data["sesiones_chat"] = self.data.get("sesiones_chat", 0) + 1
        self.save()

    def registrar_quiz(self, nota):
        self.data["quizzes_intentos"] = self.data.get("quizzes_intentos", 0) + 1
        self.data["ultimo_puntaje"] = nota
        self.save()

# --- GAMIFICACIÓN: nivel, XP e insignias (se calculan con acciones REALES del estudiante en la app) ---
# El avance se guarda por estudiante (id de Blackboard) dentro de progreso_estudiante.json. OJO: en
# Streamlit Community Cloud ese archivo se borra cuando la app se reinicia/redespliega; para que el
# avance sea permanente hará falta una base de datos (pendiente, junto con la conexión a Blackboard).
INSIGNIAS = [
    {"id": "primer_paso", "icono": "🧠", "nombre": "Primer paso",
     "como": "Haz tu primera consulta a CogniMorph."},
    {"id": "mapa_estudio", "icono": "🧭", "nombre": "Brújula",
     "como": "Completa tu Mapa de estudio (el cuestionario de la portada)."},
    {"id": "curiosidad", "icono": "💬", "nombre": "Curiosidad activa",
     "como": "Llega a 10 consultas."},
    {"id": "oido", "icono": "🎧", "nombre": "Oído atento",
     "como": "Escucha 3 podcasts o canciones de apoyo distintos."},
    {"id": "cine", "icono": "🎬", "nombre": "Cine anatómico",
     "como": "Mira 3 videos de apoyo distintos."},
    {"id": "mapa", "icono": "🗺️", "nombre": "Mapa maestro",
     "como": "Pídele 3 mapas conceptuales a CogniMorph."},
    {"id": "valiente", "icono": "📝", "nombre": "Valiente",
     "como": "Envía 3 pruebas (selección múltiple + términos pareados)."},
    {"id": "mente_brillante", "icono": "⭐", "nombre": "Mente brillante",
     "como": "Logra 80 % o más en una prueba enviada de 10 ítems o más."},
    {"id": "desafio_unidad", "icono": "🏆", "nombre": "Desafío de unidad",
     "como": "Envía una prueba de unidad completa (24 preguntas de selección múltiple + 10 términos pareados)."},
    {"id": "constancia", "icono": "🔥", "nombre": "Constancia",
     "como": "Estudia con CogniMorph en 3 días distintos."},
]
NOMBRES_NIVEL = ["Explorador/a", "Aprendiz", "Analista", "Estratega", "Experto/a", "Maestro/a"]
XP_POR_NIVEL = 100
XP_CONSULTA, XP_MATERIAL, XP_MAPA, XP_PRUEBA_BASE, XP_POR_ACIERTO, XP_INSIGNIA = 10, 15, 15, 20, 2, 25
XP_PERFIL = 30


def _hoy_chile_iso():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Santiago")).date().isoformat()
    except Exception:
        return datetime.now().date().isoformat()


def _gam_registro():
    """Registro de gamificación del estudiante activo (se crea si no existe)."""
    tracker = st.session_state.tracker
    por_alumno = tracker.data.setdefault("gamificacion", {})
    sid = str(st.session_state.get("alumno_id_activo", "anonimo"))
    g = por_alumno.setdefault(sid, {})
    g.setdefault("xp", 0)
    g.setdefault("consultas", 0)
    g.setdefault("dias", [])
    g.setdefault("audios", [])
    g.setdefault("videos", [])
    g.setdefault("mapas", 0)
    g.setdefault("pruebas", {})
    g.setdefault("insignias", {})
    g.setdefault("perfil", None)  # Mi mapa de estudio (último resultado)
    g.setdefault("perfil_historial", [])
    return g


def _insignia_cumplida(ins_id, g):
    pruebas = list(g["pruebas"].values())
    if ins_id == "primer_paso":
        return g["consultas"] >= 1
    if ins_id == "mapa_estudio":
        return bool(g.get("perfil"))
    if ins_id == "curiosidad":
        return g["consultas"] >= 10
    if ins_id == "oido":
        return len(g["audios"]) >= 3
    if ins_id == "cine":
        return len(g["videos"]) >= 3
    if ins_id == "mapa":
        return g["mapas"] >= 3
    if ins_id == "valiente":
        return len(pruebas) >= 3
    if ins_id == "mente_brillante":
        return any(p["total"] >= 10 and p["aciertos"] / max(p["total"], 1) >= 0.8 for p in pruebas)
    if ins_id == "desafio_unidad":
        return any(p.get("n_sm", 0) >= 24 for p in pruebas)
    if ins_id == "constancia":
        return len(g["dias"]) >= 3
    return False


def _progreso_insignia(ins_id, g):
    """(avance, meta) de las insignias que se ganan acumulando peticiones; None en las que no."""
    metas = {"primer_paso": (min(g["consultas"], 1), 1), "curiosidad": (min(g["consultas"], 10), 10),
             "oido": (min(len(g["audios"]), 3), 3), "cine": (min(len(g["videos"]), 3), 3),
             "mapa": (min(g["mapas"], 3), 3), "valiente": (min(len(g["pruebas"]), 3), 3),
             "constancia": (min(len(g["dias"]), 3), 3)}
    return metas.get(ins_id)


def _nivel_de(xp):
    return 1 + xp // XP_POR_NIVEL


def gam_evento(evento, **kw):
    """Registra una acción del estudiante, suma XP, entrega insignias y deja avisos pendientes (toasts)."""
    try:
        g = _gam_registro()
        nivel_antes = _nivel_de(g["xp"])
        if evento == "consulta":
            g["consultas"] += 1
            g["xp"] += XP_CONSULTA
            hoy = _hoy_chile_iso()
            if hoy not in g["dias"]:
                g["dias"].append(hoy)
        elif evento == "material":
            lista = g["videos"] if kw.get("tipo") == "video" else g["audios"]
            if kw.get("id") not in lista:
                lista.append(kw.get("id"))
                g["xp"] += XP_MATERIAL
        elif evento == "mapa":
            g["mapas"] += 1
            g["xp"] += XP_MAPA
        elif evento == "perfil":
            if not g.get("perfil"):  # el XP se entrega una sola vez; repetir el cuestionario no suma
                g["xp"] += XP_PERFIL
            g["perfil"] = kw["perfil"]
            hist = g.setdefault("perfil_historial", [])
            hist.append({"fecha": kw["perfil"].get("fecha"), "dims": kw["perfil"].get("dims")})
            del hist[:-5]
        elif evento == "prueba":
            clave = kw["clave"]
            if clave in g["pruebas"]:
                return
            g["pruebas"][clave] = {"aciertos": int(kw["aciertos"]), "total": int(kw["total"]),
                                   "n_sm": int(kw.get("n_sm", 0)), "fecha": _hoy_chile_iso()}
            g["xp"] += XP_PRUEBA_BASE + XP_POR_ACIERTO * int(kw["aciertos"])
        else:
            return
        for ins in INSIGNIAS:
            if ins["id"] not in g["insignias"] and _insignia_cumplida(ins["id"], g):
                g["insignias"][ins["id"]] = _hoy_chile_iso()
                g["xp"] += XP_INSIGNIA
                st.session_state.setdefault("gam_toasts", []).append(
                    (f"¡Nueva insignia: {ins['nombre']}! {ins['como']}", ins["icono"])
                )
        nivel_despues = _nivel_de(g["xp"])
        if nivel_despues > nivel_antes:
            nombre = NOMBRES_NIVEL[min(nivel_despues, len(NOMBRES_NIVEL)) - 1]
            st.session_state.setdefault("gam_toasts", []).append(
                (f"¡Subiste al nivel {nivel_despues} · {nombre}!", "🚀")
            )
        st.session_state.tracker.save()
    except Exception:
        pass  # la gamificación nunca debe romper el chat


def registrar_consulta_gam():
    st.session_state.tracker.registrar_consulta()
    gam_evento("consulta")


def mostrar_toasts_pendientes():
    pendientes = st.session_state.get("gam_toasts") or []
    st.session_state.gam_toasts = []
    for mensaje, icono in pendientes:
        try:
            st.toast(mensaje, icon=icono)
        except Exception:
            pass


def dibujar_panel_gamificacion(contenedor):
    """Panel de nivel/XP/insignias en la barra lateral (se dibuja AL FINAL del script para mostrar lo recién ganado)."""
    g = _gam_registro()
    xp = g["xp"]
    nivel = _nivel_de(xp)
    nombre_nivel = NOMBRES_NIVEL[min(nivel, len(NOMBRES_NIVEL)) - 1]
    en_nivel = xp % XP_POR_NIVEL
    ganadas = [i for i in INSIGNIAS if i["id"] in g["insignias"]]
    pendientes = [i for i in INSIGNIAS if i["id"] not in g["insignias"]]
    with contenedor.container():
        st.markdown(
            '<div class="gam-card"><div class="gam-nivel">'
            f'<div class="gam-nivel-num">{nivel}</div>'
            f'<div class="gam-nivel-info"><b>{html.escape(nombre_nivel)}</b>'
            f'<div class="gam-xp"><i style="width:{en_nivel}%"></i></div>'
            f'<span>{en_nivel} / {XP_POR_NIVEL} XP para el nivel {nivel + 1}</span></div></div></div>',
            unsafe_allow_html=True,
        )
        celdas = []
        for ins in INSIGNIAS:
            ok = ins["id"] in g["insignias"]
            celdas.append(
                f'<div class="gam-ins {"on" if ok else "off"}" title="{html.escape(ins["nombre"])}: {html.escape(ins["como"])}">'
                f'<span>{ins["icono"] if ok else "🔒"}</span><small>{html.escape(ins["nombre"])}</small></div>'
            )
        st.markdown(
            f'<div class="gam-card"><div class="gam-titulo">🏅 Mis insignias · {len(ganadas)} de {len(INSIGNIAS)}</div>'
            f'<div class="gam-grid">{"".join(celdas)}</div></div>',
            unsafe_allow_html=True,
        )
        if pendientes:
            prox = pendientes[0]
            prog = _progreso_insignia(prox["id"], g)
            prog_txt = f' <b>({prog[0]} de {prog[1]})</b>' if prog else ""
            st.markdown(
                f'<div class="gam-card gam-reto"><div class="gam-titulo">🎯 Tu próximo desafío</div>'
                f'<b>{prox["icono"]} {html.escape(prox["nombre"])}</b><br>{html.escape(prox["como"])}{prog_txt}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="gam-card gam-reto"><div class="gam-titulo">🎉 ¡Las ganaste todas!</div>'
                "Eres un/a crack de CogniMorph. ¡Sigue practicando para subir de nivel!</div>",
                unsafe_allow_html=True,
            )
        with st.expander("🎯 Cómo ganar tus insignias", expanded=False):
            for ins in INSIGNIAS:
                ok = ins["id"] in g["insignias"]
                prog = _progreso_insignia(ins["id"], g)
                prog_txt = f" _(llevas {prog[0]} de {prog[1]})_" if (prog and not ok) else ""
                st.markdown(f"{'✅' if ok else '🔒'} **{ins['icono']} {ins['nombre']}** — {ins['como']}{prog_txt}")
            st.markdown(
                "---\n**⚡ ¿Cómo sumo XP?**\n\n"
                f"- Cada consulta: **+{XP_CONSULTA} XP**\n"
                f"- Abrir un material de apoyo nuevo (podcast, canción o video): **+{XP_MATERIAL} XP**\n"
                f"- Recibir un mapa conceptual: **+{XP_MAPA} XP**\n"
                f"- Completar tu Mapa de estudio (una sola vez): **+{XP_PERFIL} XP**\n"
                f"- Enviar una prueba: **+{XP_PRUEBA_BASE} XP** y **+{XP_POR_ACIERTO} XP** por cada acierto\n"
                f"- Cada insignia nueva: **+{XP_INSIGNIA} XP**\n\n"
                f"Cada {XP_POR_NIVEL} XP subes de nivel."
            )


# --- MI MAPA DE ESTUDIO: cuestionario de perfil de estudio (ver perfil_estudio.py) ---
# No es un test de "estilos de aprendizaje" (sin respaldo experimental): mide preferencias de formato (solo para
# enganchar), estrategias de estudio reales y autorregulación, y con eso recomienda recursos de CogniMorph.
def _perfil_guardado():
    try:
        return _gam_registro().get("perfil")
    except Exception:
        return None


def _fecha_corta(iso):
    try:
        a, m, d = str(iso).split("-")
        return f"{d}/{m}/{a}"
    except Exception:
        return ""


def _perfil_iniciar():
    """Parte el cuestionario desde cero (el resultado anterior se conserva hasta terminar el nuevo)."""
    for k in [k for k in st.session_state.keys() if str(k).startswith("pf_")]:
        del st.session_state[k]
    st.session_state.perfil_resp = {}
    st.session_state.perfil_paso = 0
    st.session_state.perfil_vista = "cuestionario"


def _perfil_resetear_si_cambia_estudiante():
    ctx = st.session_state.get("alumno_id_activo")
    if st.session_state.get("perfil_ctx") != ctx:
        st.session_state.perfil_ctx = ctx
        st.session_state.perfil_vista = None
        st.session_state.perfil_resp = {}
        st.session_state.perfil_paso = 0
        for k in [k for k in st.session_state.keys() if str(k).startswith("pf_")]:
            del st.session_state[k]


def _barra_perfil_html(dim, media, destacado=False):
    nombre, icono, _bloque = PF.DIMENSIONES[dim]
    clase, etiqueta = PF.nivel(dim, media)
    if dim in ("ans", "pas"):
        clase = "neutra"  # son datos descriptivos, no "buenos" ni "malos"
    pct = max(4, int(round((media - 1) / 4 * 100)))
    extra = " pf-top" if destacado else ""
    return (
        f'<div class="pf-fila{extra}"><div class="pf-et">{icono} {html.escape(nombre)}</div>'
        f'<div class="pf-barra"><i class="{clase}" style="width:{pct}%"></i></div>'
        f'<div class="pf-val {clase}">{html.escape(etiqueta)}</div></div>'
    )


def _perfil_hero():
    """Tarjeta llamativa de la portada (solo si el estudiante todavía no ha hecho el cuestionario)."""
    with st.container(key="perfil_hero"):
        st.markdown(
            '<div class="pf-hero-t"><span class="pf-brujula">🧭</span> ¿Quieres descubrir cómo estudiar mejor?</div>'
            f'<div class="pf-hero-s">Responde {PF.N_ITEMS} afirmaciones cortas y recibe tu <b>Mapa de estudio</b>: '
            "los formatos que más disfrutas, tus superpoderes de estudio, una misión para esta semana y "
            "recursos de CogniMorph elegidos para ti.</div>"
            '<div class="pf-hero-chips"><span>⏱️ unos '
            f'{PF.MINUTOS_ESTIMADOS} minutos</span><span>🏅 Insignia «Brújula» + {XP_PERFIL} XP</span>'
            "<span>📝 Sin nota ni respuestas correctas</span></div>",
            unsafe_allow_html=True,
        )
        if st.button("🚀 ¡Descubrir mi mapa de estudio!", key="pf_empezar"):
            _perfil_iniciar()
            st.rerun()


def _perfil_cuestionario():
    paso = int(st.session_state.get("perfil_paso", 0))
    bloques = ["A", "B", "C"]
    paso = max(0, min(paso, 2))
    bloque = bloques[paso]
    info = PF.BLOQUES[bloque]
    resp = st.session_state.setdefault("perfil_resp", {})
    semilla = str(st.session_state.get("alumno_id_activo", ""))

    with st.container(key="perfil_panel"):
        pasos_html = "".join(
            f'<span class="pf-paso {"hecho" if i < paso else ("actual" if i == paso else "")}"></span>' for i in range(3)
        )
        st.markdown(
            f'<div class="pf-prog">{pasos_html}</div>'
            f'<div class="pf-q-cab"><span>{info["emoji"]}</span><div><div class="pf-q-t">Paso {paso + 1} de 3 · '
            f'{html.escape(info["titulo"])}</div><div class="pf-q-s">{html.escape(info["instruccion"])}</div></div></div>'
            '<div class="pf-escala">' + " · ".join(f"<b>{k}</b> {html.escape(v)}" for k, v in info["escala"].items()) + "</div>",
            unsafe_allow_html=True,
        )
        if paso == 0:
            st.caption(
                "No hay respuestas correctas: responde pensando en cómo estudias realmente, no en cómo «debería» ser. "
                "Tus respuestas se guardan en tu progreso para que CogniMorph te recomiende mejor."
            )
        items = PF.items_del_bloque(bloque, semilla)
        with st.form(f"pf_form_{bloque}", border=False):
            valores = {}
            for it in items:
                previo = resp.get(it["id"])
                valores[it["id"]] = st.radio(
                    it["texto"], [1, 2, 3, 4, 5], index=([1, 2, 3, 4, 5].index(previo) if previo in (1, 2, 3, 4, 5) else None),
                    horizontal=True, key=f"pf_{it['id']}",
                )
            c1, c2, c3 = st.columns([1, 1, 1])
            atras = c1.form_submit_button("← Atrás", disabled=(paso == 0))
            sig = c3.form_submit_button("Ver mi mapa ✨" if paso == 2 else "Siguiente →")
        for k, v in valores.items():
            if v is not None:
                resp[k] = v
        if atras:
            st.session_state.perfil_paso = paso - 1
            st.rerun()
        if sig:
            faltan = [k for k, v in valores.items() if v is None]
            if faltan:
                st.warning(f"Te faltan {len(faltan)} afirmaciones por responder en este paso.")
            elif paso < 2:
                st.session_state.perfil_paso = paso + 1
                st.rerun()
            else:
                res = PF.puntuar(resp)
                perfil = {"fecha": _hoy_chile_iso(), "resp": dict(resp), "dims": res["dims"],
                          "formatos_top": res["formatos_top"], "versatil": res["versatil"], "uniforme": res["uniforme"]}
                gam_evento("perfil", perfil=perfil)
                st.session_state.perfil_vista = "resultado"
                st.rerun()
        if st.button("Salir sin terminar", key="pf_salir"):
            st.session_state.perfil_vista = None
            st.rerun()


def generar_pdf_mapa_estudio(perfil, alumno_nombre, asignatura, ruta_logo, materiales):
    """PDF imprimible de 'Mi mapa de estudio' (mismo encabezado y pie institucional que las respuestas del tutor)."""
    try:
        from reportlab.lib.styles import ParagraphStyle
        dims = perfil["dims"]
        res = {"dims": dims, "formatos_top": perfil.get("formatos_top") or [], "versatil": perfil.get("versatil", True)}
        esc = html.escape
        ancho_util = LETTER[0] - 2 * MARGEN_LATERAL_PDF

        base = getSampleStyleSheet()
        e_tit = ParagraphStyle("pf_tit", parent=base["Heading1"], fontSize=20, textColor=colors.HexColor("#3730A3"), spaceAfter=2)
        e_sub = ParagraphStyle("pf_sub", parent=base["Normal"], fontSize=9, textColor=colors.HexColor("#64748B"), spaceAfter=8)
        e_h = ParagraphStyle("pf_h", parent=base["Heading3"], fontSize=11.5, textColor=colors.HexColor("#4338CA"), spaceBefore=10, spaceAfter=4)
        e_n = ParagraphStyle("pf_n", parent=base["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#334155"))
        e_chico = ParagraphStyle("pf_chico", parent=e_n, fontSize=7.5, leading=10, textColor=colors.HexColor("#64748B"))
        e_rot = ParagraphStyle("pf_rot", parent=e_n, fontSize=8, textColor=colors.HexColor("#6366F1"), fontName="Helvetica-Bold")
        e_val = ParagraphStyle("pf_val", parent=e_n, fontSize=8, alignment=2, fontName="Helvetica-Bold")

        def _barras(dim_lista):
            filas = []
            for d in dim_lista:
                if d not in dims:
                    continue
                nombre = PF.DIMENSIONES[d][0]
                clase, etiqueta = PF.nivel(d, dims[d])
                if d in ("ans", "pas"):
                    clase = "neutra"
                color = {"alta": "#22C55E", "media": "#818CF8", "baja": "#FB923C", "neutra": "#94A3B8"}[clase]
                w = 7.0 * cm
                lleno = min(w - 0.05 * cm, max(0.4 * cm, w * (dims[d] - 1) / 4))
                dib = Table([["", ""]], colWidths=[lleno, w - lleno], rowHeights=[6])
                dib.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), colors.HexColor(color)),
                                         ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#E8ECF4")),
                                         ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                         ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
                filas.append([Paragraph(esc(nombre), e_n), dib, Paragraph(esc(etiqueta), e_val)])
            t = Table(filas, colWidths=[ancho_util * 0.42, 7.0 * cm, ancho_util - ancho_util * 0.42 - 7.0 * cm])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
            return t

        fecha = _fecha_corta(perfil.get("fecha"))
        story = [Paragraph("Mi mapa de estudio", e_tit),
                 Paragraph(esc(f"{alumno_nombre} · {asignatura} · {fecha}"), e_sub)]

        sup, mis = PF.superpoder(dims), PF.mision(dims)
        def _caja(rotulo, d, texto, fondo, borde):
            cont = [Paragraph(esc(rotulo), e_rot),
                    Paragraph(f"<b>{esc(PF.DIMENSIONES[d][0])}</b>" if d else "<b>" + esc(texto[0]) + "</b>", e_n),
                    Paragraph(esc(texto if d else texto[1]), e_chico)]
            return cont
        c1 = _caja("TU SUPERPODER", sup, PF.DESCRIPCION_DIM[sup] if sup else
                   ("Estás construyendo tu método", "Todos estos hábitos se entrenan. Empieza por tu misión de esta semana."), "", "")
        c2 = _caja("TU MISIÓN DE ESTA SEMANA", mis, PF.MICROHABITO[mis] if mis else
                   ("Tus hábitos van muy bien", "Mantén tu rutina y desafíate con una prueba de unidad completa."), "", "")
        cajas = Table([[c1, c2]], colWidths=[ancho_util / 2 - 3, ancho_util / 2 - 3], hAlign="LEFT")
        cajas.setStyle(TableStyle([
            ("BOX", (0, 0), (0, 0), 1, colors.HexColor("#86EFAC")), ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#F0FDF4")),
            ("BOX", (1, 0), (1, 0), 1, colors.HexColor("#FDBA74")), ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#FFF7ED")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story += [cajas]

        story.append(Paragraph("Formatos que más disfrutas", e_h))
        if res["formatos_top"] and not res["versatil"]:
            story.append(Paragraph("Tus favoritos: <b>" + esc(" y ".join(PF.DIMENSIONES[f][0] for f in res["formatos_top"])) + "</b>", e_n))
        else:
            story.append(Paragraph("Te acomodan varios formatos por igual.", e_n))
        story += [Spacer(1, 3), _barras(PF.FORMATOS), Spacer(1, 3), Paragraph(esc(PF.NOTA_FORMATOS), e_chico)]

        story.append(Paragraph("Tus estrategias de estudio", e_h))
        story += [_barras(PF.ESTRATEGIAS), Spacer(1, 3),
                  Paragraph("Las más efectivas según la investigación son recordar sin mirar, estudiar repartido en el tiempo y "
                            "explicar con tus palabras (Dunlosky y cols., 2013).", e_chico)]

        story.append(Paragraph("Tu autorregulación", e_h))
        story.append(_barras(PF.REGULACION))
        if dims.get("ans", 0) >= 4:
            story += [Spacer(1, 4), Paragraph(esc(PF.MENSAJE_NERVIOS), e_n)]

        story.append(Paragraph("Recursos de CogniMorph para ti", e_h))
        for rec in PF.recomendaciones(res, materiales):
            story.append(Paragraph(esc(rec["grupo"]).upper(), e_rot))
            story.append(Paragraph(f"<b>{esc(rec['titulo'])}</b>", e_n))
            story.append(Paragraph(esc(rec["texto"]), e_n))
            story.append(Spacer(1, 5))

        story.append(Paragraph("¿Qué significa cada cosa?", e_h))
        for d in PF.ESTRATEGIAS + PF.REGULACION:
            story.append(Paragraph(f"<b>{esc(PF.DIMENSIONES[d][0])}:</b> {esc(PF.DESCRIPCION_DIM[d])}", e_chico))
        story += [Spacer(1, 8), Paragraph(esc(PF.NOTA_LIMITES), e_chico)]

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=LETTER, topMargin=2.2 * cm, bottomMargin=2.0 * cm,
                                leftMargin=MARGEN_LATERAL_PDF, rightMargin=MARGEN_LATERAL_PDF,
                                title="Mi mapa de estudio", author="CogniMorph — DMYF UDLA")

        def _encabezado_pie(canvas_obj, doc_obj):
            _dibujar_encabezado_pie_pdf(canvas_obj, doc_obj, asignatura, ruta_logo)

        doc.build(story, onFirstPage=_encabezado_pie, onLaterPages=_encabezado_pie)
        return buffer.getvalue()
    except Exception as _e:
        import traceback
        st.session_state["pf_pdf_error"] = "".join(traceback.format_exception_only(type(_e), _e)).strip()
        return None


def _pdf_mapa_cacheado(perfil, alumno_nombre, asignatura, materiales):
    """Genera el PDF una sola vez por mapa (evita rehacerlo en cada interacción de la página)."""
    clave = (str(perfil.get("fecha")), json.dumps(perfil.get("dims"), sort_keys=True), alumno_nombre, asignatura)
    if st.session_state.get("pf_pdf_clave") != clave or not st.session_state.get("pf_pdf_bytes"):
        st.session_state["pf_pdf_error"] = ""
        st.session_state["pf_pdf_bytes"] = generar_pdf_mapa_estudio(perfil, alumno_nombre, asignatura, ruta_udla, materiales)
        st.session_state["pf_pdf_clave"] = clave
    return st.session_state.get("pf_pdf_bytes")


def _perfil_boton_pdf(contenedor, perfil, alumno_nombre, asignatura, materiales, key):
    pdf = _pdf_mapa_cacheado(perfil, alumno_nombre, asignatura or "CogniMorph", materiales)
    if pdf:
        contenedor.download_button("📄 Descargar mi mapa (PDF)", data=pdf, file_name="mi_mapa_de_estudio.pdf",
                                   mime="application/pdf", key=key)
    else:
        contenedor.caption("⚠️ No pude preparar el PDF en este momento. Intenta de nuevo más tarde.")
        if _es_admin and st.session_state.get("pf_pdf_error"):
            contenedor.code(st.session_state["pf_pdf_error"])


def _perfil_aplicar_recomendacion(rec):
    if rec["accion"] == "prompt":
        st.session_state.prompt_pendiente_ui = rec["dato"]
    elif rec["accion"] == "prueba":
        st.session_state.selector_alcance = "prueba"
        st.toast("Elige la clase o unidad de tu prueba (más abajo).", icon="📝")
    else:
        st.session_state.selector_alcance = "repasar"
        st.toast("Elige la clase que quieres repasar (más abajo).", icon="📖")
    st.session_state.perfil_vista = None
    st.rerun()


def _perfil_resultado(alumno_nombre, materiales, asignatura=""):
    perfil = _perfil_guardado()
    if not perfil or not perfil.get("dims"):
        st.session_state.perfil_vista = None
        return
    dims = perfil["dims"]
    res = {"dims": dims, "formatos_top": perfil.get("formatos_top") or [], "versatil": perfil.get("versatil", True)}
    sup, mis = PF.superpoder(dims), PF.mision(dims)

    def _dest(clase, rotulo, d, texto):
        n, ic, _b = PF.DIMENSIONES[d]
        return (f'<div class="pf-dest {clase}"><small>{rotulo}</small><b>{ic} {html.escape(n)}</b>'
                f'<span>{html.escape(texto)}</span></div>')

    destacados = (
        _dest("pf-super", "⭐ Tu superpoder", sup, PF.DESCRIPCION_DIM[sup]) if sup else
        '<div class="pf-dest pf-super"><small>🌱 Punto de partida</small><b>Estás construyendo tu método</b>'
        "<span>Todos estos hábitos se entrenan. Empieza por tu misión de esta semana.</span></div>"
    ) + (
        _dest("pf-mision", "🎯 Tu misión de esta semana", mis, PF.MICROHABITO[mis]) if mis else
        '<div class="pf-dest pf-mision"><small>🏆 Reto</small><b>Tus hábitos van muy bien</b>'
        "<span>Mantén tu rutina y desafíate con una prueba de unidad completa.</span></div>"
    )
    aviso = ""
    if perfil.get("uniforme"):
        aviso = ('<div class="pf-aviso">Respondiste casi todo igual, así que este mapa es poco informativo. '
                 "Si quieres, repítelo con calma para que sea más útil.</div>")
    st.markdown(
        '<div class="pf-carta"><div class="pf-cab"><span class="pf-cab-ic">🧭</span><div>'
        f'<div class="pf-cab-t">Tu Mapa de estudio</div><div class="pf-cab-s">{html.escape(alumno_nombre)} · '
        f'{html.escape(_fecha_corta(perfil.get("fecha")))}</div></div></div>{aviso}'
        f'<div class="pf-dos">{destacados}</div></div>',
        unsafe_allow_html=True,
    )

    # Bloque A: formatos favoritos
    if res["formatos_top"] and not res["versatil"]:
        chips = "".join(
            f'<span class="pf-chip">{PF.DIMENSIONES[f][1]} {html.escape(PF.DIMENSIONES[f][0])}</span>' for f in res["formatos_top"]
        )
    else:
        chips = '<span class="pf-chip">🌈 Te acomodan varios formatos por igual</span>'
    barras_a = "".join(_barra_perfil_html(f, dims[f], destacado=(f in res["formatos_top"])) for f in PF.FORMATOS if f in dims)
    barras_b = "".join(_barra_perfil_html(d, dims[d]) for d in PF.ESTRATEGIAS if d in dims)
    barras_c = "".join(_barra_perfil_html(d, dims[d]) for d in PF.REGULACION if d in dims)
    st.markdown(
        f'<div class="pf-bloque"><div class="pf-bt">🎨 Formatos que más disfrutas</div><div class="pf-chips">{chips}</div>'
        f'{barras_a}<div class="pf-nota">{html.escape(PF.NOTA_FORMATOS)}</div></div>'
        f'<div class="pf-bloque"><div class="pf-bt">⚙️ Tus estrategias de estudio</div>{barras_b}'
        '<div class="pf-nota">Las más efectivas según la investigación son recordar sin mirar, estudiar repartido en el '
        "tiempo y explicar con tus palabras (Dunlosky y cols., 2013).</div></div>"
        f'<div class="pf-bloque"><div class="pf-bt">🧭 Tu autorregulación</div>{barras_c}</div>',
        unsafe_allow_html=True,
    )
    with st.expander("¿Qué significa cada cosa?"):
        for d in PF.ESTRATEGIAS + PF.REGULACION:
            n, ic, _b = PF.DIMENSIONES[d]
            st.markdown(f"**{ic} {n}** — {PF.DESCRIPCION_DIM[d]}")
    if dims.get("ans", 0) >= 4:
        st.info(PF.MENSAJE_NERVIOS)

    # Recursos de CogniMorph recomendados
    recs = PF.recomendaciones(res, materiales)
    st.markdown('<div class="pf-bt pf-bt-recs">🎁 Recursos de CogniMorph para ti</div>', unsafe_allow_html=True)
    cols = st.columns(2)
    etiquetas = {"prompt": "Probar ahora", "prueba": "Hacer una prueba", "repasar": "Elegir una clase"}
    for i, rec in enumerate(recs):
        with cols[i % 2]:
            with st.container(key=f"pf_rec_{i}"):
                st.markdown(
                    f'<div class="pf-rec-g">{html.escape(rec["grupo"])}</div>'
                    f'<div class="pf-rec-t">{rec["icono"]} {html.escape(rec["titulo"])}</div>'
                    f'<div class="pf-rec-x">{html.escape(rec["texto"])}</div>',
                    unsafe_allow_html=True,
                )
                if st.button(etiquetas[rec["accion"]], key=f"pf_rec_btn_{i}"):
                    _perfil_aplicar_recomendacion(rec)
    st.caption(PF.NOTA_LIMITES)
    b0, b1, b2 = st.columns([1.2, 1, 1])
    _perfil_boton_pdf(b0, perfil, alumno_nombre, asignatura, materiales, "pf_pdf")
    if b1.button("🔄 Repetir el cuestionario", key="pf_repetir_res"):
        _perfil_iniciar()
        st.rerun()
    if b2.button("✖ Cerrar", key="pf_cerrar_res"):
        st.session_state.perfil_vista = None
        st.rerun()


def dibujar_modulo_perfil(alumno_nombre, materiales, asignatura=""):
    """Panel principal de Mi mapa de estudio: tarjeta de invitación, cuestionario o resultado."""
    if PF is None:
        return
    _perfil_resetear_si_cambia_estudiante()
    vista = st.session_state.get("perfil_vista")
    if vista == "cuestionario":
        _perfil_cuestionario()
    elif vista == "resultado":
        with st.container(key="perfil_panel"):
            _perfil_resultado(alumno_nombre, materiales, asignatura)
    elif not _perfil_guardado():
        _perfil_hero()


def dibujar_tarjeta_perfil_sidebar(alumno_nombre="", asignatura="", materiales=None):
    """Tarjeta de la barra lateral: descubrir, ver o repetir el Mapa de estudio."""
    if PF is None:
        return
    _perfil_resetear_si_cambia_estudiante()
    perfil = _perfil_guardado()
    with st.container(key="card_perfil"):
        st.markdown('<div class="sidebar-card-title">🧭 Mi mapa de estudio</div>', unsafe_allow_html=True)
        if perfil:
            st.caption(f"Completado el {_fecha_corta(perfil.get('fecha'))}.")
            if st.button("Ver mi mapa", key="pf_ver"):
                st.session_state.perfil_vista = "resultado"
            _perfil_boton_pdf(st, perfil, alumno_nombre, asignatura, materiales or [], "pf_pdf_lateral")
            if st.button("Repetir el cuestionario", key="pf_repetir"):
                _perfil_iniciar()
        else:
            st.caption(f"Descubre cómo estudiar mejor ({PF.MINUTOS_ESTIMADOS} min) y recibe recursos a tu medida.")
            if st.button("Descubrir mi mapa", key="pf_descubrir"):
                _perfil_iniciar()


def dibujar_resumen_docente_perfiles():
    """Solo con ?admin=1: resumen AGREGADO (sin nombres) de los mapas de estudio completados."""
    if PF is None:
        return
    try:
        perfiles = [g.get("perfil") for g in (st.session_state.tracker.data.get("gamificacion") or {}).values()]
        ag = PF.resumen_agregado(perfiles)
        if not ag:
            st.caption("🧭 Mapas de estudio completados: 0")
            return
        with st.expander(f"🧭 Mapas de estudio (agregado) · n = {ag['n']}"):
            nombres = {f: PF.DIMENSIONES[f][0] for f in PF.FORMATOS}
            st.markdown("**Formatos favoritos (n de estudiantes):** " + ", ".join(f"{nombres[f]} {ag['formatos'][f]}" for f in PF.FORMATOS)
                        + f" · sin preferencia marcada {ag['versatiles']}")
            filas = [f"- {PF.DIMENSIONES[d][1]} {PF.DIMENSIONES[d][0]}: **{ag['medias'][d]:.2f}**" for d in PF.ESTRATEGIAS + PF.REGULACION]
            st.markdown("**Medias (1–5):**\n" + "\n".join(filas))
            st.caption("Autorreporte orientativo, instrumento sin validar. No usar para decisiones individuales.")
    except Exception:
        pass


def _fechas_clases(cron):
    """{n de clase: fecha de la cátedra} según el cronograma (formato MYF205 con 'dias'; si no hay fechas, vacío)."""
    fechas = {}
    for d in (cron.get("dias") or []) if isinstance(cron, dict) else []:
        cont = ((d.get("catedra") or {}).get("contenido")) or ""
        m = re.search(r"C\s*(\d+)\s*[:.]", cont)
        f = re.match(r"(\d{2})-(\d{2})-(\d{4})", d.get("fecha") or "")
        if m and f:
            fechas[int(m.group(1))] = date(int(f.group(3)), int(f.group(2)), int(f.group(1)))
    return fechas


def _estado_clase(fecha, hoy):
    """('ok', '✔ ') si ya pasó la semana de la clase, ('ahora', '▶ ') si es esta semana, ('prox', '') si viene después."""
    if fecha is None:
        return "prox", ""
    if hoy >= fecha + timedelta(days=7):
        return "ok", "✔ "
    if hoy >= fecha:
        return "ahora", "▶ "
    return "prox", ""


def ruta_clases_html(cod_materia):
    """
    "Ruta del curso": TODAS las clases agrupadas por unidad, para que el estudiante tenga siempre a la vista
    el mapa de contenidos. Si el cronograma trae fechas (MYF205), marca cada clase según el calendario:
    ✔ ya pasó, ▶ es esta semana, sin marca = viene más adelante. Es el calendario del curso, no el avance
    individual del estudiante.
    """
    try:
        cron = cargar_cronograma(cod_materia)
        unidades = estructura_unidades(cron)
        if not unidades:
            return ""
        fechas = _fechas_clases(cron)
        hoy = date.fromisoformat(_hoy_chile_iso())
        tarjetas = []
        for u in unidades:
            filas, es_actual = [], False
            for c in u["clases"]:
                estado, marca = _estado_clase(fechas.get(c["n"]), hoy)
                if estado == "ahora":
                    es_actual = True
                nombre = c["nombre"]
                filas.append(
                    f'<div class="ruta-clase {estado}"><b>{marca}C{c["n"]}</b> {html.escape(nombre)}</div>'
                )
            tarjetas.append(
                f'<div class="ruta-unidad{" actual" if es_actual else ""}">'
                f'<div class="ruta-u-titulo">{html.escape(u["etiqueta"])}</div>{"".join(filas)}</div>'
            )
        return (
            '<div class="ruta-clases">'
            f'<div class="ruta-grid">{"".join(tarjetas)}</div></div>'
        )
    except Exception:
        return ""

_MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _fechas_evaluaciones(cron):
    """
    Fecha de cada evaluación según el cronograma: {'CAT1': date, 'EPOE1': date, 'EJ1': date, ...}.
    Solo cuenta las filas que son la evaluación misma ("CÁTEDRA 1", "EPOE 1", hito "EJ1: ..."), no los
    repasos ("Repaso e integración EPOE 3").
    """
    out = {}
    for d in (cron.get("dias") or []) if isinstance(cron, dict) else []:
        f = re.match(r"(\d{2})-(\d{2})-(\d{4})", d.get("fecha") or "")
        if not f:
            continue
        fecha = date(int(f.group(3)), int(f.group(2)), int(f.group(1)))
        cat = ((d.get("catedra") or {}).get("contenido")) or ""
        tal = d.get("taller") or {}
        m = re.match(r"^\s*C[ÁA]TEDRA\s*(\d)\s*$", cat.upper())
        if m:
            out[f"CAT{m.group(1)}"] = fecha
        m = re.match(r"^\s*EPOE\s*(\d)\s*$", (tal.get("contenido") or "").upper())
        if m:
            out[f"EPOE{m.group(1)}"] = fecha
        m = re.match(r"^\s*EJ\s*(\d)\s*:", tal.get("hito") or "", re.IGNORECASE)
        if m:
            out[f"EJ{m.group(1)}"] = fecha
    return out


def ruta_evaluaciones_html(cod_materia):
    """
    "Rutas de evaluaciones": qué clases entran en cada evaluación (cada CAT con su EPOE debajo), en el mismo formato
    que la ruta del curso. Sale de contenidos_evaluaciones.json (las clases) y del cronograma (las fechas):
    ✔ ya realizada, ▶ la próxima. Si la asignatura no tiene contenidos_evaluaciones.json, no se muestra.
    """
    try:
        evaluaciones = cargar_contenidos_evaluaciones(cod_materia)
        cron = cargar_cronograma(cod_materia)
        unidades = estructura_unidades(cron)
        if not evaluaciones or not unidades:
            return ""
        nombres = {c["n"]: c["nombre"] for u in unidades for c in u["clases"]}
        fechas = _fechas_evaluaciones(cron)
        hoy = date.fromisoformat(_hoy_chile_iso())

        items = []  # (orden, evaluacion, clave de fecha, clases)
        for e in evaluaciones:
            nombre = str(e.get("evaluacion") or "")
            clases = clases_de_evaluacion(e, unidades)
            if not clases:
                continue  # póster, promedio de controles, etc.: no son de clases
            m_epoe = re.match(r"CAT\s*(\d)\s*\(EPOE\s*(\d)\)", nombre, re.IGNORECASE)
            m_cat = re.match(r"CAT\s*(\d)\s*$", nombre, re.IGNORECASE)
            m_ej = re.match(r"Ejercicio\s*(\d)", nombre, re.IGNORECASE)
            if m_epoe:
                orden, clave = int(m_epoe.group(2)) * 10 + 1, f"EPOE{m_epoe.group(2)}"
            elif m_cat:
                orden, clave = int(m_cat.group(1)) * 10, f"CAT{m_cat.group(1)}"
            elif m_ej and "miniepoe" in nombre.lower():
                orden, clave = int(m_ej.group(1)) * 10 + 2, f"EJ{m_ej.group(1)}"
            else:
                continue
            items.append((orden, e, clave, clases))
        if not items:
            return ""
        items.sort(key=lambda x: x[0])

        futuras = sorted(fechas[k] for _, _, k, _ in items if k in fechas and fechas[k] >= hoy)
        proxima = futuras[0] if futuras else None

        tarjetas = []  # una fila por bloque: CAT n, CAT n+3 (EPOE n) y MiniEPOE n
        for orden, e, clave, clases in items:
            f = fechas.get(clave)
            marca, clase_fecha, es_prox, es_hecha = "", "", False, False
            if f is not None:
                if f < hoy:
                    marca, es_hecha = "✔ ", True
                elif f == proxima:
                    marca, clase_fecha, es_prox = "▶ ", " proxima", True
                fecha_txt = f"{f.day} {_MESES_CORTOS[f.month - 1]}"
                if es_prox:
                    fecha_txt = f"Próxima · {fecha_txt}"
            else:
                fecha_txt = ""
            pond = f' · {html.escape(str(e["ponderacion"]))}' if e.get("ponderacion") else ""
            # Solo el código de la clase (el nombre completo ya está en la ruta del curso; queda de tooltip)
            filas = '<div class="ruta-chips">' + "".join(
                f'<span class="ruta-chip" title="{html.escape(nombres.get(n, ""))}"><b>C{n}</b></span>' for n in clases
            ) + "</div>"
            fecha_html = f'<span class="ruta-eval-fecha{clase_fecha}">{html.escape(fecha_txt)}</span>' if fecha_txt else ""
            titulo = str(e.get("evaluacion") or "")
            if orden % 10 == 2:  # "Ejercicio 1: MiniEpoe" -> "MiniEPOE 1"
                titulo = f"MiniEPOE {orden // 10}"
            tarjetas.append(
                f'<div class="ruta-unidad{" actual" if es_prox else ""}{" hecha" if es_hecha else ""}">'
                f'<div class="ruta-u-titulo ruta-eval-cab"><span>{marca}{html.escape(titulo)}{pond}</span>{fecha_html}</div>'
                f'{filas}</div>'
            )
        return (
            '<div class="ruta-clases ruta-evaluaciones">'
            f'<div class="ruta-grid ruta-grid-eval">{"".join(tarjetas)}</div></div>'
        )
    except Exception:
        return ""

# --- PRESENTACIÓN DE RESPUESTAS: separar texto normal de bloques especiales ---
# (Mermaid / material de apoyo / mini controles interactivos)
_PATRON_BLOQUES_ESPECIALES = re.compile(
    r"```\s*(mermaid|material|quiz|pareados)\s*\n(.*?)```", re.DOTALL | re.IGNORECASE
)

# --- DETECCIÓN DE PEDIDOS DE "CONTROL" ESCRITOS DIRECTO EN EL CHAT ---
# Antes, si el estudiante escribía "quiero hacer un control" en el chat (en vez de usar el botón),
# el mensaje se iba por el flujo conversacional normal (tutor.responder), que demostró no ser
# confiable armando controles grandes en el formato correcto (ver la nota junto a
# ControlGeneradoSchema en tutor_core.py). Con este patrón, un pedido así se detecta ANTES de
# mandarlo al tutor conversacional y se redirige al mismo camino determinístico
# (TutorCore.generar_control) que usa el botón del banner — ver más abajo, junto a "control_pendiente".
_PATRON_SOLICITUD_CONTROL = re.compile(
    r"\b(control(?:es)?|quiz(?:zes)?|prueba\s+corta|autoevaluaci[oó]n|evaluaci[oó]n\s+formativa)\b",
    re.IGNORECASE,
)

# En Chile "control" también significa "examen calificado", así que alguien puede preguntar "¿cuándo
# es el próximo control?" (quiere la FECHA, no que se lo generemos). Ese caso ya lo cubre el botón
# "¿Cuándo son las próximas evaluaciones?"/el punto 0 del prompt (cronograma), así que si el mensaje
# suena a pregunta de fecha/calendario, NO lo tratamos como pedido de generar un control nuevo.
_PATRON_PREGUNTA_FECHA_CONTROL = re.compile(
    r"\b(cu[aá]ndo|qu[eé]\s+d[ií]a|fecha|fechas|calendario)\b",
    re.IGNORECASE,
)

# --- DETECCIÓN DE PREGUNTAS POR EL CONTENIDO DE UNA EVALUACIÓN PUNTUAL (ej. "CAT 1", "EPOE 2") ---
# Cuando el estudiante pregunta qué contenidos entran en una evaluación puntual, la respuesta es un
# dato exacto que ya está en contenidos_evaluaciones.json (ver cargar_contenidos_evaluaciones) — no
# algo que requiera que el modelo "razone" ni redacte. Pedirle al tutor conversacional que copie esa
# lista completa desde el contexto demostró no ser 100% confiable (se comió un ítem de la lista de
# "CAT 1" en la práctica), así que estas preguntas se resuelven directo en código — ver
# _buscar_evaluacion_contenidos más arriba y su uso junto a "control_pendiente" más abajo — igual
# que se hizo con la generación de controles (ver la nota junto a ControlGeneradoSchema en
# tutor_core.py): un dato exacto se busca en código, no se le pide de memoria al modelo.
_PATRON_PREGUNTA_CONTENIDO_EVALUACION = re.compile(
    r"\b(contenidos?|temas?|unidades?|materias?|entra|entran|incluye|incluyen|abarca|abarcan|"
    r"comprende|comprenden)\b",
    re.IGNORECASE,
)

# Palabras genéricas del pedido en sí ("quiero hacer un control de...") que se descartan al tratar
# de rescatar SOLO el tema/tópico desde un mensaje de chat — ver _extraer_tema_control.
_PALABRAS_VACIAS_CONTROL = re.compile(
    r"\b(quiero|quisiera|hazme|h[aá]cerme|hacer|realizar|armar|arma|dame|puedes|podr[ií]as|hacer|"
    r"un|una|unos|unas|el|la|los|las|de|del|al|para|sobre|acerca|con|en|"
    r"practicar|preguntas|pregunta|control|controles|quiz|quizzes|autoevaluaci[oó]n|autoevaluarme|"
    r"prueba|corta|evaluaci[oó]n|formativa|me|te|se|gustar[ií]a|por\s+favor|porfa|si|s[ií])\b",
    re.IGNORECASE,
)


def _extraer_tema_control(texto):
    """
    A partir de un mensaje de chat que pide un control (ver _PATRON_SOLICITUD_CONTROL), intenta
    quedarse solo con el tema/tópico mencionado, quitando las palabras genéricas del pedido en sí
    ("quiero hacer un control de...", "hazme un quiz sobre..."). Si después de eso no queda nada
    reconocible, devuelve "" — TutorCore.generar_control interpreta eso como "todo el contenido de
    la asignatura visto hasta ahora".
    """
    limpio = _PALABRAS_VACIAS_CONTROL.sub(" ", texto or "")
    limpio = re.sub(r"\s+", " ", limpio).strip(" ,.;:¿?¡!")
    return limpio if len(limpio) >= 4 else ""


# --- PRUEBAS: ALCANCE (clase / unidad), MARCA INTERNA DEL TUTOR Y RESPUESTAS "SÍ" SUELTAS ---
# El tutor, cuando ofrece una prueba, termina su mensaje con la marca [[OFERTA_PRUEBA]] (ver el punto
# 4 del prompt en tutor_core.py). La app la oculta y recuerda que la próxima respuesta del estudiante
# probablemente indique el alcance ("unidad 4", "clase 6", o solo "sí").
_PATRON_MARCA_OFERTA_PRUEBA = re.compile(r"\s*\[\[\s*OFERTA_PRUEBA\s*\]\]\s*", re.IGNORECASE)

# Respuestas que son solo "sí" (sin decir de qué clase o unidad) a una oferta de prueba.
_PATRON_SI_SUELTO = re.compile(
    r"^\s*[¡!¿]*\s*(s[ií]|sii+|dale|ok|okey|vale|claro|bueno|buena|quiero|vamos|ya|listo|"
    r"por\s+supuesto|s[ií]\s+quiero|s[ií]\s+por\s+favor|hagámoslo|hagamoslo|armémosla|armemosla)\W*$",
    re.IGNORECASE,
)


# Otras formas de pedir una prueba ("una prueba de la clase 6", "quiero rendir un test", "evaluación"):
# palabras más ambiguas que "control"/"quiz" (la gente también dice "¿qué entra en la prueba?" o "¿cuándo
# es la prueba?"), así que acá se exige un verbo de pedido (o un mensaje de 3 palabras o menos) y que NO sea una
# pregunta por fecha ni por contenidos.
_PATRON_PRUEBA_AMPLIA = re.compile(r"\b(prueba|pruebas|test|evaluaci[oó]n|evaluaciones|examen|ex[aá]menes)\b", re.IGNORECASE)
_PATRON_VERBO_DE_PEDIDO = re.compile(
    r"\b(quiero|quisiera|queremos|hazme|h[aá]game|dame|arma|arm[aá]me|armemos|armamos|puedes|podr[ií]as|"
    r"podemos|vamos|hacer|hagamos|realizar|rendir|dar|tomar|practicar|prepara|prep[aá]rame|ponme|"
    r"ofrece|ofr[eé]ceme|crea|cr[eé]ame|genera|gen[eé]rame|necesito|me\s+gustar[ií]a)\b",
    re.IGNORECASE,
)
_PATRON_NO_ES_PEDIDO_DE_PRUEBA = re.compile(
    r"\b(contenidos?|temas?|entra|entran|incluye|incluyen|abarca|abarcan|comprende|comprenden|"
    r"cu[aá]ndo|qu[eé]\s+d[ií]a|fecha|fechas|calendario|nota|notas|resultado|resultados|ponderaci[oó]n)\b",
    re.IGNORECASE,
)


def _es_pedido_de_prueba(texto):
    """True si el mensaje del chat pide generar una prueba/control/quiz (no preguntar por su fecha o contenido)."""
    texto = texto or ""
    if _PATRON_PREGUNTA_FECHA_CONTROL.search(texto):
        return False
    if _PATRON_SOLICITUD_CONTROL.search(texto):
        return True
    if _PATRON_PRUEBA_AMPLIA.search(texto) and not _PATRON_NO_ES_PEDIDO_DE_PRUEBA.search(texto):
        return bool(_PATRON_VERBO_DE_PEDIDO.search(texto)) or len(texto.split()) <= 3
    return False


def _separar_marca_oferta_prueba(texto):
    """(texto_sin_marca, hay_marca) — quita la marca interna [[OFERTA_PRUEBA]] del mensaje del tutor."""
    if not texto or not _PATRON_MARCA_OFERTA_PRUEBA.search(texto):
        return texto, False
    return _PATRON_MARCA_OFERTA_PRUEBA.sub("\n", texto).strip(), True


def contexto_pdfs_para_consulta(cod_materia, texto_actual, historial_previo):
    """
    Texto de los PDF que se le envía al tutor en una consulta normal. Antes se enviaban SIEMPRE las 12
    clases completas (~50 mil tokens por mensaje), lo que agotaba rápido el límite por minuto del plan
    gratuito de Gemini y además favorecía que mezclara clases. Ahora:
    - si el mensaje (o los últimos mensajes del estudiante) nombran una clase, unidad o evaluación, se
      envían SOLO esas clases (con un tope de caracteres que se reparte si son varias);
    - si no se puede saber de qué clase hablan, se envía una versión reducida de TODAS las clases (4.000
      caracteres por clase) para que el tutor siga teniendo material de dónde apoyarse.
    """
    unidades = estructura_unidades(cargar_cronograma(cod_materia))
    clases = []
    if unidades:
        entrada = _buscar_evaluacion_contenidos(cargar_contenidos_evaluaciones(cod_materia), texto_actual)
        if entrada is not None:
            clases = clases_de_evaluacion(entrada, unidades)
        if not clases:
            clases = clases_relevantes(texto_actual, historial_previo, unidades)
    if clases:
        tope = min(12000, max(3000, 48000 // len(clases)))
        return cargar_textos_pdfs_materia(cod_materia, solo_clases=clases, tope_por_archivo=tope)
    return cargar_textos_pdfs_materia(cod_materia, tope_por_archivo=4000)


def _resolver_pedido_prueba(texto, cod_materia, solo_si_claro=False, evaluacion_sugerida=None):
    """
    Decide qué hacer con un pedido de prueba/control. Devuelve (accion, dato):
      ("generar", control_pendiente)  -> alcance claro: hay que armar la prueba (con su plan 10+10 o 24+10)
      ("preguntar", mensaje)          -> falta precisar clase/unidad: se le pregunta al estudiante
      ("seguir", None)                -> (solo con solo_si_claro=True) no era respuesta de alcance: el mensaje
                                         sigue su camino normal hacia el tutor conversacional
    Si el cronograma no permite deducir unidades/clases, cae al comportamiento simple (10 + 10 sobre el
    tema escrito) para no dejar al estudiante sin prueba.
    """
    unidades = estructura_unidades(cargar_cronograma(cod_materia))
    texto = texto or ""

    if not unidades:
        if solo_si_claro:
            return "seguir", None
        return "generar", {"tema": _extraer_tema_control(texto), "n_preguntas": 10, "n_pareados": 10}

    alcance = None
    # 1) ¿Nombró una evaluación puntual (CAT 2, EPOE 1...)? -> las clases que entran en ella
    entrada = _buscar_evaluacion_contenidos(cargar_contenidos_evaluaciones(cod_materia), texto)
    if entrada is not None and solo_si_claro and re.search(
        r"\b(contenidos?|temas?|entra|entran|incluye|incluyen|abarca|abarcan|comprende|comprenden|"
        r"cu[aá]ndo|fecha|fechas)\b", texto, re.IGNORECASE,
    ):
        entrada = None  # estaba preguntando por los contenidos/fecha de la evaluación, no eligiendo alcance
    if entrada is None and evaluacion_sugerida and _PATRON_SI_SUELTO.match(texto):
        for e in cargar_contenidos_evaluaciones(cod_materia):
            if e.get("evaluacion") == evaluacion_sugerida:
                entrada = e
                break
    if entrada is not None:
        clases_eval = clases_de_evaluacion(entrada, unidades)
        if clases_eval:
            alcance = {"modo": "varias", "clases": clases_eval, "unidad": None, "candidatas": []}

    # 2) Si no, interpretar clase / unidad / nombre de clase
    if alcance is None:
        alcance = interpretar_alcance(texto, unidades)

    plan = plan_control(alcance, unidades)
    if plan is not None:
        return "generar", {
            "tema": plan["etiqueta"], "plan": plan,
            "n_preguntas": plan["n_preguntas"], "n_pareados": plan["n_pareados"],
        }

    if solo_si_claro:
        # Esperábamos el alcance: si dijo algo ambiguo o solo "sí", se le vuelve a preguntar; si escribió
        # cualquier otra cosa, se deja pasar al tutor normal.
        if alcance["modo"] in ("ambiguo", "unidad_sin_numero") or _PATRON_SI_SUELTO.match(texto):
            return "preguntar", texto_aclaracion_alcance(alcance, unidades)
        return "seguir", None
    return "preguntar", texto_aclaracion_alcance(alcance, unidades)


def extraer_bloques(texto):
    """
    Divide la respuesta del tutor en bloques ('texto' | 'mermaid' | 'material' | 'quiz' |
    'pareados'), detectando los ```mermaid ... ``` (esquemas/mapas conceptuales), ```material ...
    ``` (id de un audio/video de apoyo, ver materiales.json) y ```quiz ... ```/```pareados ... ```
    (mini controles interactivos, ver render_quiz/render_pareados) que TutorCore puede incluir
    dentro de la respuesta.
    """
    partes = []
    ultimo = 0
    for m in _PATRON_BLOQUES_ESPECIALES.finditer(texto):
        antes = texto[ultimo:m.start()].strip()
        if antes:
            partes.append(("texto", antes))
        tipo_bloque = m.group(1).strip().lower()
        partes.append((tipo_bloque, m.group(2).strip()))
        ultimo = m.end()
    resto = texto[ultimo:].strip()
    if resto:
        partes.append(("texto", resto))
    if not partes:
        partes.append(("texto", texto))
    return partes


def render_mermaid(codigo_mermaid, height=480):
    """
    Renderiza un diagrama Mermaid en el navegador vía CDN (sin instalar nada localmente).
    useMaxWidth=False evita que Mermaid achique el texto para que el diagrama "quepa" en el
    ancho disponible (eso es lo que lo hacía ilegible en esquemas grandes); en vez de achicar
    letra, el diagrama se dibuja a tamaño real y el contenedor scrollea si es más ancho o alto
    que el espacio visible.

    Si el código que generó el modelo tiene un error de sintaxis, Mermaid por defecto muestra un
    ícono de "bomba" sin más contexto. Acá se captura ese error (con mermaid.render + try/catch en
    JS) y en su lugar se muestra el código del diagrama en texto plano, para poder ver qué salió
    mal en vez de solo un ícono roto.
    """
    codigo_js = json.dumps(codigo_mermaid)
    html = f"""
    <div style="width:100%; height:{height-20}px; overflow:auto; border:1px solid #eee;
                border-radius:6px; padding:8px; box-sizing:border-box; font-family:sans-serif;">
      <div id="cognimorph-mermaid-target">Dibujando diagrama…</div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <script>
      mermaid.initialize({{
        startOnLoad: false,
        flowchart: {{ useMaxWidth: false }},
        themeVariables: {{ fontSize: '16px' }}
      }});
      const codigoDiagrama = {codigo_js};
      const objetivo = document.getElementById('cognimorph-mermaid-target');
      mermaid.render('cognimorph-svg', codigoDiagrama).then(function(resultado) {{
        objetivo.innerHTML = resultado.svg;
      }}).catch(function(err) {{
        const escapado = codigoDiagrama.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
        objetivo.innerHTML =
          '<div style="color:#991B1B; margin-bottom:8px;">⚠️ Este diagrama tiene un error de ' +
          'sintaxis y no se pudo dibujar. Código del diagrama (cópialo si necesitas reportarlo):</div>' +
          '<pre style="white-space:pre-wrap; background:#FEF2F2; border:1px solid #EF4444; ' +
          'padding:10px; border-radius:6px; font-size:13px;">' + escapado + '</pre>';
      }});
    </script>
    """
    # Streamlit retiró st.components.v1.html (aviso: "se eliminará después del 2026-06-01") a favor de
    # st.iframe; se usa el nuevo si existe y, si la versión instalada es antigua, el anterior.
    if hasattr(st, "iframe"):
        st.iframe(html, height=height)
    else:
        components.html(html, height=height, scrolling=True)


def _icono_material(entrada):
    tipo = entrada.get("tipo")
    if tipo == "video":
        return "🎬"
    if tipo == "podcast":
        return "🎙️"
    return "🎵"


def abrir_material_flotante(material_id, forzar=False):
    """
    Marca un material como "abierto" en el reproductor flotante (ver mostrar_reproductor_flotante).
    forzar=True se usa solo para una respuesta RECIÉN generada (el estudiante lo acaba de pedir):
    eso anula un cierre previo, porque un pedido explícito nuevo debe volver a abrirlo aunque el
    estudiante haya cerrado ese mismo material antes en la conversación.
    """
    if forzar:
        st.session_state.materiales_cerrados.discard(material_id)
    if material_id in st.session_state.materiales_cerrados:
        return
    if material_id not in st.session_state.materiales_flotantes:
        st.session_state.materiales_flotantes.append(material_id)


def cerrar_material_flotante(material_id):
    st.session_state.materiales_cerrados.add(material_id)
    if material_id in st.session_state.materiales_flotantes:
        st.session_state.materiales_flotantes.remove(material_id)


def render_material(material_id, materiales_disponibles, es_nuevo=False):
    """
    Cuando el tutor incluye un bloque ```material``` en su respuesta (solo debería pasar cuando el
    estudiante ya pidió escuchar/ver ese material puntual — ver punto 6 del prompt en
    tutor_core.py), esto NO reproduce el audio/video aquí mismo dentro del chat: deja una tarjeta
    llamativa confirmando qué se abrió, y el reproductor real aparece en la ventana flotante fija
    (mostrar_reproductor_flotante) para que el estudiante pueda seguir escribiéndole al tutor sin
    perder de vista el reproductor ni tener que buscarlo entre los mensajes.
    Si el id no está en el índice, o el archivo físico todavía no existe en la carpeta
    "materiales" (el profesor aún no lo subió, o el modelo se equivocó de id), avisa con un
    mensaje breve en vez de romper la app.
    """
    entrada = buscar_material_por_id(materiales_disponibles, material_id)
    if not entrada:
        st.info(
            "🎧 Por ahora no tengo un material de apoyo (canción/podcast/video) preparado para este "
            "tema específico — puede que todavía no esté creado. Sigue preguntando y te ayudo con el "
            "contenido igual."
        )
        return
    if not entrada.get("existe"):
        st.info(
            f"🎧 **{entrada.get('titulo', material_id)}** — el archivo todavía no está cargado en "
            "la carpeta de materiales; avísale al profesor si esperabas poder escucharlo/verlo."
        )
        return

    abrir_material_flotante(material_id, forzar=es_nuevo)
    if es_nuevo:
        gam_evento("material", id=material_id, tipo=entrada.get("tipo"))

    titulo = html.escape(entrada.get("titulo") or material_id)
    descripcion = entrada.get("descripcion")
    icono = _icono_material(entrada)
    etiqueta_tipo = {"cancion": "Canción", "podcast": "Podcast", "video": "Video"}.get(
        entrada.get("tipo"), "Material"
    )
    _n_partes = len([p for p in (entrada.get("partes") or []) if p.get("existe")])
    if _n_partes > 1:
        etiqueta_tipo += f" · {_n_partes} partes"

    # OJO: se arma como UNA sola cadena sin saltos de línea ni indentación entre etiquetas. Un
    # bloque de HTML "bonito" con indentación (como antes) hace que Streamlit/Markdown interprete
    # una línea en blanco en medio (ej. cuando no hay "descripcion") como el FIN del bloque HTML, y
    # el resto se muestra como texto plano con las etiquetas visibles — por eso se une todo así.
    piezas = [
        '<div class="cognimorph-tarjeta-material">',
        f'<span class="badge-material">🎉 Material de apoyo · {etiqueta_tipo}</span>',
        '<div class="fila-titulo-material">',
        f'<span class="icono-material">{icono}</span>',
        f'<span class="titulo-material">{titulo}</span>',
        "</div>",
    ]
    if descripcion:
        piezas.append(f'<div class="desc-material">{html.escape(descripcion)}</div>')
    piezas.append(
        '<div class="cta-material">▶️ Dale play abajo a la derecha y sigue estudiando '
        "conmigo mientras suena — puedes pausarlo o cerrarlo (✕) cuando quieras.</div>"
    )
    piezas.append("</div>")
    st.markdown("".join(piezas), unsafe_allow_html=True)


def mostrar_reproductor_flotante(materiales_disponibles):
    """
    Dibuja la ventana flotante fija (position:fixed, ver CSS '.st-key-cognimorph_reproductor_flotante')
    con los materiales que el estudiante ha pedido escuchar/ver y todavía no ha cerrado. Se llama una
    sola vez por ejecución del script, en un punto fijo del cuerpo principal (después de resolver la
    asignatura activa en la barra lateral) — así, mientras la lista de materiales abiertos no cambie,
    Streamlit reutiliza el mismo reproductor de audio/video entre reruns (por ejemplo, cuando el
    estudiante manda un mensaje nuevo) en vez de recrearlo, que es lo que le permite seguir sonando
    sin reiniciarse mientras la conversación sigue.
    No dibuja nada si no hay ningún material abierto (para no dejar un recuadro vacío flotando).
    """
    ids_activos = list(st.session_state.get("materiales_flotantes", []))
    if not ids_activos:
        return

    contenedor = st.container(key="cognimorph_reproductor_flotante")
    with contenedor:
        st.markdown(
            '<div class="cognimorph-flotante-titulo">🎧 Escuchando/viendo ahora</div>',
            unsafe_allow_html=True,
        )
        for material_id in ids_activos:
            entrada = buscar_material_por_id(materiales_disponibles, material_id)
            if not entrada or not entrada.get("existe"):
                # El archivo se movió/borró después de abrirse: lo sacamos en silencio.
                cerrar_material_flotante(material_id)
                continue

            col_titulo, col_cerrar = st.columns([5, 1])
            with col_titulo:
                st.markdown(
                    f'<div class="cognimorph-flotante-item-titulo">{_icono_material(entrada)} '
                    f'{entrada.get("titulo") or material_id}</div>',
                    unsafe_allow_html=True,
                )
            with col_cerrar:
                if st.button("✕", key=f"cerrar_flot_{material_id}", help="Cerrar este reproductor"):
                    cerrar_material_flotante(material_id)
                    st.rerun()

            if entrada.get("descripcion"):
                st.markdown(
                    f'<div class="cognimorph-flotante-item-desc">{entrada["descripcion"]}</div>',
                    unsafe_allow_html=True,
                )

            extension = os.path.splitext(entrada["archivo"])[1].lower()
            partes_ok = [p for p in (entrada.get("partes") or []) if p.get("existe")]
            try:
                if len(partes_ok) > 1:
                    # Material en varias partes: una pestaña por parte, en orden.
                    # Pestañas cortas ("Parte 1", "Parte 2"...) para que quepan en la ventana flotante; el
                    # nombre de cada parte va como subtítulo dentro de la pestaña.
                    pestanas = st.tabs([f"Parte {i + 1}" for i in range(len(partes_ok))])
                    for pestana, parte in zip(pestanas, partes_ok):
                        with pestana:
                            if parte.get("titulo"):
                                st.caption(f'**{parte["titulo"]}**')
                            st.video(parte["ruta_completa"])
                elif len(partes_ok) == 1:
                    st.video(partes_ok[0]["ruta_completa"])
                elif extension in EXTENSIONES_VIDEO:
                    st.video(entrada["ruta_completa"])
                else:
                    st.audio(entrada["ruta_completa"])
            except Exception:
                st.warning("No se pudo reproducir este archivo (formato no soportado o archivo dañado).")

            st.markdown(
                '<div class="cognimorph-flotante-hint">▶️ Sigue conversando abajo mientras esto '
                'suena — pon pausa o cierra (✕) cuando termines.</div>',
                unsafe_allow_html=True,
            )
            st.markdown("---")


def render_quiz(contenido_json, idx_bloque, revelar=False):
    """
    Dibuja las preguntas de selección múltiple de un bloque ```quiz``` (ver punto 7 del prompt en
    tutor_core.py). SIN retroalimentación mientras el estudiante responde: la corrección aparece
    recién cuando envía la prueba completa (revelar=True; ahí las alternativas quedan bloqueadas — un
    solo intento). Devuelve {"aciertos", "total", "respondidas", "tipo"} para que
    mostrar_respuesta_tutor arme el puntaje total, o None si el bloque no se pudo leer.

    OJO CON LAS KEYS: las keys de los widgets se arman desde un hash del contenido del bloque (no
    desde key_sufijo), porque key_sufijo cambia de "nueva_N" a "hist_N" para el MISMO mensaje entre
    el momento en que se genera y los reruns siguientes, y una key distinta borra la selección.
    """
    try:
        datos = json.loads(contenido_json)
        preguntas = datos["preguntas"]
        if not isinstance(preguntas, list) or not preguntas:
            raise ValueError("El bloque quiz no trae ninguna pregunta.")
    except Exception as e:
        st.warning(f"⚠️ Este mini control no se pudo mostrar (formato inválido: {e}).")
        return None

    hash_contenido = hashlib.sha1(contenido_json.encode("utf-8")).hexdigest()[:12]
    key_base = f"quiz_{hash_contenido}_{idx_bloque}"
    total = 0
    respondidas = 0
    aciertos = 0

    for i, pregunta in enumerate(preguntas):
        try:
            texto_pregunta = pregunta["pregunta"]
            alternativas = pregunta["alternativas"]
            idx_correcta = pregunta["correcta"]
            if not (0 <= idx_correcta < len(alternativas)):
                raise ValueError("el índice de 'correcta' no calza con la lista de alternativas")
        except Exception as e:
            st.warning(f"⚠️ La pregunta {i + 1} de este control no se pudo mostrar ({e}).")
            continue

        total += 1
        st.markdown(f"**{i + 1}. {texto_pregunta}**")
        idx_elegida = st.radio(
            "Elige una alternativa:",
            options=list(range(len(alternativas))),
            format_func=lambda j, alts=alternativas: alts[j],
            index=None,
            key=f"{key_base}_p{i}",
            label_visibility="collapsed",
            disabled=revelar,
        )
        if idx_elegida is not None:
            respondidas += 1
            if idx_elegida == idx_correcta:
                aciertos += 1
        if revelar and idx_elegida is not None:
            if idx_elegida == idx_correcta:
                st.success(f"✅ ¡Correcto! {pregunta.get('retroalimentacion_correcta', '')}".strip())
            else:
                correcta_txt = alternativas[idx_correcta]
                st.error(
                    f"❌ No es esa. La respuesta correcta es: **{correcta_txt}**. "
                    f"{pregunta.get('retroalimentacion_incorrecta', '')}".strip()
                )
        st.markdown("")

    return {"aciertos": aciertos, "total": total, "respondidas": respondidas, "tipo": "quiz"}


def render_pareados(contenido_json, idx_bloque, revelar=False):
    """
    Dibuja los términos pareados de un bloque ```pareados``` (ver punto 7 del prompt en tutor_core.py):
    cada término tiene un menú con TODAS las definiciones (mezcladas una sola vez y guardadas en
    session_state para que el orden no cambie entre reruns). Igual que en render_quiz, no hay
    retroalimentación hasta que el estudiante envía la prueba completa (revelar=True; los menús quedan
    bloqueados). Devuelve {"aciertos", "total", "respondidas", "tipo"} o None si el bloque no se pudo leer.
    Las keys se arman desde un hash del contenido (ver la nota de render_quiz).
    """
    try:
        datos = json.loads(contenido_json)
        terminos = datos["terminos"]
        if not isinstance(terminos, list) or len(terminos) < 2:
            raise ValueError("el bloque pareados necesita al menos 2 términos.")
        for t in terminos:
            if not t.get("termino") or not t.get("definicion"):
                raise ValueError("hay un término sin 'termino' o sin 'definicion'.")
    except Exception as e:
        st.warning(f"⚠️ Este mini control no se pudo mostrar (formato inválido: {e}).")
        return None

    hash_contenido = hashlib.sha1(contenido_json.encode("utf-8")).hexdigest()[:12]
    key_base = f"pareados_{hash_contenido}_{idx_bloque}"
    key_orden = f"{key_base}_orden_defs"
    if key_orden not in st.session_state:
        definiciones_mezcladas = [t["definicion"] for t in terminos]
        random.shuffle(definiciones_mezcladas)
        st.session_state[key_orden] = definiciones_mezcladas
    definiciones_mezcladas = st.session_state[key_orden]

    if datos.get("instrucciones"):
        st.markdown(f"*{datos['instrucciones']}*")

    PLACEHOLDER = "— Selecciona una definición —"
    aciertos = 0
    respondidas = 0
    for i, t in enumerate(terminos):
        # El término y su selectbox van UNO ENCIMA DEL OTRO: así el menú aprovecha todo el ancho y no
        # corta con "..." las definiciones largas (ver también el CSS de white-space/word-break).
        st.markdown(f"**{t['termino']}**")
        elegida = st.selectbox(
            f"Definición para {t['termino']}",
            options=[PLACEHOLDER] + definiciones_mezcladas,
            key=f"{key_base}_sel_{i}",
            label_visibility="collapsed",
            disabled=revelar,
        )
        if elegida != PLACEHOLDER:
            respondidas += 1
            if elegida == t["definicion"]:
                aciertos += 1
        if revelar and elegida != PLACEHOLDER:
            if elegida == t["definicion"]:
                st.success(f"✅ **{t['termino']}** → {elegida}")
            else:
                st.error(f"❌ **{t['termino']}** → elegiste: {elegida}\n\n   Correcta: {t['definicion']}")
        st.markdown("")

    return {"aciertos": aciertos, "total": len(terminos), "respondidas": respondidas, "tipo": "pareados"}


def _marcar_prueba_enviada(key_prueba):
    st.session_state[f"{key_prueba}_enviada"] = True


def _area_envio_prueba(key_prueba, resultados, enviada):
    """
    Cierre de una prueba (selección múltiple + términos pareados): mientras no se envía, muestra el avance
    y el botón "Enviar prueba" (activo solo con TODO respondido); una vez enviada, muestra el puntaje
    total y lo registra (insignias y XP). Un solo intento por prueba.
    """
    total = sum(r["total"] for r in resultados)
    respondidas = sum(r["respondidas"] for r in resultados)
    aciertos = sum(r["aciertos"] for r in resultados)
    if total == 0:
        return
    if not enviada:
        st.caption(f"Has respondido {respondidas} de {total}. Cuando termines, envía la prueba para ver tu retroalimentación.")
        st.button(
            "📨 Enviar prueba", key=f"{key_prueba}_btn_enviar", disabled=(respondidas < total),
            on_click=_marcar_prueba_enviada, args=(key_prueba,),
        )
        return
    pct = round(100 * aciertos / total)
    partes = " · ".join(
        f"{'Selección múltiple' if r['tipo'] == 'quiz' else 'Términos pareados'}: {r['aciertos']}/{r['total']}"
        for r in resultados
    )
    if pct >= 80:
        cierre = "🌟 ¡Excelente trabajo!"
    elif pct >= 60:
        cierre = "👍 Vas bien. Repasa lo que fallaste y vuelve a intentarlo con otra prueba."
    else:
        cierre = "💪 Todavía hay temas por reforzar. Pídele a CogniMorph que repasen juntos lo que fallaste."
    st.info(f"🏁 **Puntaje final: {aciertos} de {total} ({pct} %)**  \n{partes}  \n{cierre}")
    st.caption("Esta prueba ya fue enviada. Para intentarlo de nuevo, pide una prueba nueva.")
    gam_evento(
        "prueba", clave=key_prueba, aciertos=aciertos, total=total,
        n_sm=sum(r["total"] for r in resultados if r["tipo"] == "quiz"),
    )


def _formatear_control_como_bloques(datos, tema=None):
    """
    Convierte el dict estructurado que devuelve TutorCore.generar_control() (JSON forzado por
    schema — ver la nota junto a ControlGeneradoSchema en tutor_core.py) en el mismo formato de
    texto con bloques ```quiz```/```pareados``` que ya sabe dibujar mostrar_respuesta_tutor. Así
    se reutiliza TODA la infraestructura existente (widgets clickeables, descarga a PDF,
    reproductor flotante) sin cambios, sin depender de que el modelo "se acuerde" de escribir los
    bloques a mano dentro de una respuesta conversacional libre — que es justo lo que fallaba
    antes con controles grandes (8 preguntas + 8 pareados).
    """
    preguntas = (datos or {}).get("preguntas") or []
    terminos = (datos or {}).get("terminos") or []

    tema_limpio = (tema or "").strip()
    partes = [f"📝 **Aquí tienes tu prueba{f' de {tema_limpio}' if tema_limpio else ''}.**"]

    if preguntas:
        partes.append(
            "**Parte 1 — Selección múltiple**\n```quiz\n"
            + json.dumps({"preguntas": preguntas}, ensure_ascii=False)
            + "\n```"
        )
    if terminos:
        partes.append(
            "**Parte 2 — Términos pareados**\n```pareados\n"
            + json.dumps(
                {"instrucciones": "Selecciona la definición correcta para cada término.", "terminos": terminos},
                ensure_ascii=False,
            )
            + "\n```"
        )
    if not preguntas and not terminos:
        partes.append("⚠️ No se generó ninguna pregunta ni término pareado para este control; intenta pedirlo de nuevo.")
    else:
        partes.append("¡Mucho éxito! Cuando termines, cuéntame si quieres repasar algo puntual o hacer otra prueba.")

    return "\n\n".join(partes)


def _codificar_mermaid_pako(codigo_mermaid):
    """Codifica el diagrama en el formato que usan mermaid.live / mermaid.ink para generar
    una imagen a partir del texto del diagrama (comprimido con deflate + base64 url-safe)."""
    estado = {"code": codigo_mermaid, "mermaid": {"theme": "default"}}
    payload = json.dumps(estado).encode("utf-8")
    comprimido = zlib.compress(payload, 9)
    return base64.urlsafe_b64encode(comprimido).decode().rstrip("=")


def obtener_png_mermaid(codigo_mermaid, ancho=1000, timeout=12):
    """
    Pide a mermaid.ink (servicio público) que renderice el diagrama como PNG, para poder
    incrustarlo en el PDF. Si algo falla (sin internet, formato no aceptado, servicio caído),
    devuelve None y quien llama debe seguir funcionando sin el diagrama incrustado.
    Nota: esto envía el CÓDIGO del diagrama (los textos de las etiquetas, no datos del
    estudiante) a un servicio externo — razonable para contenido académico, pero queda dicho.
    """
    try:
        codigo_codificado = _codificar_mermaid_pako(codigo_mermaid)
        url = f"https://mermaid.ink/img/pako:{codigo_codificado}?type=png&width={ancho}&bgColor=white"
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
            return r.content
    except Exception:
        pass
    return None


def obtener_png_mermaid_cacheado(codigo_mermaid, ancho=1000):
    """
    Envuelve obtener_png_mermaid() con una caché en session_state, indexada por el contenido
    del diagrama. Evita pedirle la misma imagen a mermaid.ink dos veces (una para el botón de
    descarga PNG del esquema y otra al incrustarlo en el PDF) y evita repetir la llamada de red
    en cada rerun de Streamlit mientras el diagrama no cambie.
    """
    cache = st.session_state.setdefault("cache_pngs_mermaid", {})
    clave = hashlib.sha1(codigo_mermaid.encode("utf-8")).hexdigest()
    if clave not in cache:
        cache[clave] = obtener_png_mermaid(codigo_mermaid, ancho=ancho)
    return cache[clave]


_SUB_SUPER_MAP = str.maketrans({
    "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4", "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁺": "+", "⁻": "-",
})


def _md_inline_a_reportlab(texto):
    # ReportLab (fuentes base) no soporta glifos de sub/superíndice unicode: se aplanan antes de escapar.
    texto = texto.translate(_SUB_SUPER_MAP)
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    return texto


MARGEN_LATERAL_PDF = 1.5 * cm
ANCHO_UTIL_PDF_PT = LETTER[0] - 2 * MARGEN_LATERAL_PDF  # ancho de página menos márgenes izq/der


def _dibujar_encabezado_pie_pdf(canvas_obj, doc_obj, asignatura, ruta_logo):
    """
    Dibuja encabezado (logo UDLA + nombre de la asignatura) y pie de página (Departamento,
    fecha de generación y N° de página) en CADA página del PDF. Se usa como callback de
    SimpleDocTemplate (onFirstPage/onLaterPages), no como parte del "story" — por eso no
    compite por espacio con el contenido, solo con los márgenes reservados en generar_pdf_desde_texto.
    """
    ancho_pagina, alto_pagina = LETTER
    canvas_obj.saveState()

    # --- Encabezado ---
    if ruta_logo and os.path.exists(ruta_logo) and not ruta_logo.lower().endswith(".svg"):
        try:
            lector_img = ImageReader(ruta_logo)
            ancho_img, alto_img = lector_img.getSize()
            alto_dibujo = 0.9 * cm
            ancho_dibujo = alto_dibujo * (ancho_img / alto_img)
            canvas_obj.drawImage(
                lector_img, MARGEN_LATERAL_PDF, alto_pagina - 1.65 * cm,
                width=ancho_dibujo, height=alto_dibujo,
                preserveAspectRatio=True, mask="auto",
            )
        except Exception:
            pass

    y_texto_encabezado = alto_pagina - 1.15 * cm
    canvas_obj.setFont("Helvetica-Bold", 9)
    canvas_obj.setFillColor(colors.HexColor("#EA580C"))
    canvas_obj.drawRightString(ancho_pagina - MARGEN_LATERAL_PDF, y_texto_encabezado, "CogniMorph — Tutor IA DMYF UDLA")
    if asignatura:
        canvas_obj.setFont("Helvetica", 8)
        canvas_obj.setFillColor(colors.HexColor("#555555"))
        canvas_obj.drawRightString(ancho_pagina - MARGEN_LATERAL_PDF, y_texto_encabezado - 11, asignatura)

    canvas_obj.setStrokeColor(colors.HexColor("#EA580C"))
    canvas_obj.setLineWidth(1)
    canvas_obj.line(MARGEN_LATERAL_PDF, alto_pagina - 1.8 * cm, ancho_pagina - MARGEN_LATERAL_PDF, alto_pagina - 1.8 * cm)

    # --- Pie de página ---
    canvas_obj.setFont("Helvetica", 7.5)
    canvas_obj.setFillColor(colors.HexColor("#777777"))
    canvas_obj.drawString(MARGEN_LATERAL_PDF, 1.15 * cm, "Departamento de Morfología y Función — Facultad de Salud y Ciencias Sociales, UDLA")
    canvas_obj.drawString(
        MARGEN_LATERAL_PDF, 1.15 * cm - 10,
        f"Generado por CogniMorph el {datetime.now().strftime('%d-%m-%Y %H:%M')}",
    )
    canvas_obj.drawRightString(ancho_pagina - MARGEN_LATERAL_PDF, 1.15 * cm, f"Página {canvas_obj.getPageNumber()}")
    canvas_obj.setStrokeColor(colors.HexColor("#DDDDDD"))
    canvas_obj.line(MARGEN_LATERAL_PDF, 1.4 * cm, ancho_pagina - MARGEN_LATERAL_PDF, 1.4 * cm)

    canvas_obj.restoreState()


def _agregar_texto_al_story(texto, styles, story):
    """Convierte un bloque de texto (markdown simple) en flowables de ReportLab, en orden."""
    lineas = texto.split("\n")
    i = 0
    while i < len(lineas):
        linea = lineas[i].rstrip()
        if linea.strip().startswith("|"):
            filas_tabla = []
            while i < len(lineas) and lineas[i].strip().startswith("|"):
                fila = [c.strip() for c in lineas[i].strip().strip("|").split("|")]
                if not re.fullmatch(r"[-: ]+", "".join(fila)):
                    filas_tabla.append([_md_inline_a_reportlab(c) for c in fila])
                i += 1
            if filas_tabla:
                filas_tabla = [[Paragraph(c, styles["Normal"]) for c in fila] for fila in filas_tabla]
                tabla = Table(filas_tabla, hAlign="LEFT")
                tabla.setStyle(TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EA580C")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]))
                story.append(tabla)
                story.append(Spacer(1, 10))
            continue
        if linea.startswith("### "):
            story.append(Paragraph(_md_inline_a_reportlab(linea[4:]), styles["Heading3"]))
        elif linea.startswith("## "):
            story.append(Paragraph(_md_inline_a_reportlab(linea[3:]), styles["Heading2"]))
        elif linea.startswith("# "):
            story.append(Paragraph(_md_inline_a_reportlab(linea[2:]), styles["Heading1"]))
        elif linea.strip().startswith(("- ", "* ")):
            story.append(Paragraph("• " + _md_inline_a_reportlab(linea.strip()[2:]), styles["Normal"]))
        elif linea.strip():
            story.append(Paragraph(_md_inline_a_reportlab(linea.strip()), styles["Normal"]))
        else:
            story.append(Spacer(1, 6))
        i += 1


def _agregar_diagrama_al_story(codigo_mermaid, styles, story):
    """Intenta incrustar el diagrama como imagen; si el servicio de renderizado no responde,
    deja una nota breve en su lugar (nunca revienta la generación del PDF)."""
    png_bytes = obtener_png_mermaid_cacheado(codigo_mermaid)
    if png_bytes:
        try:
            img = PILImage.open(BytesIO(png_bytes))
            ancho_px, alto_px = img.size
            ancho_pdf = min(ANCHO_UTIL_PDF_PT, ancho_px)
            alto_pdf = ancho_pdf * (alto_px / ancho_px)
            story.append(RLImage(BytesIO(png_bytes), width=ancho_pdf, height=alto_pdf))
            story.append(Spacer(1, 10))
            return
        except Exception:
            pass
    story.append(Paragraph(
        "<i>(No se pudo generar la imagen del diagrama para este PDF; revísalo en el chat.)</i>",
        styles["Normal"],
    ))
    story.append(Spacer(1, 8))


def _agregar_material_al_story(material_id, materiales_disponibles, styles, story):
    """El PDF no puede reproducir audio/video: deja una nota con el título del material ofrecido,
    para que quede registrado que existe y el estudiante sepa que debe ir a buscarlo al chat."""
    entrada = buscar_material_por_id(materiales_disponibles, material_id)
    titulo_material = entrada.get("titulo") if entrada else material_id
    story.append(Paragraph(
        f"<i>(Material de apoyo mencionado: {_md_inline_a_reportlab(titulo_material)} — disponible "
        "para escuchar/ver en el chat, no incluido en este PDF.)</i>",
        styles["Normal"],
    ))
    story.append(Spacer(1, 8))


def _agregar_quiz_al_story(contenido_json, styles, story):
    """
    El PDF no puede ofrecer alternativas clickeables ni feedback interactivo: en su lugar deja cada
    pregunta con sus alternativas y marca la correcta (✔), para que sirva como material de estudio
    ya resuelto (igual que el resto del PDF, que entrega la respuesta completa, no un formulario en
    blanco — ver ENTREGA COMPLETA en el prompt). Si el JSON viene mal formado, deja una nota breve
    en vez de romper el resto del documento.
    """
    try:
        datos = json.loads(contenido_json)
        preguntas = datos["preguntas"]
    except Exception:
        story.append(Paragraph("<i>(No se pudo incluir este mini control en el PDF.)</i>", styles["Normal"]))
        story.append(Spacer(1, 8))
        return

    for i, pregunta in enumerate(preguntas):
        try:
            texto_pregunta = pregunta["pregunta"]
            alternativas = pregunta["alternativas"]
            idx_correcta = pregunta["correcta"]
        except Exception:
            continue
        story.append(Paragraph(f"<b>{i + 1}. {_md_inline_a_reportlab(texto_pregunta)}</b>", styles["Normal"]))
        for j, alt in enumerate(alternativas):
            marca = "✔ " if j == idx_correcta else "&nbsp;&nbsp;&nbsp;"
            story.append(Paragraph(f"{marca}{_md_inline_a_reportlab(alt)}", styles["Normal"]))
        story.append(Spacer(1, 8))


def _agregar_pareados_al_story(contenido_json, styles, story):
    """Igual que _agregar_quiz_al_story: el PDF muestra los pares ya resueltos (correcta), no un
    ejercicio en blanco — para que sirva como resumen de estudio."""
    try:
        datos = json.loads(contenido_json)
        terminos = datos["terminos"]
    except Exception:
        story.append(Paragraph("<i>(No se pudo incluir este mini control en el PDF.)</i>", styles["Normal"]))
        story.append(Spacer(1, 8))
        return

    filas = [[Paragraph("<b>Término</b>", styles["Normal"]), Paragraph("<b>Definición</b>", styles["Normal"])]]
    for t in terminos:
        if t.get("termino") and t.get("definicion"):
            filas.append([
                Paragraph(_md_inline_a_reportlab(t["termino"]), styles["Normal"]),
                Paragraph(_md_inline_a_reportlab(t["definicion"]), styles["Normal"]),
            ])
    if len(filas) > 1:
        tabla = Table(filas, hAlign="LEFT", colWidths=[ANCHO_UTIL_PDF_PT * 0.3, ANCHO_UTIL_PDF_PT * 0.7])
        tabla.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EA580C")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(tabla)
        story.append(Spacer(1, 10))


def generar_pdf_desde_texto(texto_completo, titulo="Respuesta de CogniMorph", asignatura=None, ruta_logo=None, materiales_disponibles=None):
    """
    Convierte la respuesta (markdown simple + diagramas Mermaid) en un PDF descargable,
    respetando el orden en que aparecen texto y diagramas en la respuesta original.
    El contenido en sí sigue yendo directo al grano (sin saludos ni relleno conversacional);
    lo único institucional es el encabezado/pie que se dibuja en cada página vía
    _dibujar_encabezado_pie_pdf (logo, asignatura, depto., fecha y N° de página).
    """
    try:
        partes = extraer_bloques(texto_completo)

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=LETTER,
            topMargin=2.2 * cm, bottomMargin=2.0 * cm,
            leftMargin=MARGEN_LATERAL_PDF, rightMargin=MARGEN_LATERAL_PDF,
        )
        styles = getSampleStyleSheet()
        story = [Paragraph(titulo, styles["Heading2"]), Spacer(1, 10)]

        for tipo, contenido in partes:
            if tipo == "mermaid":
                _agregar_diagrama_al_story(contenido, styles, story)
            elif tipo == "material":
                _agregar_material_al_story(contenido, materiales_disponibles, styles, story)
            elif tipo == "quiz":
                _agregar_quiz_al_story(contenido, styles, story)
            elif tipo == "pareados":
                _agregar_pareados_al_story(contenido, styles, story)
            else:
                _agregar_texto_al_story(contenido, styles, story)

        def _encabezado_pie(canvas_obj, doc_obj):
            _dibujar_encabezado_pie_pdf(canvas_obj, doc_obj, asignatura, ruta_logo)

        doc.build(story, onFirstPage=_encabezado_pie, onLaterPages=_encabezado_pie)
        return buffer.getvalue()
    except Exception:
        return None


def mostrar_respuesta_tutor(texto, key_sufijo, permitir_descarga=True, asignatura_sel="", ruta_logo=None, materiales_disponibles=None, es_respuesta_nueva=False):
    """
    Muestra la respuesta del tutor (texto + diagramas Mermaid + material de apoyo si los hay) y,
    opcionalmente:
    - un botón por cada esquema/diagrama para descargarlo suelto como imagen PNG (para que el
      estudiante arme su propio documento con eso), y
    - un botón para descargar la respuesta COMPLETA (texto, tablas y esquemas incrustados) como PDF.
    Las tablas solo existen dentro del PDF completo (no tiene sentido una tabla "suelta" como imagen);
    el audio/video de apoyo aparece en el reproductor flotante, no incrustado aquí (ver
    render_material). es_respuesta_nueva=True solo para la respuesta que se ACABA de generar (no al
    redibujar el historial) — es lo que permite reabrir un material que el estudiante había cerrado
    antes, si lo vuelve a pedir explícitamente.
    """
    bloques = extraer_bloques(texto)
    idx_tests = [i for i, (t, _c) in enumerate(bloques) if t in ("quiz", "pareados")]
    ultimo_test = idx_tests[-1] if idx_tests else None
    key_prueba = None
    enviada = False
    resultados_prueba = []
    if idx_tests:
        key_prueba = "prueba_" + hashlib.sha1(
            "||".join(c for t, c in bloques if t in ("quiz", "pareados")).encode("utf-8")
        ).hexdigest()[:12]
        enviada = bool(st.session_state.get(f"{key_prueba}_enviada"))

    for idx_bloque, (tipo, contenido) in enumerate(bloques):
        if tipo == "mermaid":
            if es_respuesta_nueva:
                gam_evento("mapa")
            try:
                render_mermaid(contenido)
            except Exception:
                st.warning("No se pudo renderizar el diagrama; se muestra el código:")
                st.code(contenido, language="text")

            if permitir_descarga:
                png_bytes = obtener_png_mermaid_cacheado(contenido)
                if png_bytes:
                    st.download_button(
                        "🖼️ Descargar este esquema como imagen (PNG)",
                        data=png_bytes,
                        file_name="esquema_cognimorph.png",
                        mime="image/png",
                        key=f"png_{key_sufijo}_{idx_bloque}",
                    )
        elif tipo == "material":
            render_material(contenido, materiales_disponibles, es_nuevo=es_respuesta_nueva)
        elif tipo == "quiz":
            r = render_quiz(contenido, idx_bloque, revelar=enviada)
            if r:
                resultados_prueba.append(r)
            if idx_bloque == ultimo_test:
                _area_envio_prueba(key_prueba, resultados_prueba, enviada)
        elif tipo == "pareados":
            r = render_pareados(contenido, idx_bloque, revelar=enviada)
            if r:
                resultados_prueba.append(r)
            if idx_bloque == ultimo_test:
                _area_envio_prueba(key_prueba, resultados_prueba, enviada)
        else:
            st.markdown(contenido)

    if permitir_descarga:
        pdf_bytes = generar_pdf_desde_texto(
            texto, asignatura=asignatura_sel, ruta_logo=ruta_logo, materiales_disponibles=materiales_disponibles,
        )
        if pdf_bytes:
            st.download_button(
                "📄 Descargar esta respuesta como PDF",
                data=pdf_bytes,
                file_name="respuesta_cognimorph.pdf",
                mime="application/pdf",
                key=f"pdf_{key_sufijo}",
            )

# --- SALUDO INICIAL (neutral, orienta sobre todo lo que el tutor puede hacer) ---
# El saludo muestra 4 textos clicables (hacen lo que antes hacían los botones rápidos y el banner de la prueba).
_DETALLE_PRUEBA = (
    "Elige una <b>clase</b> (10 preguntas de selección múltiple + 10 términos pareados) o una <b>unidad</b> "
    "completa (24 preguntas + 10 términos pareados). Verás tu retroalimentación y tu puntaje al enviar la prueba."
)
_TEXTO_ACCIONES_SALUDO = [
    ("fechas", "📅 Fechas de evaluaciones y qué contenidos entran en cada una, según el cronograma oficial."),
    ("repasar", "📖 Repasar cualquier tema del curso contigo, a tu ritmo."),
    ("prueba", "📝 Armarte preguntas de práctica o quizzes formativos para autoevaluarte."),
    ("caso", "🩺 Trabajar casos clínicos aplicados a lo que estás viendo."),
]


def _saludo_partes(asignatura_sel, alumno_activo):
    """(intro, cola) del saludo; las 4 acciones van entre ambas."""
    intro = (
        f"¡Hola **{alumno_activo['nombre']}**! Soy **CogniMorph**, tu tutor inteligente de {asignatura_sel}.\n\n"
        "Puedo ayudarte con cosas como (pulsa la que quieras):"
    )
    cola = ""
    if PF is not None and not _perfil_guardado():
        cola += (
            "🧭 Y si quieres sacarle más provecho a CogniMorph, te invito a descubrir tu **Mapa de estudio** "
            "(unos 4 minutos, está en la tarjeta de arriba): así te recomiendo recursos y técnicas a tu medida.\n\n"
        )
    if alumno_activo["riesgo"] == "ALTO":
        cola += (
            f"Además, vi que te podría servir reforzar **{alumno_activo['tema_debil']}** — "
            "¿partimos por ahí o prefieres otra cosa?"
        )
    else:
        cola += "¿Por dónde quieres partir hoy?"
    return intro, cola


def generar_saludo(asignatura_sel, alumno_activo):
    """Texto plano del saludo (es el que guarda el historial y ve el modelo como primer mensaje)."""
    intro, cola = _saludo_partes(asignatura_sel, alumno_activo)
    lineas = [f"- {t}" for k, t in _TEXTO_ACCIONES_SALUDO]
    # el detalle de la prueba va como subtema de "Armarte preguntas de práctica"
    detalle = re.sub(r"</?b>", "**", _DETALLE_PRUEBA)
    lineas.insert(3, f"    - {detalle}")
    return intro + "\n\n" + "\n".join(lineas) + "\n\n" + cola


# --- DIÁLOGO DE APERTURA (Repasar / Armar pruebas / Casos clínicos) ---
# Al elegir una de estas tres acciones del saludo, el tutor abre la conversación con una pregunta fija (sin llamar
# al modelo): no se asume que el estudiante quiera trabajar la última clase. Debajo del mensaje hay dos atajos
# ("La última clase" y "Elegir otra clase o unidad"), y el estudiante también puede responder escribiendo.
_APERTURA_USUARIO = {
    "repasar": "Quiero repasar un tema.",
    "prueba": "Quiero hacer una prueba de práctica.",
    "caso": "Quiero trabajar un caso clínico.",
}
_APERTURA_TUTOR = {
    "repasar": "¡Excelente, {n}! 📖 ¿Qué quieres repasar hoy?",
    "prueba": "¡Excelente, {n}! 📝 ¿De qué quieres que armemos tu prueba de práctica? Puede ser una clase o una unidad completa.",
    "caso": "¡Excelente, {n}! 🩺 ¿Sobre qué tema quieres trabajar un caso clínico?",
}


def _primer_nombre(nombre_completo):
    partes = (nombre_completo or "").split()
    return partes[0].capitalize() if partes else ""


def _ultima_clase(cod_materia):
    """(n, nombre) de la clase más reciente que ya empezó según el calendario, o None si el curso no trae fechas."""
    try:
        cron = cargar_cronograma(cod_materia)
        fechas = _fechas_clases(cron)
        if not fechas:
            return None
        hoy = date.fromisoformat(_hoy_chile_iso())
        pasadas = [(f, n) for n, f in fechas.items() if f <= hoy]
        if not pasadas:
            return None
        n = max(pasadas)[1]
        for u in estructura_unidades(cron):
            for c in u["clases"]:
                if c["n"] == n:
                    return n, c["nombre"]
        return None
    except Exception:
        return None


def _abrir_dialogo_apertura(tipo, nombre_alumno):
    """Agrega al chat el turno fijo que abre el diálogo (se ejecuta como callback, antes de redibujar la página)."""
    ya = st.session_state.get("dialogo_apertura")
    msgs = st.session_state.get("mensajes") or []
    if ya and ya.get("tipo") == tipo and ya.get("idx") == len(msgs) - 1:
        return  # ya está abierto y es lo último de la conversación: no se duplica
    st.session_state.selector_alcance = None
    # si venía esperando el alcance de una prueba, solo se conserva cuando ahora se pidió una prueba
    st.session_state.esperando_alcance_control = {"eval": None} if tipo == "prueba" else None
    msgs.append({"role": "user", "content": _APERTURA_USUARIO[tipo]})
    msgs.append({"role": "assistant", "content": _APERTURA_TUTOR[tipo].format(n=_primer_nombre(nombre_alumno) or "")
                 .replace("Excelente, !", "Excelente!")})
    st.session_state.mensajes = msgs
    st.session_state.dialogo_apertura = {"tipo": tipo, "idx": len(msgs) - 1}


def _apertura_responder(tipo, modo, n=None, nombre=None):
    """Callback de los atajos del diálogo: 'ultima' envía lo pedido sobre la última clase; 'otra' abre el selector."""
    if modo == "otra":
        st.session_state.selector_alcance = tipo
        return
    if tipo == "prueba":
        st.session_state.pedido_prueba_pendiente_ui = f"clase {n}"
    elif tipo == "repasar":
        st.session_state.prompt_pendiente_ui = f"Quiero repasar la clase {n} ({nombre}). Ayúdame a estudiarla paso a paso."
    else:
        st.session_state.prompt_pendiente_ui = f"Quiero trabajar un caso clínico aplicado a la clase {n} ({nombre})."


def _mostrar_atajos_apertura(tipo, cod_materia):
    """Los dos botones bajo el mensaje de apertura. Se ocultan mientras el selector está abierto."""
    if st.session_state.get("selector_alcance"):
        return
    ult = _ultima_clase(cod_materia)
    hay_unidades = bool(estructura_unidades(cargar_cronograma(cod_materia)))
    if not ult and not hay_unidades:
        return
    with st.container(key="apertura_botones"):
        if ult:
            st.button(
                f"📌 La última clase (C{ult[0]}: {ult[1]})", key=f"apertura_ultima_{tipo}",
                on_click=_apertura_responder, args=(tipo, "ultima", ult[0], ult[1]),
            )
        if hay_unidades:
            st.button(
                "🗂️ Elegir otra clase o unidad", key=f"apertura_otra_{tipo}",
                on_click=_apertura_responder, args=(tipo, "otra"),
            )


def _accion_saludo(tipo, asignatura, nombre_alumno=""):
    """Callback de los textos clicables del saludo (se ejecuta antes de redibujar la página)."""
    if tipo == "fechas":
        st.session_state.prompt_pendiente_ui = (
            f"¿Cuáles son las fechas de las evaluaciones y solemnes programadas para {asignatura}?"
        )
        st.session_state.selector_alcance = None
    else:  # repasar / prueba / caso: se abre el diálogo (ver _abrir_dialogo_apertura)
        _abrir_dialogo_apertura(tipo, nombre_alumno)


def _mostrar_saludo_interactivo(asignatura_sel, alumno_activo):
    intro, cola = _saludo_partes(asignatura_sel, alumno_activo)
    st.markdown(intro)
    with st.container(key="saludo_acciones"):
        for clave, texto in _TEXTO_ACCIONES_SALUDO:
            st.button(texto, key=f"saludo_{clave}", on_click=_accion_saludo, args=(clave, asignatura_sel, alumno_activo["nombre"]))
            if clave == "prueba":
                st.markdown(f'<div class="saludo-detalle">{_DETALLE_PRUEBA}</div>', unsafe_allow_html=True)
    st.markdown(cola)


# --- ESTADO DE SESIÓN ---
if "tracker" not in st.session_state:
    st.session_state.tracker = StudentTracker()

if "contexto_pdf_manual" not in st.session_state:
    st.session_state.contexto_pdf_manual = ""

# ids de materiales de apoyo actualmente abiertos en el reproductor flotante, y los que el
# estudiante cerró explícitamente (para no reabrirlos solos al redibujar el historial del chat).
if "materiales_flotantes" not in st.session_state:
    st.session_state.materiales_flotantes = []
if "materiales_cerrados" not in st.session_state:
    st.session_state.materiales_cerrados = set()

# --- CLAVE DE GEMINI: integrada (Secrets de Streamlit / variable de entorno), sin cuadro en pantalla ---
def _obtener_api_key():
    clave = os.environ.get("GEMINI_API_KEY", "")
    if not clave:
        try:
            clave = st.secrets.get("GEMINI_API_KEY", "")
        except Exception:
            clave = ""
    return clave

api_key = _obtener_api_key()

# --- BARRA LATERAL (SIDEBAR INSTITUCIONAL) ---
with st.sidebar:
    if ruta_cognimorph:
        st.markdown(
            f'<div class="logo-card"><img src="data:image/png;base64,{get_base64_image(ruta_cognimorph)}"></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="logo-card"><h2 style="color:#EA580C;margin:0">🧠 CogniMorph</h2></div>', unsafe_allow_html=True)

    with st.container(key="card_asignatura"):
        st.markdown('<div class="sidebar-card-title">📚 Mi asignatura</div>', unsafe_allow_html=True)
        asignatura_sel = st.selectbox(
            "Selecciona el curso:",
            [
                "MYF205 - Anatomía de Cabeza y Cuello",
                "MYF2069 - Fisiología General"
            ],
            label_visibility="collapsed",
        )
    cod_materia = "MYF205" if "MYF205" in asignatura_sel else "MYF2069"
    materiales_disponibles, aviso_materiales = cargar_materiales(cod_materia)

    # Panel de nivel, XP e insignias: se rellena AL FINAL del script (así muestra lo que se ganó en este mismo turno).
    panel_gamificacion = st.empty()

    # Avisos técnicos sobre el índice de materiales: solo para el profesor (agregando ?admin=1 a la URL).
    try:
        _es_admin = str(st.query_params.get("admin", "")).lower() in ("1", "true", "si", "sí")
    except Exception:
        _es_admin = False
    if _es_admin:
        _listos = [m for m in materiales_disponibles if m.get("existe")]
        if materiales_disponibles:
            st.caption(f"🎧 Materiales de apoyo listos: {len(_listos)} de {len(materiales_disponibles)} en el índice")
        if aviso_materiales:
            st.warning(f"⚠️ Materiales de apoyo: {aviso_materiales}")

    # SIMULADOR DE ESTUDIANTE EN BLACKBOARD
    with st.container(key="card_estudiante"):
        st.markdown('<div class="sidebar-card-title">👤 Estudiante (Blackboard SSO)</div>', unsafe_allow_html=True)
        alumnos_lista = cargar_estudiantes(cod_materia)
        # El riesgo y el promedio previo son información INTERNA: el estudiante no los ve. Solo el profesor,
        # abriendo la app con ?admin=1, ve el nivel de riesgo (la tarjeta cambia de color según el nivel).
        if _es_admin:
            opciones_alumnos = {f"{a['nombre']} ({a['carrera']} - Riesgo {a['riesgo']})": a for a in alumnos_lista}
        else:
            opciones_alumnos = {f"{a['nombre']} ({a['carrera']})": a for a in alumnos_lista}
        opcion_elegida = st.selectbox("Simular ingreso de estudiante:", list(opciones_alumnos.keys()))
        alumno_activo = opciones_alumnos[opcion_elegida]
        if _es_admin:
            _r = str(alumno_activo.get("riesgo") or "").upper()
            _clase_r = {"ALTO": "alto", "MEDIO": "medio", "BAJO": "bajo"}.get(_r, "")
            _icono_r = {"alto": "🔴", "medio": "🟡", "bajo": "🟢"}.get(_clase_r, "⚪")
            st.caption(f"🆔 ID: {alumno_activo['id']} | Promedio previo: **{alumno_activo['promedio_previo']}**")
            tema = alumno_activo.get("tema_debil")
            st.markdown(
                f'<div class="riesgo-marca {_clase_r}">{_icono_r} <b>Riesgo {html.escape(_r or "sin dato")}</b> · uso interno'
                + (f'<br><b>🚨 Plan de reforzamiento activo:</b><br><span>{html.escape(str(tema))}</span>'
                   if tema and str(tema) != "Ninguno" and _r in ("ALTO", "MEDIO")
                   else '<br><span>Sin plan de reforzamiento</span>')
                + '</div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption(f"🆔 ID: {alumno_activo['id']}")
    st.session_state.alumno_id_activo = alumno_activo["id"]
    dibujar_panel_gamificacion(panel_gamificacion)  # dibujo inicial; se vuelve a dibujar al final del script
    dibujar_tarjeta_perfil_sidebar(alumno_activo["nombre"], asignatura_sel, materiales_disponibles)
    if _es_admin:
        dibujar_resumen_docente_perfiles()

    with st.container(key="card_guia"):
        st.markdown('<div class="sidebar-card-title">📄 Subir guía extra</div>', unsafe_allow_html=True)
        pdf = st.file_uploader("Cargar documento adicional:", type=["pdf"], label_visibility="collapsed")
        if pdf:
            reader = PdfReader(pdf)
            st.session_state.contexto_pdf_manual = "".join([page.extract_text() or "" for page in reader.pages])
            st.success("✅ Guía extra cargada")

    st.markdown(f'<div class="logo-udla-card">{udla_img_html}</div>', unsafe_allow_html=True)

# --- REPRODUCTOR FLOTANTE DE MATERIALES (audio/video que el estudiante pidió escuchar/ver) ---
# Va ACÁ, ANTES de procesar una consulta nueva (no al final del script): así, mientras el tutor
# está pensando la respuesta a una NUEVA pregunta (el spinner de más abajo puede tardar varios
# segundos), el reproductor de un material que ya estaba sonando de un turno anterior queda
# dibujado desde el principio de este rerun y no desaparece durante esa espera. Para que un
# material RECIÉN ofrecido en la respuesta que se está generando en este mismo rerun también
# aparezca de inmediato (sin esperar al próximo mensaje), más abajo se fuerza un st.rerun() apenas
# se detecta uno nuevo — ver el bloque "if texto_a_enviar".
mostrar_reproductor_flotante(materiales_disponibles)

# --- ENCABEZADO PRINCIPAL: ruta del curso (el logo de CogniMorph y el de UDLA van en la barra lateral) ---
mostrar_toasts_pendientes()

# Barra de Asignatura Activa
st.markdown(f"""
<div class="active-subject-badge">
    📍 <b>Asignatura activa:</b> {asignatura_sel} • <b>Estudiante:</b> {alumno_activo['nombre']} ({alumno_activo['carrera']})
</div>
""", unsafe_allow_html=True)

# Mi mapa de estudio: invitación (si aún no lo hace), cuestionario o resultado
dibujar_modulo_perfil(alumno_activo["nombre"], materiales_disponibles, asignatura_sel)

# Ruta del curso y Rutas de evaluaciones: menús desplegables (cerrados al entrar). El texto del botón es estable
# a propósito: si cambiara en cada visita, Streamlit olvidaría si el estudiante lo dejó abierto o cerrado.
_ruta_curso_html = ruta_clases_html(cod_materia)
if _ruta_curso_html:
    with st.container(key="menu_ruta_curso"):
        with st.expander("🧭 **Ruta del curso**  \n:gray[según el calendario · ✔ ya vista · ▶ esta semana]", expanded=False):
            st.markdown(_ruta_curso_html, unsafe_allow_html=True)
_ruta_eval_html = ruta_evaluaciones_html(cod_materia)
if _ruta_eval_html:
    with st.container(key="menu_ruta_eval"):
        with st.expander("📝 **Rutas de evaluaciones**  \n:gray[qué clases entran en cada una · en verde ✔ ya realizada · ▶ la próxima]", expanded=False):
            st.markdown(_ruta_eval_html, unsafe_allow_html=True)

# (La alerta temprana ya no se muestra en pantalla: el riesgo es información interna; ver la tarjeta de estudiante de la barra lateral con ?admin=1.)

prompt_sugerido = st.session_state.pop("prompt_pendiente_ui", None)
# control_pendiente reemplaza el viejo enfoque de "pedirle el control al tutor conversacional":
# cuando se llena, más abajo se llama directo a TutorCore.generar_control() (salida JSON forzada
# por schema) en vez de esperar a que el modelo decida solo escribir los bloques quiz/pareados —
# ver la nota junto a ControlGeneradoSchema en tutor_core.py sobre por qué se cambió de enfoque.
control_pendiente = None
pedido_prueba_banner = st.session_state.pop("pedido_prueba_pendiente_ui", None)  # p. ej. "clase 7" (atajo del diálogo de pruebas)

# (El banner "¿Te sientes list@ para ponerte a prueba?" y los botones rápidos se integraron al saludo de CogniMorph:
# ahora son textos clicables dentro del primer mensaje; ver _mostrar_saludo_interactivo.)

# Selector de alcance: se abre con "Elegir otra clase o unidad" del diálogo de apertura (o desde las recomendaciones
# del Mapa de estudio) y le da al estudiante la lista de unidades y clases del cronograma. Si el diálogo de apertura
# es lo último del chat, se dibuja justo debajo de él; si no, aquí arriba (ver _selector_alcance_ui).
def _selector_alcance_ui():
    """Dibuja el selector si está abierto. Devuelve (prompt_para_el_tutor | None, pedido_de_prueba | None)."""
    modo = st.session_state.get("selector_alcance")
    if modo not in ("repasar", "prueba", "caso"):
        return None, None
    unidades = estructura_unidades(cargar_cronograma(cod_materia))
    opciones = {}  # etiqueta -> ("unidad"|"clase", numero, nombre)
    for u in unidades:
        ns = [c["n"] for c in u["clases"]]
        etq = ", ".join(str(n) for n in ns[:-1]) + (" y " if len(ns) > 1 else "") + str(ns[-1]) if ns else ""
        opciones[f"📚 Toda la {u['etiqueta']} (clases {etq})"] = ("unidad", u["numero"], u["etiqueta"])
        for c in u["clases"]:
            opciones[f"     Clase {c['n']} · {c['nombre']}"] = ("clase", c["n"], c["nombre"])
    ph = st.empty()
    pregunta = {"repasar": "repasar?", "prueba": "hacer la prueba?", "caso": "trabajar el caso clínico?"}[modo]
    with ph.container(key="cognimorph_selector_alcance"):
        st.markdown("**¿De qué clase o unidad quieres " + pregunta + "**")
        eleccion = st.selectbox(
            "Elige una clase o unidad:", list(opciones.keys()), index=None,
            placeholder="Elige una clase o una unidad completa…", key="selector_alcance_valor",
            label_visibility="collapsed",
        ) if opciones else None
        c1, c2 = st.columns([1, 1])
        empezar = c1.button(
            "✅ Empezar", key="selector_alcance_empezar",
            disabled=(eleccion is None and bool(opciones)),
        )
        if c2.button("✖ Cancelar", key="selector_alcance_cancelar"):
            st.session_state.selector_alcance = None
            st.rerun()
    if not empezar:
        return None, None
    st.session_state.selector_alcance = None
    ph.empty()  # cierra el selector en este mismo turno (antes quedaba visible hasta el siguiente)
    if eleccion is None:  # cronograma sin unidades legibles: caminos simples
        if modo == "prueba":
            return None, ""
        if modo == "caso":
            return "Quiero trabajar un caso clínico. ¿Qué clase o unidad me recomiendas para partir?", None
        return "Quiero repasar. ¿Qué clase o unidad me recomiendas para partir?", None
    tipo, num, nombre = opciones[eleccion]
    if modo == "prueba":
        return None, f"{'unidad' if tipo == 'unidad' else 'clase'} {num}"
    if modo == "caso":
        if tipo == "clase":
            return f"Quiero trabajar un caso clínico aplicado a la clase {num} ({nombre}).", None
        return f"Quiero trabajar un caso clínico aplicado a la unidad {num}. Elige una de sus clases y parte por ahí.", None
    if tipo == "clase":
        return f"Quiero repasar la clase {num} ({nombre}). Ayúdame a estudiarla paso a paso.", None
    return f"Quiero repasar la unidad {num}. Ayúdame a estudiarla clase por clase, paso a paso.", None


def _dialogo_apertura_al_final():
    d = st.session_state.get("dialogo_apertura")
    return bool(d) and d.get("idx") == len(st.session_state.get("mensajes") or []) - 1


if not _dialogo_apertura_al_final():
    _p_sel, _b_sel = _selector_alcance_ui()
    if _p_sel is not None:
        prompt_sugerido = _p_sel
    if _b_sel is not None:
        pedido_prueba_banner = _b_sel

# Historial de Chat
# Se reinicia el saludo/chat cada vez que cambia la asignatura o el estudiante activo
# (antes solo se generaba una vez por sesión de navegador, por lo que el saludo de
# MYF205 se quedaba pegado aunque el usuario cambiara a MYF2069 en la barra lateral).
contexto_chat_actual = (cod_materia, alumno_activo["id"])
if st.session_state.get("contexto_chat_activo") != contexto_chat_actual:
    st.session_state.contexto_chat_activo = contexto_chat_actual
    st.session_state.dialogo_apertura = None
    st.session_state.mensajes = [
        {"role": "assistant", "content": generar_saludo(asignatura_sel, alumno_activo)}
    ]

for idx, m in enumerate(st.session_state.mensajes):
    avatar_actual = ruta_avatar if m["role"] == "assistant" else "👤"
    with st.chat_message(m["role"], avatar=avatar_actual):
        if m["role"] == "assistant" and idx == 0:
            _mostrar_saludo_interactivo(asignatura_sel, alumno_activo)
        elif m["role"] == "assistant":
            _es_apertura = (st.session_state.get("dialogo_apertura") or {}).get("idx") == idx
            if _es_apertura:
                st.markdown(m["content"])
            else:
                mostrar_respuesta_tutor(
                    m["content"], key_sufijo=f"hist_{idx}", permitir_descarga=True,
                    asignatura_sel=asignatura_sel, ruta_logo=ruta_udla, materiales_disponibles=materiales_disponibles,
                )
            if _es_apertura and idx == len(st.session_state.mensajes) - 1:
                _mostrar_atajos_apertura(st.session_state.dialogo_apertura["tipo"], cod_materia)
        else:
            st.markdown(m["content"])

# Si el diálogo de apertura es lo último del chat, el selector se dibuja aquí, justo debajo.
if _dialogo_apertura_al_final():
    _p_sel, _b_sel = _selector_alcance_ui()
    if _p_sel is not None:
        prompt_sugerido = _p_sel
    if _b_sel is not None:
        pedido_prueba_banner = _b_sel

# Entrada de consulta
# OJO: st.chat_input() se llama SIEMPRE, sin importar si prompt_sugerido ya trae algo — si esto
# fuera "prompt_sugerido or st.chat_input(...)", Python ni siquiera ejecutaría st.chat_input()
# cuando prompt_sugerido es verdadero (cortocircuito del "or"), y como ese widget solo se dibuja
# cuando el código lo llama, la barra de chat entera desaparecía justo al usar un botón de acceso
# rápido (que es lo que llena prompt_sugerido) — quedando el estudiante sin forma de seguir
# escribiendo. Por eso primero se guarda el resultado de chat_input en su propia variable, y
# recién ahí se decide la prioridad.
texto_chat_input = st.chat_input("Escribe tu duda, pide un quiz o consulta el cronograma...")
texto_a_enviar = prompt_sugerido or texto_chat_input

def _turno_fijo_del_tutor(texto_usuario, texto_tutor):
    """Agrega al chat un intercambio con texto fijo (sin llamar al modelo): lo que dijo el estudiante y la respuesta."""
    st.session_state.mensajes.append({"role": "user", "content": texto_usuario})
    with st.chat_message("user", avatar="👤"):
        st.markdown(texto_usuario)
    with st.chat_message("assistant", avatar=ruta_avatar):
        mostrar_respuesta_tutor(
            texto_tutor, key_sufijo=f"nueva_{len(st.session_state.mensajes)}",
            asignatura_sel=asignatura_sel, ruta_logo=ruta_udla, materiales_disponibles=materiales_disponibles,
            es_respuesta_nueva=True, permitir_descarga=False,
        )
    st.session_state.mensajes.append({"role": "assistant", "content": texto_tutor})


# --- PRUEBAS: ¿el tutor acaba de ofrecer una prueba y el estudiante responde con el alcance? ---
# (o pulsó el botón del banner). Se resuelve en código: clase -> 10 + 10, unidad -> 24 + 10.
_estado_alcance = st.session_state.get("esperando_alcance_control")  # None | {"eval": nombre_o_None}
if control_pendiente is None and pedido_prueba_banner is not None:
    accion_p, dato_p = _resolver_pedido_prueba(pedido_prueba_banner, cod_materia)
    if accion_p == "generar":
        control_pendiente = dato_p
        st.session_state.esperando_alcance_control = None
    else:
        _turno_fijo_del_tutor("Quiero hacer una prueba.", dato_p)
        st.session_state.esperando_alcance_control = {"eval": None}
elif control_pendiente is None and texto_a_enviar and _estado_alcance:
    accion_p, dato_p = _resolver_pedido_prueba(
        texto_a_enviar, cod_materia, solo_si_claro=True, evaluacion_sugerida=_estado_alcance.get("eval"),
    )
    if accion_p == "generar":
        control_pendiente = dato_p
        st.session_state.esperando_alcance_control = None
        texto_a_enviar = None
    elif accion_p == "preguntar":
        _turno_fijo_del_tutor(texto_a_enviar, dato_p)
        texto_a_enviar = None
    else:
        st.session_state.esperando_alcance_control = None  # escribió otra cosa: sigue el flujo normal

# Si el mensaje pregunta por el CONTENIDO de una evaluación puntual (ej. "¿qué contenidos entran en
# el CAT 1?"), la respuesta se busca directo en contenidos_evaluaciones.json en vez de pedírsela al
# tutor conversacional — ver la nota junto a _PATRON_PREGUNTA_CONTENIDO_EVALUACION más arriba sobre
# por qué (el modelo demostró "comerse" ítems de la lista al copiarla de memoria). Si no se encuentra
# ninguna evaluación mencionada, no se hace nada acá y el mensaje sigue su camino normal más abajo
# (el tutor conversacional igual tiene el mismo documento en su contexto, por si esta detección no
# capturó la forma exacta en que el estudiante lo preguntó).
if control_pendiente is None and texto_a_enviar and _PATRON_PREGUNTA_CONTENIDO_EVALUACION.search(texto_a_enviar):
    entrada_eval = _buscar_evaluacion_contenidos(cargar_contenidos_evaluaciones(cod_materia), texto_a_enviar)
    if entrada_eval is not None:
        ponderacion_eval = entrada_eval.get("ponderacion")
        respuesta_lookup = (
            "Según el documento oficial de contenidos por evaluación, los temas que entran en "
            f"**{entrada_eval['evaluacion']}**"
            + (f" (ponderación {ponderacion_eval})" if ponderacion_eval else "")
            + " son:\n\n"
            + "\n".join(f"- {c}" for c in entrada_eval.get("contenidos", []))
            + "\n\n¿Quieres que repasemos alguno de estos temas, o te armo una prueba de esto para practicar? "
            "(Si me dices que sí, la armo con estos contenidos.)"
        )
        st.session_state.esperando_alcance_control = {"eval": entrada_eval.get("evaluacion")}
        st.session_state.mensajes.append({"role": "user", "content": texto_a_enviar})
        with st.chat_message("user", avatar="👤"):
            st.markdown(texto_a_enviar)
        with st.chat_message("assistant", avatar=ruta_avatar):
            mostrar_respuesta_tutor(
                respuesta_lookup, key_sufijo=f"nueva_{len(st.session_state.mensajes)}",
                asignatura_sel=asignatura_sel, ruta_logo=ruta_udla, materiales_disponibles=materiales_disponibles,
                es_respuesta_nueva=True,
            )
        st.session_state.mensajes.append({"role": "assistant", "content": respuesta_lookup})
        registrar_consulta_gam()
        texto_a_enviar = None

# Si el estudiante escribió el pedido de control directo en el chat (en vez de usar el banner o los
# botones de arriba), lo detectamos ACÁ y lo convertimos en control_pendiente también, para que se
# procese por el mismo camino determinístico de más abajo en vez del tutor conversacional.
if (
    control_pendiente is None
    and texto_a_enviar
    and _es_pedido_de_prueba(texto_a_enviar)
):
    accion_p, dato_p = _resolver_pedido_prueba(texto_a_enviar, cod_materia)
    if accion_p == "generar":
        control_pendiente = dato_p
        st.session_state.esperando_alcance_control = None
    else:
        # Falta saber de qué clase o unidad: se pregunta (y se recuerda para entender la respuesta).
        _turno_fijo_del_tutor(texto_a_enviar, dato_p)
        st.session_state.esperando_alcance_control = {"eval": None}
    texto_a_enviar = None

if control_pendiente is not None:
    tema_control = (control_pendiente.get("tema") or "").strip()
    plan_control_actual = control_pendiente.get("plan")
    texto_usuario_mostrado = (
        f"Quiero hacer una prueba de {tema_control}"
        if tema_control
        else "Quiero hacer una prueba de todo lo visto hasta ahora."
    )
    historial_previo = list(st.session_state.mensajes)  # turnos ANTES de esta pregunta
    st.session_state.mensajes.append({"role": "user", "content": texto_usuario_mostrado})
    with st.chat_message("user", avatar="👤"):
        st.markdown(texto_usuario_mostrado)

    with st.chat_message("assistant", avatar=ruta_avatar):
        with st.spinner("CogniMorph armando tu prueba..."):
            tutor = TutorCore(api_key=api_key)
            # Con un plan (clase o unidad) se leen SOLO los PDF de esas clases, para no mezclar contenidos.
            contexto_material = cargar_textos_pdfs_materia(
                cod_materia,
                solo_clases=[c["n"] for c in plan_control_actual["clases"]] if plan_control_actual else None,
                tope_por_archivo=(
                    min(12000, max(3000, 48000 // len(plan_control_actual["clases"]))) if plan_control_actual else 4000
                ),
            )
            if st.session_state.contexto_pdf_manual:
                contexto_material += "\n" + st.session_state.contexto_pdf_manual

            datos_control, error_control = tutor.generar_control(
                tema=control_pendiente.get("tema"),
                n_preguntas=control_pendiente.get("n_preguntas", 8),
                n_pareados=control_pendiente.get("n_pareados", 8),
                historial_chat=historial_previo,
                contexto_material=contexto_material,
                cronograma=cargar_cronograma(cod_materia),
                contenidos_evaluaciones=cargar_contenidos_evaluaciones(cod_materia),
                plan=plan_control_actual,
            )
            if error_control:
                respuesta = error_control
            else:
                respuesta = _formatear_control_como_bloques(datos_control, tema=control_pendiente.get("tema"))

            mostrar_respuesta_tutor(
                respuesta, key_sufijo=f"nueva_{len(st.session_state.mensajes)}",
                asignatura_sel=asignatura_sel, ruta_logo=ruta_udla, materiales_disponibles=materiales_disponibles,
                es_respuesta_nueva=True,
            )
            st.session_state.mensajes.append({"role": "assistant", "content": respuesta})
            registrar_consulta_gam()
            if not error_control:
                st.session_state.tracker.registrar_quiz(nota="Completado")

elif texto_a_enviar:
    historial_previo = list(st.session_state.mensajes)  # turnos ANTES de esta pregunta
    st.session_state.mensajes.append({"role": "user", "content": texto_a_enviar})
    with st.chat_message("user", avatar="👤"):
        st.markdown(texto_a_enviar)

    with st.chat_message("assistant", avatar=ruta_avatar):
        with st.spinner("CogniMorph procesando análisis pedagógico..."):
            tutor = TutorCore(api_key=api_key)
            contexto_material = contexto_pdfs_para_consulta(cod_materia, texto_a_enviar, historial_previo)
            if st.session_state.contexto_pdf_manual:
                contexto_material += "\n" + st.session_state.contexto_pdf_manual

            # ids abiertos ANTES de procesar esta respuesta, para poder detectar si esta respuesta
            # abre algún material NUEVO (ver el st.rerun() más abajo).
            materiales_flotantes_antes = set(st.session_state.materiales_flotantes)

            respuesta = tutor.responder(
                historial_chat=historial_previo,
                pregunta_usuario=texto_a_enviar,
                contexto_material=contexto_material,
                cronograma=cargar_cronograma(cod_materia),
                estudiante_info=alumno_activo,
                materiales_disponibles=materiales_disponibles,
                contenidos_evaluaciones=cargar_contenidos_evaluaciones(cod_materia),
                perfil_estudio=(PF.resumen_para_tutor(_perfil_guardado()) if PF is not None else ""),
            )
            # Si el tutor ofreció una prueba (marca interna), se oculta la marca y se recuerda para entender
            # la próxima respuesta del estudiante (ver _resolver_pedido_prueba).
            respuesta, ofrecio_prueba = _separar_marca_oferta_prueba(respuesta)
            if ofrecio_prueba:
                st.session_state.esperando_alcance_control = {"eval": None}
            mostrar_respuesta_tutor(
                respuesta, key_sufijo=f"nueva_{len(st.session_state.mensajes)}",
                asignatura_sel=asignatura_sel, ruta_logo=ruta_udla, materiales_disponibles=materiales_disponibles,
                es_respuesta_nueva=True,
            )
            st.session_state.mensajes.append({"role": "assistant", "content": respuesta})
            registrar_consulta_gam()
            if "quiz" in texto_a_enviar.lower():
                st.session_state.tracker.registrar_quiz(nota="Completado")

    # El reproductor flotante se dibuja ARRIBA, antes de esta sección (ver comentario junto a su
    # llamada, después de la barra lateral) — así no desaparece mientras el spinner de arriba está
    # pensando. Pero eso significa que, en ESTE MISMO rerun, ya pasó de largo antes de que
    # existiera el material que la respuesta recién ofreció. Si esta respuesta abrió un material
    # que no estaba abierto antes, forzamos un rerun inmediato (no vuelve a llamar al modelo, solo
    # redibuja la app con el estado ya actualizado) para que el reproductor lo muestre ya, sin
    # esperar a que el estudiante mande otro mensaje.
    if set(st.session_state.materiales_flotantes) - materiales_flotantes_antes:
        st.rerun()

# --- PANEL DE NIVEL/INSIGNIAS (al final, para reflejar lo ganado en este mismo turno) ---
dibujar_panel_gamificacion(panel_gamificacion)
mostrar_toasts_pendientes()

# --- PIE DE PÁGINA INSTITUCIONAL ---
st.markdown("""
<div class="udla-footer">
    <span>Departamento de Morfología y Función</span>
    <span>Facultad de Salud y Ciencias Sociales</span>
</div>
""", unsafe_allow_html=True)