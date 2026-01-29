# Sprint 2: NER y Estructuración - Guía de Instalación

## 📦 Instalación de Dependencias

### 1. Instalar dependencias base

```bash
pip install -r requirements.txt
```

**Nota importante:** El archivo `requirements.txt` ahora incluye:
- `scispacy>=0.5.4`
- `spacy>=3.7.0,<3.8.0`
- `numpy>=1.24.0,<2.0` (ajustado para compatibilidad con scispacy)

### 2. Instalar modelos scispacy

Los modelos NER deben instalarse por separado (~500MB):

```bash
# SciBERT model (~417MB)
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_scibert-0.5.4.tar.gz

# BC5CDR model (~120MB)
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz
```

### 3. Descarga de UMLS (opcional, primera ejecución)

Si habilitas **EntityLinker**, en la primera ejecución se descargará automáticamente la base de conocimiento UMLS (~1GB).

⏰ **Tiempo estimado:** 30-60 minutos (solo la primera vez)

## 🚀 Uso

### Ejecutar la aplicación

```bash
streamlit run src/streamlit_app.py
```

### Navegar a Sprint 2

1. En el sidebar, selecciona "Sprint 2: NER y Estructuración"
2. El estado debe aparecer como "En Progreso" 🔄

## ⚙️ Configuración

### EntityLinker (UMLS)

- **Habilitado (recomendado):** Vincula entidades a conceptos médicos normalizados con CUI
  - ✅ Definiciones médicas
  - ✅ Sinónimos
  - ✅ Clasificación semántica (TUI)
  - ⏳ Requiere descarga inicial de ~1GB (30-60 min)

- **Deshabilitado:** Solo extracción NER básica
  - ⚡ Más rápido
  - ❌ Sin información UMLS
  - ❌ Clasificación limitada

## 📝 Funcionalidades

### Input de Texto

1. **Escribir manualmente:** Ingresa tu propio texto clínico
2. **Usar ejemplos:** Selecciona de 3 ejemplos predefinidos

### Procesamiento

El sistema ejecuta:
1. NER con SciBERT
2. NER con BC5CDR (especializado en enfermedades/químicos)
3. EntityLinker (si está habilitado)
4. Detección de abreviaturas
5. Análisis de contexto (temporalidad, negación, certeza)

### Resultados

- **Métricas:** Total de entidades, categorías, abreviaturas
- **Abreviaturas:** Tabla con formas expandidas
- **Distribución:** Gráfico de barras por categoría
- **Entidades por categoría:**
  - 🏥 ENFERMEDAD
  - 💊 MEDICAMENTO
  - 🤒 SINTOMA
  - 🫀 ANATOMIA
  - ⚕️ PROCEDIMIENTO
  - 📋 OTRO

### Información por Entidad

- Texto original
- Tipo NER
- **UMLS CUI** (si EntityLinker está habilitado)
- **Nombre normalizado**
- **Definición médica**
- **Tipos semánticos (TUI)**
- **Sinónimos**
- **Conceptos alternativos** (desambiguación)
- **Contexto:**
  - Temporalidad (antecedente/actual/pasado)
  - Negación (sí/no)
  - Certeza (confirmado/probable/mencionado)

### Exportación

- **JSON:** Estructura completa con toda la información
- **CSV:** Tabla plana de entidades para análisis

## 🔧 Troubleshooting

### Error: "Modelo no encontrado"

Asegúrate de haber instalado los modelos scispacy:
```bash
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_scibert-0.5.4.tar.gz
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz
```

### Error de compatibilidad con numpy

Si tienes conflictos de versión, reinstala con la versión correcta:
```bash
pip uninstall numpy
pip install "numpy>=1.24.0,<2.0"
```

### Descarga de UMLS muy lenta

La primera descarga puede tomar 30-60 minutos dependiendo de tu conexión. El archivo se cachea localmente, por lo que solo se descarga una vez.

## 📚 Arquitectura

```
src/
├── utils/
│   ├── ner_processor.py      # Lógica de procesamiento NER
│   └── triaje_model.py        # Sprint 1 (anterior)
├── pages/
│   ├── sprint_2_ner.py        # Interfaz Streamlit Sprint 2
│   └── ...
└── streamlit_app.py           # Entry point
```

### `ner_processor.py`

Módulo principal con:
- `load_models()`: Carga lazy de modelos
- `process_clinical_text()`: Pipeline completo
- `enriquecer_entidad()`: Enriquecimiento con UMLS
- `detectar_contexto()`: Análisis de contexto
- `clasificar_por_tui()`: Clasificación semántica
- `export_to_json()`: Exportación JSON
- `export_to_csv_format()`: Exportación CSV

## 🎯 Basado en

Implementación basada en:
- `notebooks/3_ner_scispacy.ipynb` - NER básico
- `notebooks/3_ner_entitylinker.ipynb` - **NER avanzado con UMLS**

## 📖 Referencias

- **scispacy:** https://github.com/allenai/scispacy
- **SciBERT:** https://github.com/allenai/scibert
- **BC5CDR Dataset:** https://github.com/JHLiu7/CDR-dataset
- **UMLS:** https://www.nlm.nih.gov/research/umls/
