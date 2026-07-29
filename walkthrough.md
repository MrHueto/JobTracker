# JobTracker — Walkthrough

## Resumen

Se completó la implementación de **JobTracker**, una aplicación web local con Streamlit para automatizar la búsqueda de empleo usando `python-jobspy`. La app rastrea ofertas en LinkedIn (y otros portales), las persiste en SQLite y ofrece un dashboard interactivo con filtros, acciones batch, y exportación.

## Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| [config.py](file:///c:/Users/VersusPC/Documents/PROGRAMACION/JobTracker/config.py) | Constantes, colores de estado, opciones de filtro, paths |
| [.streamlit/config.toml](file:///c:/Users/VersusPC/Documents/PROGRAMACION/JobTracker/.streamlit/config.toml) | Tema oscuro premium (indigo + fondo #0E1117) |
| [database.py](file:///c:/Users/VersusPC/Documents/PROGRAMACION/JobTracker/database.py) | Capa SQLite: 5 tablas, CRUD empresas, upsert ofertas, estados, logs, perfiles |
| [scraper.py](file:///c:/Users/VersusPC/Documents/PROGRAMACION/JobTracker/scraper.py) | Motor python-jobspy con filtrado, normalización, rate limiting, batch con progress |
| [app.py](file:///c:/Users/VersusPC/Documents/PROGRAMACION/JobTracker/app.py) | Dashboard Streamlit completo |
| [requirements.txt](file:///c:/Users/VersusPC/Documents/PROGRAMACION/JobTracker/requirements.txt) | Dependencias: streamlit, python-jobspy, pandas, openpyxl |

## Arquitectura

```mermaid
graph TD
    A["app.py<br/>Streamlit UI"] --> B["database.py<br/>SQLite Layer"]
    A --> C["scraper.py<br/>python-jobspy"]
    A --> D["config.py<br/>Constants"]
    C --> D
    B --> D
    B --> E["data/jobtracker.db"]
    C --> F["LinkedIn / Indeed / Glassdoor"]
```

## Funcionalidades

### Sidebar — Panel de Control
- **Empresas Objetivo**: Añadir/eliminar empresas a rastrear
- **Filtros de Búsqueda**: Palabras clave, ubicación, tipo de empleo, remoto, antigüedad, nº resultados, sitios
- **Ejecutar Rastreo**: Botón con barra de progreso y feedback en tiempo real

### Dashboard Principal
- **KPIs**: Total ofertas, nuevas hoy, empresas, guardadas, postuladas
- **Filtros rápidos**: Buscar por título/descripción, empresa, estado
- **Tabla interactiva**: Selección múltiple, links clickables, detalle expandible
- **Acciones batch**: Guardar, postular, descartar, resetear múltiples ofertas
- **Exportación**: CSV y Excel con un clic
- **Historial**: Log de rastreos pasados con timestamps y estadísticas

### Base de Datos (SQLite)
5 tablas: `companies`, `search_profiles`, `jobs`, `job_status`, `scrape_log`

## Verificación

- ✅ Imports de todos los módulos exitosos
- ✅ Base de datos se inicializa correctamente con todas las tablas
- ✅ App Streamlit arranca sin errores en `http://localhost:8501`

## Cómo Usar

```bash
cd c:\Users\VersusPC\Documents\PROGRAMACION\JobTracker
py -m streamlit run app.py
```

1. Añade empresas en el sidebar (ej: Google, Microsoft)
2. Escribe palabras clave (ej: "Backend Developer Python")
3. Configura filtros (ubicación, tipo, remoto)
4. Pulsa "🔎 Iniciar Rastreo"
5. Revisa ofertas en la tabla, cambia estados, exporta
