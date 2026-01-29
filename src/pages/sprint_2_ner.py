"""
Sprint 2: NER y Estructuración
Extracción de entidades biomédicas y conversión a datos estructurados.
"""

import streamlit as st
import pandas as pd
import json
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go


def render(translations: dict, lang: str):
    """
    Render the Sprint 2 NER page with full functionality.
    
    Args:
        translations: Dictionary with UI translations
        lang: Current language code ('es' or 'en')
    """
    st.title("🔖 Sprint 2: NER y Estructuración" if lang == 'es' else "🔖 Sprint 2: NER and Structuring")
    
    # Descripción
    if lang == 'es':
        st.markdown("""
        ### 🎯 Objetivo
        
        Extraer entidades clínicas de notas médicas y convertirlas en datos estructurados usando:
        - **Modelos NER biomédicos**: SciBERT y BC5CDR
        - **EntityLinker con UMLS**: ~4M conceptos médicos normalizados
        - **Clasificación semántica**: Por tipos TUI (enfermedades, medicamentos, síntomas, etc.)
        - **Análisis de contexto**: Temporalidad, negación y certeza
        """)
    else:
        st.markdown("""
        ### 🎯 Objective
        
        Extract clinical entities from medical notes and convert them into structured data using:
        - **Biomedical NER models**: SciBERT and BC5CDR
        - **EntityLinker with UMLS**: ~4M normalized medical concepts
        - **Semantic classification**: By TUI types (diseases, medications, symptoms, etc.)
        - **Context analysis**: Temporality, negation, and certainty
        """)
    
    st.markdown("---")
    
    # Crear columns para la configuración
    col_config, col_main = st.columns([1, 3])
    
    with col_config:
        st.subheader("⚙️ " + ("Configuración" if lang == 'es' else "Configuration"))
        
        # Toggle para EntityLinker
        use_entity_linker = st.checkbox(
            "🔗 " + ("Habilitar EntityLinker (UMLS)" if lang == 'es' else "Enable EntityLinker (UMLS)"),
            value=True,
            help="Vincula entidades a conceptos médicos normalizados. La primera vez descargará ~1GB (30-60 min)" if lang == 'es' 
                 else "Links entities to normalized medical concepts. First time downloads ~1GB (30-60 min)"
        )
        
        if use_entity_linker:
            st.info("⏳ " + ("Primera ejecución: descarga de UMLS puede tomar 30-60 minutos" if lang == 'es' 
                            else "First run: UMLS download may take 30-60 minutes"))
        
        # Indicador de modelos cargados
        if 'ner_models_loaded' in st.session_state:
            st.success("✅ " + ("Modelos cargados" if lang == 'es' else "Models loaded"))
            if st.button("🔄 " + ("Recargar modelos" if lang == 'es' else "Reload models")):
                if 'ner_models' in st.session_state:
                    del st.session_state.ner_models
                if 'ner_models_loaded' in st.session_state:
                    del st.session_state.ner_models_loaded
                st.rerun()
    
    with col_main:
        # Sección de entrada de texto
        st.subheader("📝 " + ("Texto Clínico" if lang == 'es' else "Clinical Text"))
        
        # Tabs para diferentes inputs
        tab_manual, tab_ejemplos = st.tabs([
            "✍️ " + ("Escribir" if lang == 'es' else "Write"),
            "📋 " + ("Ejemplos" if lang == 'es' else "Examples")
        ])
        
        with tab_manual:
            texto_input = st.text_area(
                ("Ingresa el texto clínico a procesar:" if lang == 'es' else "Enter clinical text to process:"),
                height=200,
                placeholder="Paciente varón de 65 años, acude a emergencia por cuadro de 3 días de evolución..." if lang == 'es'
                           else "65-year-old male patient presents to emergency with a 3-day history...",
                key="texto_manual"
            )
        
        with tab_ejemplos:
            ejemplos = {
                "Ejemplo 1: Diabetes e Hipertensión" if lang == 'es' else "Example 1: Diabetes and Hypertension": """Paciente varón de 65 años, acude a emergencia por cuadro de 3 días de evolución caracterizado por disnea de medianos esfuerzos y dolor torácico opresivo.
Antecedentes: Hipertensión arterial diagnosticada hace 10 años y Diabetes Mellitus tipo 2.
Actualmente en tratamiento con Losartán 50mg cada 12 horas y Metformina 850mg una vez al día.
Al examen físico: PA 150/90 mmHg, FC 95 lpm. Murmullo vesicular disminuido en bases.
Niega alergias a medicamentos conocidos. Se descarta infarto agudo de miocardio por enzimas cardiacas negativas.""",
                
                "Ejemplo 2: Neumonía" if lang == 'es' else "Example 2: Pneumonia": """Paciente mujer de 45 años presenta fiebre de 39°C, tos productiva y dolor pleurítico desde hace 5 días.
Antecedentes: Sin antecedentes patológicos de importancia.
Examen físico: Crépitos en base pulmonar derecha, saturación de oxígeno 92%.
Diagnóstico: Neumonía adquirida en la comunidad.
Plan: Amoxicilina 1g cada 8 horas por 7 días.""",
                
                "Ejemplo 3: Fractura" if lang == 'es' else "Example 3: Fracture": """Paciente varón de 30 años acude por traumatismo en antebrazo derecho tras caída desde altura.
Examen físico: Deformidad evidente en tercio distal de antebrazo, limitación funcional, dolor severo.
Radiografía: Fractura de Colles con desplazamiento.
Plan: Reducción cerrada e inmovilización con férula. Control en 48 horas."""
            }
            
            ejemplo_seleccionado = st.selectbox(
                ("Selecciona un ejemplo:" if lang == 'es' else "Select an example:"),
                options=list(ejemplos.keys())
            )
            
            texto_ejemplo = st.text_area(
                ("Texto del ejemplo:" if lang == 'es' else "Example text:"),
                value=ejemplos[ejemplo_seleccionado],
                height=200,
                key="texto_ejemplo"
            )
            
            if st.button("📋 " + ("Usar este ejemplo" if lang == 'es' else "Use this example")):
                texto_input = texto_ejemplo
        
        # Usar el texto del ejemplo si está activo, sino el manual
        texto_final = texto_ejemplo if 'texto_ejemplo' in st.session_state and st.session_state.get('tab_ejemplos_active', False) else texto_input
        
        # Botón de procesamiento
        if st.button("🚀 " + ("Procesar Texto" if lang == 'es' else "Process Text"), type="primary", use_container_width=True):
            if not texto_final or texto_final.strip() == "":
                st.warning("⚠️ " + ("Por favor ingresa un texto para procesar" if lang == 'es' 
                                   else "Please enter text to process"))
            else:
                # Procesar el texto
                with st.spinner(("⏳ Procesando texto clínico..." if lang == 'es' else "⏳ Processing clinical text...")):
                    try:
                        # Lazy import para no cargar si no se usa
                        from utils.ner_processor import load_models, process_clinical_text
                        
                        # Cargar modelos si no están cargados
                        if 'ner_models' not in st.session_state:
                            progress_container = st.empty()
                            
                            def progress_callback(msg):
                                progress_container.info(f"⏳ {msg}")
                            
                            try:
                                nlp_scibert, nlp_bc5cdr, linker = load_models(
                                    use_entity_linker=use_entity_linker,
                                    progress_callback=progress_callback
                                )
                                st.session_state.ner_models = {
                                    'nlp_scibert': nlp_scibert,
                                    'nlp_bc5cdr': nlp_bc5cdr,
                                    'linker': linker
                                }
                                st.session_state.ner_models_loaded = True
                                progress_container.empty()
                            except Exception as e:
                                st.error(f"❌ Error cargando modelos: {str(e)}")
                                st.info("💡 Asegúrate de haber instalado los modelos scispacy")
                                st.code("""
# Instalar modelos scispacy:
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_scibert-0.5.4.tar.gz
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz
                                """)
                                return
                        
                        # Procesar el texto
                        models = st.session_state.ner_models
                        resultados = process_clinical_text(
                            texto_final,
                            models['nlp_scibert'],
                            models['nlp_bc5cdr'],
                            models['linker'] if use_entity_linker else None,
                            progress_callback=lambda msg: st.info(f"⏳ {msg}")
                        )
                        
                        # Guardar resultados en session state
                        st.session_state.ner_results = resultados
                        st.success("✅ " + ("Procesamiento completado!" if lang == 'es' else "Processing completed!"))
                        
                    except ImportError as e:
                        st.error(f"❌ Error: {str(e)}")
                        st.info("💡 " + ("Instala las dependencias necesarias:" if lang == 'es' 
                                        else "Install required dependencies:"))
                        st.code("pip install scispacy spacy")
                    except Exception as e:
                        st.error(f"❌ Error procesando texto: {str(e)}")
                        import traceback
                        with st.expander("🔍 " + ("Ver detalles del error" if lang == 'es' else "View error details")):
                            st.code(traceback.format_exc())
    
    # Mostrar resultados si existen
    if 'ner_results' in st.session_state:
        st.markdown("---")
        mostrar_resultados(st.session_state.ner_results, lang, use_entity_linker)


