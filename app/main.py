"""
MubIAgent v4 — Frontend Streamlit · Tema Claro
Layout: Panel RAG (izquierda) + Panel Herramientas (derecha)
"""

import streamlit as st
import re
import pandas as pd
import os
import sys

# =============================
# IMPORTS DEL SISTEMA
# =============================

# DESPUÉS — rutas correctas según estructura real del proyecto
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.agent import ask_agent_stream, check_vectorstore
from utils.auth import login
from utils.feedback import save_feedback
from utils.learning import learn_from_correction
from tools.cotizador.quote_engine import QuoteEngine
from tools.cotizador.pdf_generator import PDFGenerator
from tools.cotizador.incoterms import INCOTERMS
from catalog.product_db import ProductDB

# =============================
# CONFIGURACIÓN DE PÁGINA
# =============================

st.set_page_config(
    page_title="MubIAgent v4",
    page_icon="assets/mubia_agent.png",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =============================
# CONSTANTES DE DISEÑO
# =============================

GREEN          = "#5a9e2f"
GREEN_LIGHT    = "#eef6e8"
GREEN_MID      = "#d4edba"
GREEN_BORDER   = "#b8dfa0"
GREEN_HOVER    = "#4d8a27"

GRAY_BG        = "#f7f8fa"
GRAY_PANEL     = "#ffffff"
GRAY_CARD      = "#f2f4f7"
GRAY_BORDER    = "#e3e7ef"
GRAY_MUTED     = "#8a93a8"
GRAY_SUBTLE    = "#f0f2f5"

TEXT_PRIMARY   = "#1a1f2e"
TEXT_SECONDARY = "#4a5270"

AMBER          = "#d97706"
AMBER_LIGHT    = "#fef3c7"
AMBER_BORDER   = "#fbbf24"

BLUE           = "#2563eb"
BLUE_LIGHT     = "#eff6ff"
BLUE_BORDER    = "#93c5fd"

PURPLE         = "#7c3aed"
PURPLE_LIGHT   = "#f5f3ff"
PURPLE_BORDER  = "#c4b5fd"

CORAL          = "#dc4a20"
CORAL_LIGHT    = "#fff1ee"
CORAL_BORDER   = "#fca28a"

# =============================
# DEFINICIÓN DE HERRAMIENTAS
# =============================

TOOLS = [
    {
        "id": "cotizador",
        "name": "Cotizador",
        "category": "comercial",
        "cat_label": "Comercial",
        "status": "available",
        "status_label": "Disponible",
        "desc": "Genera cotizaciones con precios actualizados, márgenes e incoterms.",
        "emoji": "📄",
        "color": GREEN,
        "bg": GREEN_LIGHT,
        "border": GREEN_BORDER,
    },
    {
        "id": "comparador",
        "name": "Comparador de precios",
        "category": "compras",
        "cat_label": "Compras",
        "status": "soon",
        "status_label": "Próximamente",
        "desc": "Compara precios entre proveedores con análisis de variación histórica.",
        "emoji": "📊",
        "color": AMBER,
        "bg": AMBER_LIGHT,
        "border": AMBER_BORDER,
    },
    {
        "id": "busqueda",
        "name": "Búsqueda en documentos",
        "category": "logistica",
        "cat_label": "Logística",
        "status": "available",
        "status_label": "Disponible",
        "desc": "Busca en planos, fichas técnicas y manuales usando lenguaje natural.",
        "emoji": "🔍",
        "color": GREEN,
        "bg": GREEN_LIGHT,
        "border": GREEN_BORDER,
    },
    {
        "id": "proveedores",
        "name": "Análisis de proveedores",
        "category": "compras",
        "cat_label": "Compras",
        "status": "soon",
        "status_label": "Próximamente",
        "desc": "Evalúa proveedores por precio, tiempo de entrega y confiabilidad.",
        "emoji": "🤝",
        "color": AMBER,
        "bg": AMBER_LIGHT,
        "border": AMBER_BORDER,
    },
    {
        "id": "dashboard",
        "name": "Dashboard comercial",
        "category": "comercial",
        "cat_label": "Comercial",
        "status": "beta",
        "status_label": "Beta",
        "desc": "KPIs de ventas, pipeline de oportunidades y seguimiento de cotizaciones.",
        "emoji": "📈",
        "color": BLUE,
        "bg": BLUE_LIGHT,
        "border": BLUE_BORDER,
    },
    {
        "id": "catalogo",
        "name": "Catálogo técnico",
        "category": "ingenieria",
        "cat_label": "Ingeniería",
        "status": "soon",
        "status_label": "Próximamente",
        "desc": "Explora materiales con especificaciones técnicas, normas y equivalencias.",
        "emoji": "📦",
        "color": PURPLE,
        "bg": PURPLE_LIGHT,
        "border": PURPLE_BORDER,
    },
    {
        "id": "ordenes",
        "name": "Gestión de órdenes",
        "category": "operaciones",
        "cat_label": "Operaciones",
        "status": "soon",
        "status_label": "Próximamente",
        "desc": "Seguimiento de órdenes de compra, entrega y conciliación con facturas.",
        "emoji": "✅",
        "color": CORAL,
        "bg": CORAL_LIGHT,
        "border": CORAL_BORDER,
    },
    {
        "id": "solicitudes",
        "name": "Solicitud de compras",
        "category": "compras",
        "cat_label": "Compras",
        "status": "soon",
        "status_label": "Próximamente",
        "desc": "Crea y gestiona solicitudes con flujo de aprobación y trazabilidad.",
        "emoji": "🛒",
        "color": AMBER,
        "bg": AMBER_LIGHT,
        "border": AMBER_BORDER,
    },
]

CATEGORY_COLORS = {
    "comercial":  {"text": GREEN,  "bg": GREEN_LIGHT,  "border": GREEN_BORDER},
    "compras":    {"text": AMBER,  "bg": AMBER_LIGHT,  "border": AMBER_BORDER},
    "ingenieria": {"text": PURPLE, "bg": PURPLE_LIGHT, "border": PURPLE_BORDER},
    "operaciones":{"text": CORAL,  "bg": CORAL_LIGHT,  "border": CORAL_BORDER},
    "logistica":  {"text": BLUE,   "bg": BLUE_LIGHT,   "border": BLUE_BORDER},
}

CATEGORY_COUNTS = {
    "todos": len(TOOLS),
    **{
        cat: sum(1 for t in TOOLS if t["category"] == cat)
        for cat in ["comercial", "compras", "ingenieria", "operaciones", "logistica"]
    },
}

# =============================
# VERIFICAR VECTORSTORE
# =============================

if "vectorstore_ready" not in st.session_state:
    st.session_state.vectorstore_ready = check_vectorstore()

if not st.session_state.vectorstore_ready:
    st.error(
        "⚠️ El índice vectorial no está listo. "
        "Ejecuta en la terminal: `python scripts/build_index.py`"
    )
    st.stop()

# =============================
# INICIALIZAR OBJETOS
# =============================

quote_engine = QuoteEngine()
db           = ProductDB()

agent_avatar = "assets/logo_mubiagent.png" 
logo         = "assets/logo_mubiagent.png"
logo_usuario = "assets/logo_usuario3.png"
# =============================
# SESSION STATE
# =============================

defaults = {
    "admin":              False,
    "product_memory":     None,
    "messages":           [],
    "last_question":      None,
    "last_answer":        None,
    "active_tool":        None,
    "tool_filter":        "todos",
    "products":           pd.DataFrame({"codigo": [""], "cantidad": [1]}),
    "show_cotizador":     False,
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# =============================
# CSS GLOBAL — TEMA CLARO
# =============================

st.markdown(f"""
<style>

/* ── Reset global ── */
*, *::before, *::after {{ box-sizing: border-box; }}

/* ── Fondo de página ── */
.stApp {{
    background: {GRAY_BG};
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}}

/* ── Ocultar elementos default de Streamlit ── */
#MainMenu, footer, header {{ visibility: hidden; }}
.block-container {{
    padding: 0 !important;
    max-width: 100% !important;
}}
section[data-testid="stSidebar"] {{
    background: {GRAY_PANEL};
    border-right: 1px solid {GRAY_BORDER};
}}

/* ── TOP BAR ── */
.topbar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 24px;
    height: 56px;
    background: {GRAY_PANEL};
    border-bottom: 1px solid {GRAY_BORDER};
    position: sticky;
    top: 0;
    z-index: 100;
}}
.topbar-left {{ display: flex; align-items: center; gap: 10px; }}
.logo-mark {{
    width: 34px; height: 34px;
    border-radius: 9px;
    background: linear-gradient(135deg, {GREEN}, #8bc34a);
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
}}
.logo-name {{
    font-weight: 700;
    font-size: 16px;
    color: {TEXT_PRIMARY};
    letter-spacing: -0.4px;
}}
.logo-name span {{ color: {GREEN}; }}
.logo-version {{
    font-family: 'SF Mono', 'Fira Code', monospace;
    font-size: 10px;
    color: {GREEN};
    background: {GREEN_LIGHT};
    border: 1px solid {GREEN_BORDER};
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
}}
.topbar-center {{ display: flex; gap: 2px; }}
.nav-pill {{
    padding: 6px 16px;
    border-radius: 20px;
    font-size: 12.5px;
    font-weight: 500;
    color: {TEXT_SECONDARY};
    cursor: pointer;
    border: none;
    background: transparent;
    transition: all 0.15s;
    text-decoration: none;
}}
.nav-pill:hover {{ background: {GRAY_SUBTLE}; color: {TEXT_PRIMARY}; }}
.nav-pill.active {{
    background: {GREEN_LIGHT};
    color: {GREEN};
    border: 1px solid {GREEN_BORDER};
}}
.topbar-right {{ display: flex; align-items: center; gap: 10px; }}
.status-badge {{
    display: flex; align-items: center; gap: 6px;
    font-size: 11.5px; color: {TEXT_SECONDARY};
    padding: 5px 12px;
    border: 1px solid {GRAY_BORDER};
    border-radius: 20px;
    background: {GRAY_PANEL};
}}
.status-dot {{
    width: 7px; height: 7px;
    border-radius: 50%;
    background: {GREEN};
    box-shadow: 0 0 6px {GREEN}88;
}}
.avatar {{
    width: 32px; height: 32px;
    border-radius: 50%;
    background: linear-gradient(135deg, {GREEN}, #8bc34a);
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; color: white;
    cursor: pointer;
}}

/* ── LAYOUT PRINCIPAL ── */
.main-layout {{
    display: flex;
    height: calc(100vh - 56px);
    overflow: hidden;
}}

/* ── PANEL IZQUIERDO — CHAT/RAG ── */
.chat-panel {{
    width: 400px;
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    background: {GRAY_PANEL};
    border-right: 1px solid {GRAY_BORDER};
    height: 100%;
    overflow: hidden;
}}
.chat-panel-header {{
    padding: 16px 18px 12px;
    border-bottom: 1px solid {GRAY_BORDER};
    background: {GRAY_PANEL};
    flex-shrink: 0;
}}
.chat-header-row {{
    display: flex; align-items: center;
    justify-content: space-between; margin-bottom: 4px;
}}
.chat-title {{
    font-weight: 700; font-size: 14px;
    color: {TEXT_PRIMARY}; letter-spacing: -0.3px;
}}
.model-tag {{
    font-family: 'SF Mono', 'Fira Code', monospace;
    font-size: 10px; color: {PURPLE};
    background: {PURPLE_LIGHT};
    border: 1px solid {PURPLE_BORDER};
    padding: 2px 8px; border-radius: 4px;
    font-weight: 600;
}}
.chat-subtitle {{
    font-size: 11.5px; color: {GRAY_MUTED};
}}

/* ── MENSAJES ── */
.chat-messages {{
    flex: 1; overflow-y: auto;
    padding: 14px 18px;
    display: flex; flex-direction: column; gap: 10px;
}}
.msg {{
    max-width: 88%;
    padding: 10px 14px;
    border-radius: 12px;
    font-size: 13.5px;
    line-height: 1.65;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', sans-serif;
    letter-spacing: -0.1px;
}}
.msg-user {{
    background: {GREEN_LIGHT};
    border: 1px solid {GREEN_BORDER};
    color: {TEXT_PRIMARY} !important;
    align-self: flex-end;
    border-bottom-right-radius: 3px;
}}
.msg-ai {{
    background: {GRAY_SUBTLE};
    border: 1px solid {GRAY_BORDER};
    color: {TEXT_PRIMARY} !important;
    align-self: flex-start;
    border-bottom-left-radius: 3px;
}}
.msg-ai b, .msg-ai strong {{ color: {GREEN}; font-weight: 600; }}
.msg-time {{
    font-size: 10px; color: {GRAY_MUTED};
    margin-top: 4px; text-align: right;
}}

/* ── CHIPS HERRAMIENTAS ACTIVAS ── */
.active-tools-bar {{
    padding: 8px 14px;
    border-top: 1px solid {GRAY_BORDER};
    display: flex; gap: 6px; align-items: center;
    flex-wrap: wrap; flex-shrink: 0;
    background: {GRAY_PANEL};
}}
.tool-chip {{
    display: flex; align-items: center; gap: 5px;
    font-size: 10.5px;
    padding: 3px 10px;
    border-radius: 20px;
    border: 1px solid {GRAY_BORDER};
    color: {TEXT_SECONDARY};
    background: {GRAY_SUBTLE};
}}
.chip-dot {{ width: 5px; height: 5px; border-radius: 50%; }}

/* ── CONTEXTO TAGS ── */
.context-bar {{
    display: flex; gap: 6px;
    margin-bottom: 8px; flex-wrap: wrap;
}}
.ctx-tag {{
    font-size: 11px; padding: 3px 10px;
    border-radius: 20px;
    border: 1px solid {GRAY_BORDER};
    color: {TEXT_SECONDARY};
    background: {GRAY_SUBTLE};
    cursor: pointer; transition: all 0.15s;
    display: inline-block;
}}
.ctx-tag.active {{
    border-color: {GREEN_BORDER};
    color: {GREEN};
    background: {GREEN_LIGHT};
}}

/* ── PANEL DERECHO — HERRAMIENTAS ── */
.tools-panel {{
    flex: 1; display: flex;
    flex-direction: column;
    background: {GRAY_BG};
    overflow: hidden;
}}
.tools-header {{
    padding: 16px 22px 0;
    background: {GRAY_BG};
    flex-shrink: 0;
}}
.tools-header-row {{
    display: flex; align-items: center;
    justify-content: space-between; margin-bottom: 14px;
}}
.tools-title {{
    font-weight: 700; font-size: 16px;
    color: {TEXT_PRIMARY}; letter-spacing: -0.4px;
}}
.tools-count {{
    font-family: 'SF Mono', 'Fira Code', monospace;
    font-size: 11px; color: {GRAY_MUTED};
}}

/* ── FILTROS ── */
.filter-bar {{ display: flex; gap: 6px; flex-wrap: wrap; padding-bottom: 14px; }}
.filter-btn {{
    padding: 5px 14px; border-radius: 20px;
    font-size: 12px; font-weight: 500;
    border: 1px solid {GRAY_BORDER};
    background: {GRAY_PANEL};
    color: {TEXT_SECONDARY};
    cursor: pointer; transition: all 0.15s;
    display: inline-flex; align-items: center; gap: 5px;
}}
.filter-btn:hover {{
    border-color: #c8cfe0; color: {TEXT_PRIMARY};
}}
.filter-btn.active {{
    background: {GREEN_LIGHT};
    border-color: {GREEN_BORDER};
    color: {GREEN};
}}
.filter-count {{
    font-size: 10px;
    background: rgba(0,0,0,0.07);
    padding: 1px 6px; border-radius: 8px;
    font-family: 'SF Mono', 'Fira Code', monospace;
}}
.filter-btn.active .filter-count {{
    background: {GREEN_MID};
    color: {GREEN};
}}

/* ── GRID DE HERRAMIENTAS ── */
.tools-grid-wrap {{
    flex: 1; overflow-y: auto;
    padding: 4px 22px 22px;
}}
.section-label {{
    font-size: 10.5px; color: {GRAY_MUTED};
    font-family: 'SF Mono', 'Fira Code', monospace;
    letter-spacing: 0.8px; text-transform: uppercase;
    margin: 4px 0 10px;
    display: flex; align-items: center; gap: 8px;
}}
.section-label::after {{
    content: ''; flex: 1; height: 1px;
    background: {GRAY_BORDER};
}}
.tools-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
    gap: 12px;
    margin-bottom: 8px;
}}

/* ── TOOL CARD ── */
.tool-card {{
    background: {GRAY_PANEL};
    border: 1px solid {GRAY_BORDER};
    border-radius: 14px;
    padding: 16px;
    cursor: pointer;
    transition: all 0.18s;
    display: flex; flex-direction: column; gap: 10px;
    position: relative;
}}
.tool-card:hover {{
    border-color: #c8cfe0;
    box-shadow: 0 4px 12px rgba(0,0,0,0.06);
    transform: translateY(-1px);
}}
.tool-card.available:hover {{
    border-color: {GREEN_BORDER};
    box-shadow: 0 4px 16px {GREEN}22;
}}
.tool-card.soon {{ opacity: 0.72; }}
.tool-card.soon:hover {{ opacity: 0.88; }}
.tool-card-top {{
    display: flex; align-items: flex-start;
    justify-content: space-between; gap: 8px;
}}
.tool-icon {{
    width: 38px; height: 38px;
    border-radius: 10px;
    display: flex; align-items: center;
    justify-content: center;
    font-size: 18px; flex-shrink: 0;
}}
.tool-status-badge {{
    font-size: 9.5px; font-weight: 600;
    padding: 3px 9px; border-radius: 20px;
    white-space: nowrap;
    font-family: 'SF Mono', 'Fira Code', monospace;
    letter-spacing: 0.2px;
}}
.s-available {{
    background: {GREEN_LIGHT}; color: {GREEN};
    border: 1px solid {GREEN_BORDER};
}}
.s-soon {{
    background: {GRAY_SUBTLE}; color: {GRAY_MUTED};
    border: 1px solid {GRAY_BORDER};
}}
.s-beta {{
    background: {AMBER_LIGHT}; color: {AMBER};
    border: 1px solid {AMBER_BORDER};
}}
.tool-name {{
    font-weight: 700; font-size: 13.5px;
    color: {TEXT_PRIMARY}; letter-spacing: -0.2px;
    line-height: 1.3;
}}
.tool-desc {{
    font-size: 11.5px; color: {TEXT_SECONDARY};
    line-height: 1.55; margin-top: 3px;
}}
.tool-footer {{
    display: flex; align-items: center;
    justify-content: space-between; margin-top: 2px;
}}
.cat-badge {{
    font-size: 10.5px; font-weight: 600;
    padding: 3px 10px; border-radius: 20px;
}}
.tool-arrow {{
    width: 26px; height: 26px;
    border-radius: 7px;
    border: 1px solid {GRAY_BORDER};
    display: flex; align-items: center;
    justify-content: center;
    font-size: 12px; color: {GRAY_MUTED};
    transition: all 0.15s;
}}
.tool-card.available:hover .tool-arrow {{
    background: {GREEN_LIGHT};
    border-color: {GREEN_BORDER};
    color: {GREEN};
}}

/* ── STREAMLIT OVERRIDES ── */
div[data-testid="stChatMessage"] {{
    background: transparent !important;
    padding: 4px 18px !important;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', sans-serif !important;
}}
div[data-testid="stChatMessage"] p {{
    color: {TEXT_PRIMARY} !important;
    font-size: 13.5px !important;
    line-height: 1.65 !important;
    letter-spacing: -0.1px !important;
}}
div[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p {{
    color: {TEXT_PRIMARY} !important;
}}

/* Tipografía del chat */
div[data-testid="stChatMessage"] p {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    font-size: 14px !important;
    line-height: 1.65 !important;
    color: {TEXT_PRIMARY} !important;
    letter-spacing: -0.1px !important;
}}

/* Listas dentro del chat */
div[data-testid="stChatMessage"] ul,
div[data-testid="stChatMessage"] ol {{
    color: {TEXT_PRIMARY} !important;
    padding-left: 20px !important;
}}
div[data-testid="stChatMessage"] li {{
    color: {TEXT_PRIMARY} !important;
    font-size: 14px !important;
    line-height: 1.65 !important;
    margin-bottom: 4px !important;
}}
/* Texto en negrita y cursiva dentro del chat */
div[data-testid="stChatMessage"] strong {{
    color: {TEXT_PRIMARY} !important;
    font-weight: 600 !important;
}}
div[data-testid="stChatMessage"] em {{
    color: {TEXT_SECONDARY} !important;
}}
/* Código inline dentro del chat */
div[data-testid="stChatMessage"] code {{
    color: {GREEN} !important;
    background: {GREEN_LIGHT} !important;
    padding: 1px 5px !important;
    border-radius: 4px !important;
    font-size: 12.5px !important;
}}
/* Encabezados dentro del chat */
div[data-testid="stChatMessage"] h1,
div[data-testid="stChatMessage"] h2,
div[data-testid="stChatMessage"] h3 {{
    color: {TEXT_PRIMARY} !important;
    font-weight: 600 !important;
    margin: 8px 0 4px !important;
}}
/* Catchall para cualquier span o div interno */
div[data-testid="stChatMessage"] span,
div[data-testid="stChatMessage"] div {{
    color: {TEXT_PRIMARY} !important;
}}

div[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}}
/* Avatar labels */
div[data-testid="stChatMessage"] img {{
    border-radius: 50% !important;
}}
/* Burbuja del usuario */
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
    background: {GREEN_LIGHT} !important;
    border: 1px solid {GREEN_BORDER} !important;
    border-radius: 14px !important;
    padding: 10px 14px !important;
}}
/* Burbuja del asistente */
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {{
    background: {GRAY_SUBTLE} !important;
    border: 1px solid {GRAY_BORDER} !important;
    border-radius: 14px !important;
    padding: 10px 14px !important;
}}

/* Chat input pegado al fondo */
div[data-testid="stChatInput"] {{
    position: sticky !important;
    bottom: 0 !important;
    background: {GRAY_PANEL} !important;
    padding: 10px 0 4px !important;
    border-top: 1px solid {GRAY_BORDER} !important;
    z-index: 10 !important;
}}
.stChatInput textarea {{
    background: {GRAY_PANEL} !important;
    color: {TEXT_PRIMARY} !important;
    border: 1.5px solid {GRAY_BORDER} !important;
    border-radius: 12px !important;
    font-size: 13.5px !important;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    caret-color: {TEXT_PRIMARY} !important;
}}
.stChatInput textarea::placeholder {{
    color: {GRAY_MUTED} !important;
    opacity: 1 !important;
}}
div[data-testid="stChatInput"] {{
    padding-left: 12px !important;
    padding-right: 12px !important;
    padding-bottom: 10px !important;
}}
.stChatInput textarea:focus {{
    border-color: {GREEN_BORDER} !important;
    box-shadow: 0 0 0 3px {GREEN_LIGHT} !important;
}}

/* ── Todos los labels de formularios ── */
label, .stTextInput label, .stSelectbox label,
.stSlider label, .stTextArea label,
div[data-testid="stWidgetLabel"] p,
div[data-testid="stWidgetLabel"] {{
    color: {TEXT_PRIMARY} !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}}

/* ── Inputs de texto ── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {{
    border-color: {GRAY_BORDER} !important;
    border-radius: 10px !important;
    background: {GRAY_PANEL} !important;
    color: {TEXT_PRIMARY} !important;
    font-size: 13px !important;
}}
.stTextInput > div > div > input::placeholder,
.stTextArea > div > div > textarea::placeholder {{
    color: {GRAY_MUTED} !important;
}}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {{
    border-color: {GREEN_BORDER} !important;
    box-shadow: 0 0 0 2px {GREEN_LIGHT} !important;
}}

/* ── Selectbox ── */
.stSelectbox > div > div {{
    border-color: {GRAY_BORDER} !important;
    border-radius: 10px !important;
    background: {GRAY_PANEL} !important;
    color: {TEXT_PRIMARY} !important;
}}
.stSelectbox span, .stSelectbox p {{
    color: {TEXT_PRIMARY} !important;
}}

/* ── Slider ── */
.stSlider > div {{ padding: 0 !important; }}
.stSlider .stMarkdown p {{ color: {TEXT_PRIMARY} !important; }}

/* ── Expander (Feedback) ── */
.stExpander {{
    background: {GRAY_PANEL} !important;
    border: 1px solid {GRAY_BORDER} !important;
    border-radius: 12px !important;
}}
.stExpander summary, .stExpander summary p,
.stExpander details summary span {{
    color: {TEXT_PRIMARY} !important;
    font-weight: 500 !important;
}}
.stExpander [data-testid="stExpanderDetails"] p,
.stExpander [data-testid="stExpanderDetails"] label {{
    color: {TEXT_PRIMARY} !important;
}}

/* ── Caption / small text ── */
.stCaption, .stCaption p {{ color: {GRAY_MUTED} !important; font-size: 11.5px !important; }}

/* ── Data editor ── */
.stDataFrame {{ border-radius: 10px !important; }}
.stDataEditor {{ border-radius: 10px !important; }}

/* ── Markdown dentro de columnas ── */
div[data-testid="stMarkdownContainer"] p {{
    color: {TEXT_PRIMARY} !important;
}}

/* ── Botones estándar (Abrir herramienta, Generar, etc.) ── */
.stButton > button {{
    background: {GREEN} !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    padding: 8px 18px !important;
    transition: all 0.15s !important;
}}
.stButton > button:hover {{
    background: {GREEN_HOVER} !important;
    box-shadow: 0 4px 12px {GREEN}44 !important;
}}

/* ── Botones de filtro — estilo píldora ── */
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div > div > div[data-testid="stButton"] > button {{
    background: {GRAY_PANEL} !important;
    color: {TEXT_SECONDARY} !important;
    border: 1px solid {GRAY_BORDER} !important;
    border-radius: 20px !important;
    font-size: 12px !important;
    font-weight: 500 !important;
    padding: 5px 16px !important;
    width: 100% !important;
    box-shadow: none !important;
    transition: all 0.15s !important;
}}
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div > div > div[data-testid="stButton"] > button:hover {{
    background: {GRAY_SUBTLE} !important;
    color: {TEXT_PRIMARY} !important;
    border-color: #c8cfe0 !important;
    box-shadow: none !important;
    transform: none !important;
}}

/* Filtro activo — aplica clase via session_state en Python */
button[data-filter-active="true"] {{
    background: {GREEN_LIGHT} !important;
    color: {GREEN} !important;
    border-color: {GREEN_BORDER} !important;
}}

/* ── Download button ── */
div[data-testid="stDownloadButton"] > button {{
    background: {GREEN_LIGHT} !important;
    color: {GREEN} !important;
    border: 1px solid {GREEN_BORDER} !important;
}}
div[data-testid="stDownloadButton"] > button:hover {{
    background: {GREEN_MID} !important;
}}
</style>
""", unsafe_allow_html=True)

# =============================
# TOPBAR HTML
# =============================

st.markdown(f"""
<div class="topbar">
  <div class="topbar-left">
    <div class="logo-mark">🌿</div>
    <span class="logo-name">Mub<span>IA</span>gent</span>
    <span class="logo-version">v4</span>
  </div>
  <div class="topbar-center">
    <span class="nav-pill active">Agente</span>
    <span class="nav-pill">Historial</span>
    <span class="nav-pill">Configuración</span>
    <span class="nav-pill">Reportes</span>
  </div>
  <div class="topbar-right">
    <div class="status-badge">
      <div class="status-dot"></div>
      Modelo activo
    </div>
    <div class="avatar">MB</div>
  </div>
</div>
""", unsafe_allow_html=True)

# =============================
# HELPERS: RENDERIZADO
# =============================

def render_message(role: str, content: str, time_str: str = ""):
    """Renderiza un mensaje del chat como HTML."""
    css_cls = "msg-user" if role == "user" else "msg-ai"
    time_html = f'<div class="msg-time">{time_str}</div>' if time_str else ""
    return f'<div class="msg {css_cls}">{content}{time_html}</div>'


def tool_card_html(tool: dict, active: bool = False) -> str:
    """Genera el HTML de una tarjeta de herramienta."""
    cat   = tool["category"]
    cc    = CATEGORY_COLORS.get(cat, {"text": GRAY_MUTED, "bg": GRAY_SUBTLE, "border": GRAY_BORDER})
    s_cls = {"available": "s-available", "beta": "s-beta", "soon": "s-soon"}.get(tool["status"], "s-soon")
    card_cls = "tool-card available" if tool["status"] != "soon" else "tool-card soon"
    active_border = f"border-color:{GREEN}; box-shadow:0 0 0 2px {GREEN_LIGHT};" if active else ""

    return f"""
    <div class="{card_cls}" style="{active_border}">
      <div class="tool-card-top">
        <div class="tool-icon" style="background:{tool['bg']};">{tool['emoji']}</div>
        <span class="tool-status-badge {s_cls}">{tool['status_label']}</span>
      </div>
      <div>
        <div class="tool-name">{tool['name']}</div>
        <div class="tool-desc">{tool['desc']}</div>
      </div>
      <div class="tool-footer">
        <span class="cat-badge" style="background:{cc['bg']};color:{cc['text']};border:1px solid {cc['border']};">
          {tool['cat_label']}
        </span>
        <div class="tool-arrow">↗</div>
      </div>
    </div>"""


def filter_bar_html(active_cat: str) -> str:
    """Genera el HTML del panel de filtros."""
    cats = [
        ("todos",       "Todos"),
        ("comercial",   "Comercial"),
        ("compras",     "Compras"),
        ("ingenieria",  "Ingeniería"),
        ("operaciones", "Operaciones"),
        ("logistica",   "Logística"),
    ]
    buttons = ""
    for cat_id, cat_label in cats:
        active_cls = "active" if cat_id == active_cat else ""
        count = CATEGORY_COUNTS.get(cat_id, 0)
        buttons += f"""
        <span class="filter-btn {active_cls}">{cat_label}
          <span class="filter-count">{count}</span>
        </span>"""
    return f'<div class="filter-bar">{buttons}</div>'


# =============================
# LAYOUT PRINCIPAL — DOS COLUMNAS
# =============================

left_col, right_col = st.columns([4, 6], gap="small")

# ══════════════════════════════
# COLUMNA IZQUIERDA — CHAT RAG
# ══════════════════════════════

with left_col:

    # ── Header del chat ──
    st.markdown(f"""
    <div class="chat-panel-header">
      <div class="chat-header-row">
        <span class="chat-title">💬 Conversación RAG</span>
        <span class="model-tag">rag · stream</span>
      </div>
      <div class="chat-subtitle">Consulta documentos, precios y catálogos de Mubi Medical</div>
    </div>
    """, unsafe_allow_html=True)

    # ── Chips de contexto activo (parte superior, encima de mensajes) ──
    st.markdown(f"""
    <div style="padding:7px 2px 10px;display:flex;gap:6px;align-items:center;flex-wrap:wrap;">
      <span style="font-size:10.5px;color:{GRAY_MUTED}">Contexto:</span>
      <span style="display:inline-flex;align-items:center;gap:5px;font-size:10.5px;
            padding:3px 10px;border-radius:20px;border:1px solid {GRAY_BORDER};
            color:{TEXT_SECONDARY};background:{GRAY_SUBTLE};">
        <span style="width:5px;height:5px;border-radius:50%;background:{GREEN};display:inline-block;"></span>
        Catálogo
      </span>
      <span style="display:inline-flex;align-items:center;gap:5px;font-size:10.5px;
            padding:3px 10px;border-radius:20px;border:1px solid {GRAY_BORDER};
            color:{TEXT_SECONDARY};background:{GRAY_SUBTLE};">
        <span style="width:5px;height:5px;border-radius:50%;background:{AMBER};display:inline-block;"></span>
        Proveedores
      </span>
    </div>
    """, unsafe_allow_html=True)

    # ── Contenedor scrollable para mensajes ──
    chat_container = st.container(height=500)
    with chat_container:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                with st.chat_message("user", avatar=logo_usuario):
                    st.markdown(msg["content"])
            else:
                with st.chat_message("assistant", avatar=agent_avatar):
                    st.markdown(msg["content"])

    # ── Input chat fijo al fondo ──
    question = st.chat_input("   Escribe tu consulta sobre los productos Mubi Medical.")

    # ── LOGIN en sidebar ──
    login()
    if st.session_state.admin:
        st.sidebar.success("🔑 Modo Administrador activo")
    else:
        st.sidebar.info("👤 Modo Usuario")

    # ── Panel Admin (sidebar) ──
    if st.session_state.admin:
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 🧠 Entrenar IA")
        question_admin       = st.sidebar.text_area("Pregunta del usuario")
        correct_answer_admin = st.sidebar.text_area("Respuesta correcta")
        product_code_admin   = st.sidebar.text_input("Código del producto")

        if st.sidebar.button("💾 Guardar conocimiento"):
            learn_from_correction(product_code_admin, question_admin, correct_answer_admin)
            st.sidebar.success("✅ Conocimiento añadido correctamente")

    # ── Procesar pregunta ──
    if question:
        pattern = r"\b\d{2}[A-Z]{2}\d{2}\b"
        match   = re.search(pattern, question.upper())
        if match:
            st.session_state.product_memory = match.group(0)

        # Agregar al historial y mostrar dentro del contenedor
        st.session_state.messages.append({"role": "user", "content": question})

        with chat_container:
            with st.chat_message("user", avatar=logo_usuario):
                st.markdown(question)

            if "cotizar" in question.lower():
                st.session_state.active_tool    = "cotizador"
                st.session_state.show_cotizador = True
                result = quote_engine.generate(question)
                if "error" in result:
                    response = result["error"]
                else:
                    items    = result["items"]
                    pdf_file = result["pdf"]
                    item     = items[0]
                    response = (
                        f"**Cotización generada** ✅\n\n"
                        f"**Producto:** {item['modelo']}\n"
                        f"**Cantidad:** {item['cantidad']}\n"
                        f"**Precio con descuento:** {item['precio_descuento']}\n"
                        f"**Total:** {item['total']}\n\n"
                        f"Descarga el PDF desde el panel de herramientas →"
                    )
                    st.download_button(
                        "📥 Descargar cotización PDF",
                        open(pdf_file, "rb"),
                        file_name=pdf_file,
                    )
                with st.chat_message("assistant", avatar=agent_avatar):
                    st.markdown(response)
            else:
                # Placeholder "pensando" dentro del historial
                with st.chat_message("assistant", avatar=agent_avatar):
                    thinking = st.empty()
                    thinking.markdown(
                        f"<span style='color:{GRAY_MUTED};font-style:italic;font-size:13px'>"
                        f"MubIAgent está pensando…</span>",
                        unsafe_allow_html=True,
                    )
                    response = "".join(
                        list(ask_agent_stream(question, st.session_state.product_memory))
                    )
                    thinking.markdown(response)

        st.session_state.messages.append({"role": "assistant", "content": response})
        st.session_state.last_question = question
        st.session_state.last_answer   = response
        st.rerun()

    # ── Feedback (si hay respuesta previa) ──
    if st.session_state.last_answer:
        st.markdown(f"""
        <div style="background:{GRAY_SUBTLE};border:1px solid {GRAY_BORDER};
             border-radius:10px;padding:10px 14px 8px;margin-top:4px;">
          <p style="font-size:18px;font-weight:600;color:{TEXT_SECONDARY};margin:0 0 8px;">
            \u00bfEsta respuesta fue \u00fatil?
          </p>
        </div>
        """, unsafe_allow_html=True)
        col_fb1, col_fb2 = st.columns(2)
        with col_fb1:
            if st.button("\U0001f44d S\u00ed, fue \u00fatil", key="fb_pos", use_container_width=True):
                save_feedback(
                    st.session_state.last_question,
                    st.session_state.last_answer,
                    "positive",
                )
                st.toast("\u00a1Gracias por tu feedback!", icon="\u2705")
        with col_fb2:
            if st.button("\U0001f44e Necesita mejora", key="fb_neg", use_container_width=True):
                st.session_state["show_correction"] = True

        if st.session_state.get("show_correction"):
            correction = st.text_area(
                "\u00bfCu\u00e1l ser\u00eda la respuesta correcta?",
                key="correction_input",
                placeholder="Escribe la correcci\u00f3n aqu\u00ed\u2026",
            )
            if correction and st.button("Guardar correcci\u00f3n", key="save_correction"):
                save_feedback(
                    st.session_state.last_question,
                    st.session_state.last_answer,
                    "negative",
                    correction,
                )
                st.session_state["show_correction"] = False
                st.toast("Gracias, usaremos esto para mejorar.", icon="\U0001f9e0")


# ══════════════════════════════
# COLUMNA DERECHA — HERRAMIENTAS
# ══════════════════════════════

with right_col:

    # ── Header del panel ──
    filtered = (
        TOOLS
        if st.session_state.tool_filter == "todos"
        else [t for t in TOOLS if t["category"] == st.session_state.tool_filter]
    )
    total_str = f"{len(filtered)} herramienta{'s' if len(filtered) != 1 else ''}"

    st.markdown(f"""
    <div style="display:flex;align-items:center;justify-content:space-between;
         padding:16px 0 10px;">
      <span style="font-weight:700;font-size:16px;color:{TEXT_PRIMARY};
            letter-spacing:-0.4px;">Herramientas</span>
      <span style="font-family:monospace;font-size:11px;color:{GRAY_MUTED};">
        {total_str}
      </span>
    </div>
    """, unsafe_allow_html=True)

    # ── Filtros funcionales con estilo píldora ──
    st.markdown(f"""
    <style>
    div[data-testid="stHorizontalBlock"] button {{
        background: transparent !important;
        color: {GRAY_MUTED} !important;
        border: 1px solid {GRAY_BORDER} !important;
        border-radius: 20px !important;
        font-size: 11px !important;
        font-weight: 400 !important;
        padding: 3px 10px !important;
        height: 28px !important;
        min-height: 28px !important;
        line-height: 1 !important;
        box-shadow: none !important;
        transition: all 0.15s !important;
        letter-spacing: 0 !important;
    }}
    div[data-testid="stHorizontalBlock"] button:hover {{
        background: rgba(0,0,0,0.05) !important;
        color: {TEXT_SECONDARY} !important;
        border-color: #c8cfe0 !important;
        box-shadow: none !important;
        transform: none !important;
    }}
    </style>
    """, unsafe_allow_html=True)

    filter_cats = [
        ("todos",       "Todos",        len(TOOLS)),
        ("comercial",   "Comercial",    CATEGORY_COUNTS["comercial"]),
        ("compras",     "Compras",      CATEGORY_COUNTS["compras"]),
        ("ingenieria",  "Ingeniería",   CATEGORY_COUNTS["ingenieria"]),
        ("operaciones", "Operaciones",  CATEGORY_COUNTS["operaciones"]),
        ("logistica",   "Logística",    CATEGORY_COUNTS["logistica"]),
    ]
    filter_cols = st.columns(len(filter_cats))
    for i, (cat_id, cat_label, cat_count) in enumerate(filter_cats):
        with filter_cols[i]:
            is_active = st.session_state.tool_filter == cat_id
            label_str = f"{cat_label} {cat_count}"
            # Activo: fondo gris claro via markdown debajo del botón
            if is_active:
                st.markdown(f"""
                <style>
                div[data-testid="stHorizontalBlock"] > div:nth-child({i+1}) button {{
                    background: {GRAY_CARD} !important;
                    color: {TEXT_PRIMARY} !important;
                    border-color: #d0d5e0 !important;
                    font-weight: 600 !important;
                }}
                </style>
                """, unsafe_allow_html=True)
            if st.button(label_str, key=f"filter_{cat_id}", use_container_width=True):
                st.session_state.tool_filter = cat_id
                st.rerun()

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)   

    # ── Grilla: herramientas disponibles ──
    available_tools = [t for t in filtered if t["status"] != "soon"]
    coming_tools    = [t for t in filtered if t["status"] == "soon"]

    if available_tools:
        st.markdown(
            '<div class="section-label" style="font-size:10.5px;color:#8a93a8;'
            'font-family:monospace;text-transform:uppercase;letter-spacing:.8px;'
            'display:flex;align-items:center;gap:8px;margin:0 0 8px">'
            'Disponibles</div>',
            unsafe_allow_html=True,
        )
        # Renderizar en columnas de 3
        cols_per_row = 3
        for row_start in range(0, len(available_tools), cols_per_row):
            row_tools = available_tools[row_start : row_start + cols_per_row]
            cols      = st.columns(len(row_tools))
            for col, tool in zip(cols, row_tools):
                with col:
                    is_active = st.session_state.active_tool == tool["id"]
                    cc = CATEGORY_COLORS.get(
                        tool["category"],
                        {"text": GRAY_MUTED, "bg": GRAY_SUBTLE, "border": GRAY_BORDER},
                    )
                    # Card visual
                    border_style = (
                        f"border: 2px solid {GREEN}; box-shadow: 0 0 0 3px {GREEN_LIGHT};"
                        if is_active else
                        f"border: 1px solid {GRAY_BORDER};"
                    )
                    st.markdown(f"""
                    <div style="
                        background:{GRAY_PANEL};
                        {border_style}
                        border-radius:14px;
                        padding:14px;
                        margin-bottom:4px;
                    ">
                      <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px">
                        <div style="font-size:22px;width:38px;height:38px;
                             background:{tool['bg']};border-radius:10px;
                             display:flex;align-items:center;justify-content:center;">
                          {tool['emoji']}
                        </div>
                        <span style="font-size:9.5px;font-weight:600;padding:3px 9px;
                              border-radius:20px;background:{GREEN_LIGHT};
                              color:{GREEN};border:1px solid {GREEN_BORDER};">
                          {tool['status_label']}
                        </span>
                      </div>
                      <div style="font-weight:700;font-size:13px;color:{TEXT_PRIMARY};
                           letter-spacing:-0.2px;margin-bottom:4px;">{tool['name']}</div>
                      <div style="font-size:11px;color:{TEXT_SECONDARY};
                           line-height:1.5;margin-bottom:10px;">{tool['desc']}</div>
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-size:10px;font-weight:600;padding:3px 9px;
                              border-radius:20px;background:{cc['bg']};
                              color:{cc['text']};border:1px solid {cc['border']};">
                          {tool['cat_label']}
                        </span>
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

                    # Botón de acción
                    if st.button(
                        f"Abrir {tool['name']}",
                        key=f"tool_open_{tool['id']}",
                        use_container_width=True,
                    ):
                        st.session_state.active_tool = tool["id"]
                        if tool["id"] == "cotizador":
                            st.session_state.show_cotizador = True
                        st.rerun()

    # ── Herramientas en desarrollo ──
    if coming_tools:
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        st.markdown(
            '<div style="font-size:10.5px;color:#8a93a8;font-family:monospace;'
            'text-transform:uppercase;letter-spacing:.8px;margin:0 0 8px">'
            'En desarrollo ·············</div>',
            unsafe_allow_html=True,
        )
        cols_per_row = 3
        for row_start in range(0, len(coming_tools), cols_per_row):
            row_tools = coming_tools[row_start : row_start + cols_per_row]
            cols      = st.columns(len(row_tools))
            for col, tool in zip(cols, row_tools):
                with col:
                    cc = CATEGORY_COLORS.get(
                        tool["category"],
                        {"text": GRAY_MUTED, "bg": GRAY_SUBTLE, "border": GRAY_BORDER},
                    )
                    st.markdown(f"""
                    <div style="
                        background:{GRAY_PANEL};
                        border:1px solid {GRAY_BORDER};
                        border-radius:14px;padding:14px;
                        margin-bottom:4px;opacity:0.7;
                    ">
                      <div style="display:flex;justify-content:space-between;
                           align-items:flex-start;margin-bottom:8px">
                        <div style="font-size:22px;width:38px;height:38px;
                             background:{tool['bg']};border-radius:10px;
                             display:flex;align-items:center;justify-content:center;">
                          {tool['emoji']}
                        </div>
                        <span style="font-size:9.5px;font-weight:600;padding:3px 9px;
                              border-radius:20px;background:{GRAY_SUBTLE};
                              color:{GRAY_MUTED};border:1px solid {GRAY_BORDER};">
                          {tool['status_label']}
                        </span>
                      </div>
                      <div style="font-weight:700;font-size:13px;color:{TEXT_PRIMARY};
                           letter-spacing:-0.2px;margin-bottom:4px;">{tool['name']}</div>
                      <div style="font-size:11px;color:{TEXT_SECONDARY};
                           line-height:1.5;margin-bottom:10px;">{tool['desc']}</div>
                      <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span style="font-size:10px;font-weight:600;padding:3px 9px;
                              border-radius:20px;background:{cc['bg']};
                              color:{cc['text']};border:1px solid {cc['border']};">
                          {tool['cat_label']}
                        </span>
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

    # ══════════════════════════════
    # PANEL ACTIVO: COTIZADOR
    # ══════════════════════════════

    if st.session_state.active_tool == "cotizador" and st.session_state.show_cotizador:
        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="
            background:{GRAY_PANEL};
            border:2px solid {GREEN_BORDER};
            border-radius:16px;
            padding:20px;
            box-shadow:0 4px 20px {GREEN}18;
        ">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px">
            <span style="font-size:22px">📄</span>
            <span style="font-weight:700;font-size:15px;color:{TEXT_PRIMARY}">Cotizador</span>
            <span style="font-size:10px;background:{GREEN_LIGHT};color:{GREEN};
                 border:1px solid {GREEN_BORDER};padding:2px 9px;border-radius:20px;
                 font-weight:600;font-family:monospace;">Disponible</span>
          </div>
          <div style="font-size:12px;color:{GRAY_MUTED};margin-bottom:16px">
            Genera cotizaciones con precios actualizados, márgenes e incoterms.
          </div>
        </div>
        """, unsafe_allow_html=True)

        # Formulario del cotizador
        with st.container():
            c1, c2 = st.columns(2, gap="medium")
            with c1:
                client   = st.text_input("Cliente")
                country  = st.selectbox("País de cotización", ["Colombia", "USA", "Mexico", "Jordan"])
                discount = st.slider("Descuento %", 0, 50, 10)
            with c2:
                company  = st.text_input("Empresa")
                incoterm = st.selectbox("Incoterm", list(INCOTERMS.keys()))
                if incoterm in INCOTERMS:
                    st.caption(INCOTERMS[incoterm]["description"])

            # Búsqueda de productos
            query = st.text_input("🔍 Buscar producto en catálogo")
            if query:
                results = db.search(query)
                if results:
                    for r in results:
                        r_col1, r_col2 = st.columns([5, 1])
                        with r_col1:
                            st.markdown(f"""
                            <div style="
                                padding:8px 12px;
                                background:{GRAY_SUBTLE};
                                border:1px solid {GRAY_BORDER};
                                border-radius:8px;
                                font-size:12.5px;color:{TEXT_PRIMARY};
                            ">
                              <b>{r['codigo']}</b> — {r['descripcion']}
                            </div>
                            """, unsafe_allow_html=True)
                        with r_col2:
                            if st.button("➕ Añadir", key=f"add_{r['codigo']}"):
                                new_row = pd.DataFrame({"codigo": [r["codigo"]], "cantidad": [1]})
                                st.session_state.products = pd.concat(
                                    [st.session_state.products, new_row], ignore_index=True
                                )
                                st.rerun()
                else:
                    st.caption("Sin resultados para esta búsqueda.")

            # Editor de productos
            st.markdown("**Productos en cotización:**")
            st.session_state.products = st.data_editor(
                st.session_state.products,
                num_rows="dynamic",
                key="products_editor",
                column_config={
                    "codigo":   st.column_config.TextColumn("Código producto"),
                    "cantidad": st.column_config.NumberColumn("Cantidad", min_value=1, step=1),
                },
                use_container_width=True,
            )

            # Botón de generar
            gen_col1, gen_col2 = st.columns([2, 1])
            with gen_col1:
                if st.button("🚀 Generar Cotización PDF", use_container_width=True):
                    pdf_generator = PDFGenerator()
                    items         = quote_engine.build(st.session_state.products, discount, country)
                    client_data   = {"name": client, "company": company}

                    normalized_items = []
                    for item in items:
                        norm = {k.strip().lower(): v for k, v in item.items()}
                        if "descripcion" not in norm:
                            norm["descripcion"] = "Sin descripción"
                        normalized_items.append(norm)

                    pdf_file = pdf_generator.generate(client_data, normalized_items, country, incoterm)

                    with open(pdf_file, "rb") as f:
                        st.download_button(
                            label="📥 Descargar Cotización",
                            data=f,
                            file_name="cotizacion_mubimedical.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
            with gen_col2:
                if st.button("✕ Cerrar", use_container_width=True):
                    st.session_state.active_tool    = None
                    st.session_state.show_cotizador = False
                    st.rerun()