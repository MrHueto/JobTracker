"""
JobTracker — Streamlit Application
Automatización de búsqueda de empleo con dashboard interactivo.
"""

import io
from datetime import datetime

import pandas as pd
import streamlit as st

from config import (
    AVAILABLE_SITES,
    DEFAULT_HOURS_OLD,
    DEFAULT_LOCATION,
    DEFAULT_MAX_RESULTS,
    DEFAULT_SITES,
    HOURS_OLD_OPTIONS,
    JOB_TYPE_LABELS,
    JOB_TYPES,
    JOB_STATUSES,
    LOCATIONS,
    STATUS_COLORS,
    STATUS_ICONS,
)
from database import JobTrackerDB
from scraper import run_full_scrape

# ─── Page Config ───────────────────────────────────────────────────
st.set_page_config(
    page_title="JobTracker — Tu Buscador de Empleo",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ────────────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Global ────────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* ── Header ────────────────────────────────────── */
    .main-header {
        background: linear-gradient(135deg, #6366F1 0%, #8B5CF6 50%, #A78BFA 100%);
        padding: 1.5rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 32px rgba(99, 102, 241, 0.3);
    }
    .main-header h1 {
        color: white;
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .main-header p {
        color: rgba(255,255,255,0.85);
        font-size: 1rem;
        margin: 0.25rem 0 0 0;
    }

    /* ── KPI Cards ─────────────────────────────────── */
    .kpi-card {
        background: linear-gradient(145deg, #1A1D2E, #1E2235);
        border: 1px solid rgba(99, 102, 241, 0.2);
        border-radius: 14px;
        padding: 1.25rem;
        text-align: center;
        transition: all 0.3s ease;
        box-shadow: 0 4px 16px rgba(0,0,0,0.2);
    }
    .kpi-card:hover {
        border-color: rgba(99, 102, 241, 0.5);
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(99, 102, 241, 0.15);
    }
    .kpi-value {
        font-size: 2.25rem;
        font-weight: 700;
        color: #E2E8F0;
        line-height: 1;
    }
    .kpi-label {
        font-size: 0.8rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 0.5rem;
    }
    .kpi-icon {
        font-size: 1.5rem;
        margin-bottom: 0.5rem;
    }

    /* ── Status Badges ─────────────────────────────── */
    .status-badge {
        display: inline-block;
        padding: 0.2rem 0.75rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .status-new       { background: rgba(99,102,241,0.2); color: #818CF8; }
    .status-saved      { background: rgba(245,158,11,0.2); color: #FBBF24; }
    .status-applied    { background: rgba(16,185,129,0.2); color: #34D399; }
    .status-discarded  { background: rgba(239,68,68,0.2);  color: #F87171; }

    /* ── Sidebar Styling ───────────────────────────── */
    .sidebar-section {
        background: rgba(99, 102, 241, 0.05);
        border: 1px solid rgba(99, 102, 241, 0.15);
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    .sidebar-section h3 {
        color: #A78BFA;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 0.75rem;
    }

    /* ── Company Tag ───────────────────────────────── */
    .company-tag {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        background: rgba(99, 102, 241, 0.1);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 8px;
        padding: 0.35rem 0.75rem;
        margin: 0.2rem;
        font-size: 0.85rem;
        color: #C7D2FE;
    }

    /* ── Misc ──────────────────────────────────────── */
    .scrape-log-item {
        background: #1A1D2E;
        border-left: 3px solid #6366F1;
        padding: 0.75rem 1rem;
        border-radius: 0 8px 8px 0;
        margin-bottom: 0.5rem;
        font-size: 0.85rem;
    }

    /* Hide default Streamlit header/footer for cleaner look */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* Dataframe styling */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)


# ─── Init DB ───────────────────────────────────────────────────────
@st.cache_resource
def get_db():
    return JobTrackerDB()

db = get_db()


def classify_modality(row) -> str:
    """Classify a job as Presencial, Híbrido, or Remoto based on DB fields and text analysis."""
    # 1. Check the is_remote flag from python-jobspy (most reliable)
    is_remote_flag = row.get("is_remote", 0)
    if is_remote_flag and is_remote_flag == 1:
        return "🌐 Remoto"

    # 2. Analyze text from title, description, and location
    title = str(row.get("title", "") or "").lower()
    description = str(row.get("description", "") or "").lower()
    location = str(row.get("location", "") or "").lower()
    # Combine — prioritize title since it's most visible
    text = f"{title} {description} {location}"

    remote_keywords = [
        "remote", "remoto", "remota", "teletrabajo", "100% remote",
        "fully remote", "work from home", "trabajo desde casa",
        "trabajo remoto", "full remote", "remote work",
        "anywhere", "work remotely", "desde cualquier lugar",
    ]
    hybrid_keywords = [
        "hybrid", "híbrido", "hibrido", "semi-presencial",
        "semipresencial", "mixto",
    ]

    # Check remote first (more specific)
    for kw in remote_keywords:
        if kw in text:
            return "🌐 Remoto"

    # Then hybrid
    for kw in hybrid_keywords:
        if kw in text:
            return "🔄 Híbrido"

    # Default to on-site
    return "🏢 Presencial"


# ═══════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🎯 JobTracker")
    st.caption("Tu asistente de búsqueda de empleo")
    st.divider()

    # ── Companies Section ──────────────────────────────────────────
    st.markdown("### 🏢 Empresas Objetivo")

    companies = db.get_companies()

    # Display existing companies
    if companies:
        for comp in companies:
            col_name, col_del = st.columns([4, 1])
            with col_name:
                st.markdown(
                    f'<span class="company-tag">🏢 {comp["name"]}</span>',
                    unsafe_allow_html=True,
                )
            with col_del:
                if st.button("🗑️", key=f"del_comp_{comp['id']}", help="Eliminar"):
                    db.remove_company(comp["id"])
                    st.rerun()
    else:
        st.info("Sin empresas añadidas aún")

    # Add company
    with st.form("add_company_form", clear_on_submit=True):
        new_company = st.text_input(
            "Nueva empresa",
            placeholder="Ej: Google, Microsoft...",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("➕ Añadir Empresa", use_container_width=True)
        if submitted and new_company.strip():
            db.add_company(new_company.strip())
            st.rerun()

    st.divider()

    # ── Search Filters ─────────────────────────────────────────────
    st.markdown("### 🔍 Filtros de Búsqueda")

    keywords = st.text_input(
        "Palabras clave (opcional)",
        value="",
        placeholder="Ej: Python, Backend... (filtra por título)",
        help="Deja vacío para ver todas las ofertas. Si escribes palabras, solo se guardarán ofertas que las contengan en el título.",
    )

    location = st.selectbox(
        "Ubicación",
        options=LOCATIONS,
        index=LOCATIONS.index(DEFAULT_LOCATION),
    )

    job_type_label = st.selectbox(
        "Tipo de empleo",
        options=list(JOB_TYPE_LABELS.values()),
        index=0,
    )
    # Reverse lookup
    job_type = None
    for k, v in JOB_TYPE_LABELS.items():
        if v == job_type_label:
            job_type = k
            break

    is_remote = st.checkbox("🌐 Solo remoto", value=False)

    hours_old_label = st.select_slider(
        "Antigüedad máxima",
        options=list(HOURS_OLD_OPTIONS.keys()),
        value="72 horas",
    )
    hours_old = HOURS_OLD_OPTIONS[hours_old_label]

    max_results = st.number_input(
        "Máx. resultados por sitio",
        min_value=5,
        max_value=100,
        value=DEFAULT_MAX_RESULTS,
        step=5,
    )

    sites = st.multiselect(
        "Sitios a rastrear",
        options=AVAILABLE_SITES,
        default=DEFAULT_SITES,
    )

    st.divider()

    # ── Execute Scrape ─────────────────────────────────────────────
    st.markdown("### 🚀 Ejecutar Rastreo")

    run_scrape = st.button(
        "🔎 Iniciar Rastreo",
        type="primary",
        use_container_width=True,
    )

    if run_scrape:
        company_names = [c["name"] for c in db.get_companies()]
        if not keywords.strip() and not company_names:
            st.warning("⚠️ Añade al menos una empresa o una palabra clave.")
        else:
            progress_bar = st.progress(0, text="Iniciando rastreo...")
            status_text = st.empty()

            def update_progress(current, total, name):
                if total > 0:
                    progress_bar.progress(
                        current / total,
                        text=f"Rastreando: {name} ({current}/{total})",
                    )
                status_text.caption(f"🔄 Procesando: {name}")

            with st.spinner("Ejecutando scraping..."):
                df_results, errors = run_full_scrape(
                    keywords=keywords.strip(),
                    companies=company_names,
                    location=location,
                    site_names=sites,
                    hours_old=hours_old,
                    results_wanted=max_results,
                    job_type=job_type,
                    is_remote=is_remote,
                    progress_callback=update_progress,
                )

            progress_bar.progress(1.0, text="✅ Rastreo completado")

            if not df_results.empty:
                inserted = db.upsert_jobs(df_results)
                db.log_scrape(
                    companies_scraped=len(company_names) or 1,
                    jobs_found=inserted,
                    errors="; ".join(errors) if errors else None,
                )
                st.success(
                    f"✅ Encontradas {len(df_results)} ofertas, "
                    f"{inserted} nuevas guardadas."
                )
            else:
                db.log_scrape(
                    companies_scraped=len(company_names) or 1,
                    jobs_found=0,
                    errors="; ".join(errors) if errors else "Sin resultados",
                )
                st.info("No se encontraron ofertas con esos filtros.")

            if errors:
                with st.expander("⚠️ Errores durante el rastreo"):
                    for err in errors:
                        st.error(err)


# ═══════════════════════════════════════════════════════════════════
# MAIN AREA
# ═══════════════════════════════════════════════════════════════════

# ── Header ─────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🎯 JobTracker Dashboard</h1>
    <p>Automatiza tu búsqueda de empleo — rastrea, filtra y gestiona ofertas en un solo lugar</p>
</div>
""", unsafe_allow_html=True)

# ── KPI Row ────────────────────────────────────────────────────────
stats = db.get_stats()

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

with kpi1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">📊</div>
        <div class="kpi-value">{stats['total_jobs']}</div>
        <div class="kpi-label">Total Ofertas</div>
    </div>
    """, unsafe_allow_html=True)

with kpi2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">🆕</div>
        <div class="kpi-value">{stats['new_today']}</div>
        <div class="kpi-label">Nuevas Hoy</div>
    </div>
    """, unsafe_allow_html=True)

with kpi3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">🏢</div>
        <div class="kpi-value">{stats['companies_tracked']}</div>
        <div class="kpi-label">Empresas</div>
    </div>
    """, unsafe_allow_html=True)

with kpi4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">⭐</div>
        <div class="kpi-value">{stats['saved']}</div>
        <div class="kpi-label">Guardadas</div>
    </div>
    """, unsafe_allow_html=True)

with kpi5:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">✅</div>
        <div class="kpi-value">{stats['applied']}</div>
        <div class="kpi-label">Postuladas</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Filters Row ────────────────────────────────────────────────────
st.markdown("### 📋 Ofertas de Empleo")

filter_cols = st.columns([2, 2, 2, 1])

with filter_cols[0]:
    filter_search = st.text_input(
        "🔍 Buscar en título/descripción",
        value="",
        placeholder="Ej: Python, React...",
        key="filter_search",
    )

with filter_cols[1]:
    filter_company = st.text_input(
        "🏢 Filtrar por empresa",
        value="",
        placeholder="Ej: Google",
        key="filter_company",
    )

with filter_cols[2]:
    status_options = ["Activas (sin descartar)", "Todas"] + [
        f"{STATUS_ICONS.get(s, '')} {s.capitalize()}" for s in JOB_STATUSES
    ]
    filter_status_label = st.selectbox(
        "📌 Estado",
        options=status_options,
        index=0,
        key="filter_status",
    )
    filter_status = None
    exclude_status = None
    
    if filter_status_label == "Activas (sin descartar)":
        exclude_status = "discarded"
    elif filter_status_label != "Todas":
        # Extract status key from label like "🆕 New"
        for s in JOB_STATUSES:
            if s.capitalize() in filter_status_label:
                filter_status = s
                break

with filter_cols[3]:
    st.markdown("<div style='height: 1.65rem'></div>", unsafe_allow_html=True)
    refresh = st.button("🔄 Refrescar", use_container_width=True)

# ── Jobs Table ─────────────────────────────────────────────────────
df_jobs = db.get_jobs(
    status=filter_status,
    exclude_status=exclude_status,
    company=filter_company if filter_company else None,
    search=filter_search if filter_search else None,
)

if df_jobs.empty:
    st.markdown("""
    <div style="text-align: center; padding: 3rem; color: #64748B;">
        <p style="font-size: 3rem; margin-bottom: 1rem;">📭</p>
        <h3 style="color: #94A3B8;">Sin ofertas aún</h3>
        <p>Añade empresas y ejecuta un rastreo desde el panel lateral para empezar.</p>
    </div>
    """, unsafe_allow_html=True)
else:
    # ── Batch Actions ──────────────────────────────────────────────
    action_cols = st.columns([2, 1, 1, 1, 1])

    with action_cols[0]:
        st.caption(f"Mostrando {len(df_jobs)} ofertas")

    with action_cols[1]:
        if st.button("⭐ Guardar selección", key="batch_save", use_container_width=True):
            if "selected_jobs" in st.session_state and st.session_state.selected_jobs:
                db.update_jobs_status_batch(st.session_state.selected_jobs, "saved")
                st.rerun()

    with action_cols[2]:
        if st.button("✅ Postulada selección", key="batch_apply", use_container_width=True):
            if "selected_jobs" in st.session_state and st.session_state.selected_jobs:
                db.update_jobs_status_batch(st.session_state.selected_jobs, "applied")
                st.rerun()

    with action_cols[3]:
        if st.button("❌ Descartar selección", key="batch_discard", use_container_width=True):
            if "selected_jobs" in st.session_state and st.session_state.selected_jobs:
                db.update_jobs_status_batch(st.session_state.selected_jobs, "discarded")
                st.rerun()

    with action_cols[4]:
        if st.button("🆕 Resetear selección", key="batch_new", use_container_width=True):
            if "selected_jobs" in st.session_state and st.session_state.selected_jobs:
                db.update_jobs_status_batch(st.session_state.selected_jobs, "new")
                st.rerun()

    # ── Display Table ──────────────────────────────────────────────
    # Prepare display DataFrame
    display_df = df_jobs.copy()

    # Add status icon column
    display_df["Estado"] = display_df["status"].apply(
        lambda s: f"{STATUS_ICONS.get(s, '')} {s.capitalize()}"
    )

    # Add modality column (Presencial / Híbrido / Remoto)
    display_df["Modalidad"] = display_df.apply(classify_modality, axis=1)

    # Format columns for display
    display_cols = {
        "id": "ID",
        "Estado": "Estado",
        "title": "Título",
        "company": "Empresa",
        "Modalidad": "Modalidad",
        "location": "Ubicación",
        "site": "Sitio",
        "date_posted": "Fecha",
        "job_url": "Link",
    }

    available_display_cols = {
        k: v for k, v in display_cols.items() if k in display_df.columns
    }
    display_subset = display_df[list(available_display_cols.keys())].rename(
        columns=available_display_cols
    )

    # ── Table height slider ────────────────────────────────────────
    table_height = st.slider(
        "📏 Tamaño de la tabla",
        min_value=250,
        max_value=1200,
        value=600,
        step=50,
        key="table_height_slider",
        label_visibility="collapsed",
    )

    # Show interactive table
    event = st.dataframe(
        display_subset,
        use_container_width=True,
        hide_index=True,
        height=table_height,
        column_config={
            "Link": st.column_config.LinkColumn(
                "🔗 Link",
                display_text="Abrir ↗",
                width="small",
            ),
            "ID": st.column_config.NumberColumn(width="small"),
            "Estado": st.column_config.TextColumn(width="medium"),
            "Modalidad": st.column_config.TextColumn(width="medium"),
        },
        on_select="rerun",
        selection_mode="multi-row",
        key="jobs_table",
    )

    # Track selection
    if event and event.selection and event.selection.rows:
        selected_indices = event.selection.rows
        selected_ids = df_jobs.iloc[selected_indices]["id"].tolist()
        st.session_state.selected_jobs = selected_ids
    else:
        st.session_state.selected_jobs = []

    # ── Individual Job Detail ──────────────────────────────────────
    if st.session_state.get("selected_jobs") and len(st.session_state.selected_jobs) == 1:
        job_id = st.session_state.selected_jobs[0]
        job_row = df_jobs[df_jobs["id"] == job_id]
        if not job_row.empty:
            job = job_row.iloc[0]
            with st.expander(f"📄 Detalle: {job.get('title', 'Sin título')}", expanded=True):
                detail_cols = st.columns([2, 1])
                with detail_cols[0]:
                    st.markdown(f"**Empresa:** {job.get('company', 'N/A')}")
                    st.markdown(f"**Ubicación:** {job.get('location', 'N/A')}")
                    st.markdown(f"**Tipo:** {job.get('job_type', 'N/A')}")
                    if job.get("salary"):
                        st.markdown(f"**Salario:** {job['salary']}")
                    if job.get("job_url"):
                        st.markdown(f"[🔗 Abrir oferta]({job['job_url']})")
                with detail_cols[1]:
                    new_status = st.selectbox(
                        "Cambiar estado",
                        options=JOB_STATUSES,
                        index=JOB_STATUSES.index(job.get("status", "new")),
                        key=f"status_change_{job_id}",
                    )
                    if st.button("💾 Guardar estado", key=f"save_status_{job_id}"):
                        db.update_job_status(job_id, new_status)
                        st.rerun()

                if job.get("description"):
                    st.markdown("---")
                    st.markdown("**Descripción:**")
                    # Show first 500 chars with option to expand
                    desc = str(job["description"])
                    if len(desc) > 500:
                        st.markdown(desc[:500] + "...")
                        if st.button("📖 Ver completa", key=f"expand_desc_{job_id}"):
                            st.markdown(desc)
                    else:
                        st.markdown(desc)

    # ── Export Section ─────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    export_cols = st.columns([1, 1, 4])

    with export_cols[0]:
        csv_data = df_jobs.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Exportar CSV",
            data=csv_data,
            file_name=f"jobtracker_export_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with export_cols[1]:
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df_jobs.to_excel(writer, index=False, sheet_name="Ofertas")
        excel_data = buffer.getvalue()
        st.download_button(
            "📥 Exportar Excel",
            data=excel_data,
            file_name=f"jobtracker_export_{datetime.now().strftime('%Y%m%d')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )


# ── Scrape History ─────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)

with st.expander("📜 Historial de Rastreos"):
    logs = db.get_scrape_logs()
    if logs:
        for log in logs:
            error_text = ""
            if log.get("errors"):
                error_text = f' — ⚠️ <span style="color:#F87171;">{log["errors"]}</span>'
            st.markdown(
                f"""<div class="scrape-log-item">
                    <strong>🕐 {log['timestamp']}</strong> —
                    🏢 {log['companies_scraped']} empresas —
                    📋 {log['jobs_found']} ofertas encontradas
                    {error_text}
                </div>""",
                unsafe_allow_html=True,
            )
    else:
        st.info("No hay rastreos registrados aún. Ejecuta tu primer rastreo desde el panel lateral.")


# ── Footer ─────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align: center; padding: 2rem 0 1rem; color: #475569; font-size: 0.8rem;">
    JobTracker v1.0 — Automatización de búsqueda de empleo<br>
    Construido con Streamlit + python-jobspy
</div>
""", unsafe_allow_html=True)