def mostrar_resultados(resultados: dict, lang: str, use_entity_linker: bool):
    """Muestra los resultados del procesamiento NER."""
    
    st.header("📊 " + ("Resultados" if lang == 'es' else "Results"))
    
    # Métricas generales
    col1, col2, col3, col4 = st.columns(4)
    
    total_entidades = sum(resultados['estadisticas'].values())
    
    with col1:
        st.metric(
            ("Total Entidades" if lang == 'es' else "Total Entities"),
            total_entidades
        )
    
    with col2:
        st.metric(
            ("Categorías" if lang == 'es' else "Categories"),
            len(resultados['estadisticas'])
        )
    
    with col3:
        st.metric(
            ("Abreviaturas" if lang == 'es' else "Abbreviations"),
            len(resultados['abreviaturas'])
        )
    
    with col4:
        if use_entity_linker:
            st.metric(
                ("Conceptos UMLS" if lang == 'es' else "UMLS Concepts"),
                f"{resultados['metadatos'].get('total_conceptos_umls', 0):,}"
            )
    
    # Abreviaturas
    if resultados['abreviaturas']:
        st.subheader("🔤 " + ("Abreviaturas Detectadas" if lang == 'es' else "Detected Abbreviations"))
        
        df_abrev = pd.DataFrame(resultados['abreviaturas'])
        df_abrev_display = df_abrev[['abreviatura', 'forma_larga']]
        df_abrev_display.columns = ['Abreviatura', 'Forma Larga']
        
        st.dataframe(df_abrev_display, use_container_width=True, hide_index=True)
    
    # Gráfico de distribución
    if resultados['estadisticas']:
        st.subheader("📈 " + ("Distribución por Categoría" if lang == 'es' else "Distribution by Category"))
        
        fig = px.bar(
            x=list(resultados['estadisticas'].keys()),
            y=list(resultados['estadisticas'].values()),
            labels={'x': 'Categoría' if lang == 'es' else 'Category', 
                   'y': 'Cantidad' if lang == 'es' else 'Count'},
            color=list(resultados['estadisticas'].keys()),
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Entidades por categoría
    st.subheader("🏥 " + ("Entidades por Categoría" if lang == 'es' else "Entities by Category"))
    
    # Iconos para cada categoría
    iconos_categoria = {
        "ENFERMEDAD": "🏥",
        "MEDICAMENTO": "�",
        "SINTOMA": "🤒",
        "ANATOMIA": "🫀",
        "PROCEDIMIENTO": "⚕️",
        "OTRO": "📋"
    }
    
    if resultados['entidades_por_categoria']:
        tabs_categorias = st.tabs([
            f"{iconos_categoria.get(cat, '📋')} {cat} ({len(ents)})"
            for cat, ents in resultados['entidades_por_categoria'].items()
        ])
        
        for idx, (categoria, entidades) in enumerate(resultados['entidades_por_categoria'].items()):
            with tabs_categorias[idx]:
                for i, ent in enumerate(entidades, 1):
                    with st.expander(f"**{i}. {ent['texto_original']}**", expanded=(i <= 3)):
                        
                        # Información básica
                        col_info1, col_info2 = st.columns(2)
                        
                        with col_info1:
                            st.write(f"**Tipo NER:** {ent.get('tipo_ner', 'N/A')}")
                            if 'umls_id' in ent:
                                st.write(f"**UMLS CUI:** `{ent['umls_id']}`")
                                st.write(f"**Confianza:** {ent.get('score_linking', 0):.2%}")
                        
                        with col_info2:
                            # Contexto
                            contexto = ent.get('contexto', {})
                            if contexto.get('temporalidad'):
                                st.write(f"**⏰ Temporalidad:** {contexto['temporalidad']}")
                            st.write(f"**Certeza:** {contexto.get('certeza', 'N/A')}")
                            if contexto.get('negacion'):
                                st.error("❌ **NEGADO**")
                        
                        # Información UMLS si existe
                        if 'nombre_normalizado' in ent:
                            st.markdown("---")
                            st.write(f"**📝 Nombre normalizado:** {ent['nombre_normalizado']}")
                            
                            if ent.get('definicion') and ent['definicion'] != "Sin definición disponible":
                                st.write(f"**📖 Definición:** {ent['definicion']}")
                            
                            if ent.get('tipos_semanticos'):
                                st.write(f"**🏷️ Tipos semánticos:** {', '.join(ent['tipos_semanticos'])}")
                            
                            if ent.get('sinonimos'):
                                st.write(f"**🔄 Sinónimos:** {', '.join(ent['sinonimos'][:3])}")
                            
                            # Alternativas
                            if ent.get('alternativas'):
                                with st.expander("🔍 Ver conceptos alternativos"):
                                    for alt in ent['alternativas'][:3]:
                                        st.write(f"- {alt['nombre']} (CUI: `{alt['umls_id']}`, Score: {alt['score']:.2%})")
    else:
        st.info("ℹ️ " + ("No se detectaron entidades" if lang == 'es' else "No entities detected"))
    
    # Entidades BC5CDR (específicas)
    if resultados.get('entidades_bc5cdr'):
        with st.expander(f"🔬 BC5CDR Model - {len(resultados['entidades_bc5cdr'])} " + 
                        ("entidades" if lang == 'es' else "entities")):
            for ent_bc5 in resultados['entidades_bc5cdr']:
                st.write(f"- **{ent_bc5['texto']}** ({ent_bc5['tipo']})")
                contexto = ent_bc5.get('contexto', {})
                if contexto.get('negacion'):
                    st.caption("  ❌ Negado")
    
    # Exportación
    st.markdown("---")
    st.subheader("💾 " + ("Exportar Resultados" if lang == 'es' else "Export Results"))
    
    col_exp1, col_exp2 = st.columns(2)
    
    with col_exp1:
        # Exportar JSON
        json_str = json.dumps(resultados, ensure_ascii=False, indent=2)
        st.download_button(
            label="� " + ("Descargar JSON" if lang == 'es' else "Download JSON"),
            data=json_str,
            file_name=f"ner_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True
        )
    
    with col_exp2:
        # Exportar CSV
        from utils.ner_processor import export_to_csv_format
        
        rows = export_to_csv_format(resultados)
        if rows:
            df_export = pd.DataFrame(rows)
            csv_str = df_export.to_csv(index=False, encoding='utf-8')
            
            st.download_button(
                label="📥 " + ("Descargar CSV" if lang == 'es' else "Download CSV"),
                data=csv_str,
                file_name=f"ner_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )
