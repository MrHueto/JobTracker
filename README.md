# 🎯 JobTracker

<div align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" />
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite" />
</div>

<br />

**JobTracker** es una potente aplicación web local diseñada para automatizar y gestionar tu búsqueda de empleo. Utilizando un motor de web scraping avanzado y una interfaz moderna e interactiva, te permite rastrear ofertas de trabajo en las principales plataformas (LinkedIn, Indeed, Glassdoor), guardarlas en una base de datos local y gestionar todo el ciclo de tus postulaciones.

## ✨ Características Principales

- 🔍 **Rastreo Multi-Plataforma:** Extrae ofertas de LinkedIn, Indeed y Glassdoor de forma simultánea.
- 🎛️ **Filtros Avanzados:** Búsqueda precisa por palabras clave, ubicación, tipo de empleo, modalidad (remoto/híbrido) y nivel de experiencia.
- 📊 **Dashboard Interactivo:** Interfaz construida con Streamlit que incluye KPIs en tiempo real, tablas de datos interactivas y gráficos.
- 💾 **Persistencia Local:** Almacenamiento seguro y local utilizando SQLite. No pierdas ninguna oferta interesante.
- ⚡ **Acciones por Lotes (Batch):** Gestiona el estado de múltiples ofertas a la vez (Guardado, Postulado, Descartado).
- 📥 **Exportación de Datos:** Exporta tus resultados fácilmente a formatos CSV o Excel para análisis externos.
- 🎨 **Diseño Premium:** Interfaz oscura y moderna con una experiencia de usuario (UX) cuidada.

## 🏗️ Arquitectura del Proyecto

El sistema está compuesto por varias capas bien definidas:

- `app.py`: La interfaz de usuario (Dashboard en Streamlit).
- `scraper.py`: El motor de extracción de datos (integrado con `python-jobspy`).
- `database.py`: La capa de acceso a datos utilizando SQLite.
- `config.py`: Archivo de configuración centralizada de la aplicación.

## 🚀 Instalación y Uso

### Prerrequisitos
Asegúrate de tener instalado Python 3.9 o superior.

### 1. Clonar el repositorio
```bash
git clone https://github.com/TU_USUARIO/JobTracker.git
cd JobTracker
```

### 2. Instalar dependencias
Se recomienda utilizar un entorno virtual (virtualenv):
```bash
python -m venv venv
# En Windows: 
venv\Scripts\activate
# En Linux/Mac:
# source venv/bin/activate  
pip install -r requirements.txt
```

### 3. Ejecutar la aplicación
```bash
python -m streamlit run app.py
```
Una vez ejecutado, la aplicación se abrirá automáticamente en tu navegador web en la dirección `http://localhost:8501`.

## 💼 Perfil Técnico (Para Reclutadores)

Este proyecto demuestra competencias clave en:
- **Desarrollo de Software:** Integración fluida entre una interfaz web (Frontend) y lógica de negocio (Backend).
- **Bases de Datos Relacionales:** Diseño de esquemas y operaciones CRUD eficientes con SQLite.
- **Automatización & Web Scraping:** Uso de herramientas para la extracción masiva, limpieza y normalización de datos.
- **Código Limpio & Arquitectura:** Organización modular, uso de configuraciones centralizadas y buenas prácticas de desarrollo.

## 📝 Licencia

Este proyecto está bajo la Licencia MIT.
