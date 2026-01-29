"""
Sprint 4: RAG sobre Guías Clínicas
==================================
Módulo para la interfaz de Recuperación Aumentada (RAG) médico.
"""

import streamlit as st
import time
import json
from utils.rag_processor import TraductorMedico, QwenMedical, RagSystem, enriquecer_query_con_ner
from utils.ner_processor import load_models as load_ner_models, process_clinical_text

def render(translations: dict, lang: str):
    """
    Renderiza la página del Sprint 4: RAG.
    """
    st.header("💬 Sprint 4: " + translations['sprint4_title'])
    
    # Inicializar componentes en session_state para persistencia
    if 'rag_init' not in st.session_state:
        st.session_state.rag_init = False
    if 'rag_traductor' not in st.session_state:
        st.session_state.rag_traductor = TraductorMedico()
    if 'rag_llm' not in st.session_state:
        st.session_state.rag_llm = QwenMedical()
    if 'rag_db' not in st.session_state:
        st.session_state.rag_db = RagSystem()
        
    # Barra lateral de configuración y estado del sistema
    with st.sidebar:
        st.markdown("---")
        st.subheader("🛠️ Estado del Sistema RAG")
        
        if not st.session_state.rag_init:
            if st.button("🚀 Inicializar Sistema RAG", use_container_width=True, type="primary"):
                progress_container = st.empty()
                def progress_cb(msg): progress_container.info(f"⏳ {msg}")
                
                start_time = time.time()
                
                # 1. Cargar Traductor
                st.session_state.rag_traductor.load_models(progress_cb)
                
                # 2. Cargar Vector DB
                st.session_state.rag_db.init_db(progress_cb)
                
                # 3. Cargar LLM
                st.session_state.rag_llm.load_models(progress_cb)
                
                # 4. Cargar NER (si no está cargado)
                if 'nlp_scibert' not in st.session_state:
                    nlp_s, nlp_b, linker = load_ner_models(use_entity_linker=True, progress_callback=progress_cb)
                    st.session_state.nlp_scibert = nlp_s
                    st.session_state.nlp_bc5cdr = nlp_b
                    st.session_state.linker = linker
                
                st.session_state.rag_init = True
                duration = time.time() - start_time
                progress_container.success(f"✅ Sistema RAG listo en {duration:.1f}s")
        else:
            st.success("✅ Sistema RAG Inicializado")
            if st.button("♻️ Reiniciar Modelos", use_container_width=True):
                st.session_state.rag_init = False
                st.rerun()

    # Interfaz Principal
    if not st.session_state.rag_init:
        st.warning("⚠️ El sistema RAG no está inicializado. Haz clic en el botón de la barra lateral para comenzar.")
        st.info("Nota: La carga inicial puede tomar un par de minutos dependiendo de la conexión y CPU.")
        return

    # Entrada de Caso Clínico
    st.subheader("📋 " + ("Ingresar Caso Clínico" if lang == 'es' else "Enter Clinical Case"))
    
    ejemplo = "Paciente de 65 años con diabetes e hipertensión que presenta disnea de esfuerzos." if lang == 'es' else "65-year-old patient with diabetes and hypertension presenting with effort dyspnea."
    clinical_case = st.text_area(
        "Historia Clínica:",
        height=150,
        placeholder=ejemplo
    )
    
    if st.button("🔍 Analizar con RAG", type="primary", use_container_width=True):
        if not clinical_case.strip():
            st.error("⚠️ Por favor ingresa una historia clínica.")
            return
            
        with st.status("🚀 Procesando Caso Clínico...", expanded=True) as status:
            # 1. Traducción ES -> EN
            st.write("🌐 Traduciendo mensaje...")
            case_en = st.session_state.rag_traductor.traducir_es_en(clinical_case)
            
            # 2. NER + EntityLinker
            st.write("🧠 Extrayendo entidades médicas (UMLS)...")
            ner_results = process_clinical_text(
                case_en, 
                st.session_state.nlp_scibert, 
                st.session_state.nlp_bc5cdr, 
                st.session_state.linker
            )
            
            # 3. Enriquecer Query
            st.write("🎯 Construyendo consulta aumentada...")
            enriched_query = enriquecer_query_con_ner(case_en, ner_results)
            
            # 4. Retrieval
            st.write("🔍 Buscando en guías clínicas...")
            docs = st.session_state.rag_db.get_relevant_documents(enriched_query)
            context = "\n\n".join([d.page_content for d in docs])
            
            # 5. Generación LLM
            st.write("💬 Generando respuesta clínica...")
            prompt = f"CONTEXT:\n{context}\n\nENTITIES:\n{json.dumps(ner_results['estadisticas'])}\n\nQUESTION:\n{enriched_query}"
            answer_en = st.session_state.rag_llm.invoke(prompt)
            
            # 6. Traducción EN -> ES
            st.write("🌐 Traduciendo respuesta final...")
            answer_es = st.session_state.rag_traductor.traducir_en_es(answer_en)
            
            status.update(label="✅ Análisis Completado", state="complete", expanded=False)

        # Mostrar Resultados
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.subheader("🏷️ Entidades Detectadas")
            if 'estadisticas' in ner_results:
                for cat, count in ner_results['estadisticas'].items():
                    st.write(f"**{cat}:** {count}")
            
            with st.expander("📚 Guías Clínicas Consultadas"):
                for i, d in enumerate(docs):
                    st.markdown(f"**Fuente {i+1}:**")
                    st.caption(d.page_content)
        
        with col2:
            st.subheader("🩺 Recomendación Clínica")
            st.markdown(answer_es if lang == 'es' else answer_en)
            
        st.markdown("---")
        with st.expander("📝 Detalle Técnico (Query Enriquecida)"):
            st.code(enriched_query)
