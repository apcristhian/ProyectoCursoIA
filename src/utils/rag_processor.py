"""
<<<<<<< HEAD
RAG Processor - Sprint 4
========================
Módulo para el sistema de Recuperación Aumentada (RAG) médico.

Funcionalidades:
- Traducción bilingüe ES ↔ EN (Helsinki-NLP)
- Gestión de Vector DB (Chroma + PubMedBERT)
- Integración de LLM Médico (Qwen2.5-3B-Instruct)
- Enriquecimiento de consultas con entidades NER
"""

import os
import json
import torch
import warnings
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any

# LangChain
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate

# Transformers
from transformers import MarianMTModel, MarianTokenizer, AutoModelForCausalLM, AutoTokenizer

warnings.filterwarnings('ignore')

class TraductorMedico:
    """Sistema de traducción bilingüe con modelos Helsinki-NLP."""
    
    def __init__(self, model_path: str = "Helsinki-NLP/opus-mt"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer_es_en = None
        self.model_es_en = None
        self.tokenizer_en_es = None
        self.model_en_es = None

    def load_models(self, progress_callback=None):
        if progress_callback: progress_callback("Cargando traductor ES -> EN...")
        self.tokenizer_es_en = MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-es-en')
        self.model_es_en = MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-es-en').to(self.device)
        
        if progress_callback: progress_callback("Cargando traductor EN -> ES...")
        self.tokenizer_en_es = MarianTokenizer.from_pretrained('Helsinki-NLP/opus-mt-en-es')
        self.model_en_es = MarianMTModel.from_pretrained('Helsinki-NLP/opus-mt-en-es').to(self.device)

    def traducir_es_en(self, texto: str) -> str:
        if not self.model_es_en: return texto
        inputs = self.tokenizer_es_en(texto, return_tensors="pt", padding=True, truncation=True, max_length=512).to(self.device)
        translated = self.model_es_en.generate(**inputs)
        return self.tokenizer_es_en.decode(translated[0], skip_special_tokens=True)

    def traducir_en_es(self, texto: str) -> str:
        if not self.model_en_es: return texto
        # Dividir texto largo si es necesario (limite de 512 tokens)
        inputs = self.tokenizer_en_es(texto, return_tensors="pt", padding=True, truncation=True, max_length=512).to(self.device)
        translated = self.model_en_es.generate(**inputs)
        return self.tokenizer_en_es.decode(translated[0], skip_special_tokens=True)

class QwenMedical:
    """Wrapper para Qwen2.5-3B-Instruct."""
    
    def __init__(self, model_id: str = "Qwen/Qwen2.5-3B-Instruct"):
        self.model_id = model_id
        self.model = None
        self.tokenizer = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def load_models(self, progress_callback=None):
        if progress_callback: progress_callback(f"Cargando LLM {self.model_id} (esto puede tardar)...")
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_id,
            torch_dtype="auto",
            device_map="auto" if torch.cuda.is_available() else None
        )
        if not torch.cuda.is_available():
            self.model = self.model.to("cpu")
            
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_id)
        
        self.system_prompt = """You are a specialized medical assistant for clinical diagnosis.
Analyze the clinical case using the provided medical knowledge from guidelines.
Provide evidence-based differential diagnoses and management recommendations.
Always cite specific guideline references when available.
Be concise but thorough."""

    def invoke(self, prompt: str, max_new_tokens: int = 512) -> str:
        if not self.model: return "Modelo no cargado."
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        model_inputs = self.tokenizer([text], return_tensors="pt").to(self.model.device)
        
        generated_ids = self.model.generate(
            **model_inputs,
            max_new_tokens=max_new_tokens,
            do_sample=True,
            temperature=0.3
        )
        
        generated_ids = [
            output_ids[len(input_ids):]
            for input_ids, output_ids in zip(model_inputs.input_ids, generated_ids)
        ]
        
        return self.tokenizer.batch_decode(generated_ids, skip_special_tokens=True)[0].strip()

class RagSystem:
    """Sistema RAG con Chroma y PubMedBERT."""
    
    def __init__(self, knowledge_dir: str = "medical_knowledge", db_dir: str = "chroma_medical_db"):
        self.knowledge_dir = Path(knowledge_dir)
        self.db_dir = Path(db_dir)
        self.knowledge_dir.mkdir(exist_ok=True)
        self.vector_db = None
        self.embeddings = None

    def init_db(self, progress_callback=None):
        if progress_callback: progress_callback("Configurando embeddings PubMedBERT...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="microsoft/BiomedNLP-PubMedBERT-base-uncased-abstract",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        if self.db_dir.exists() and any(self.db_dir.iterdir()):
            if progress_callback: progress_callback("Cargando base de datos Chroma existente...")
            self.vector_db = Chroma(
                persist_directory=str(self.db_dir),
                embedding_function=self.embeddings
            )
        else:
            if progress_callback: progress_callback("Creando nueva base de datos vectorial...")
            # Aquí se podrían crear documentos por defecto si no existen
            loader = DirectoryLoader(str(self.knowledge_dir), glob="**/*.txt", loader_cls=TextLoader)
            documents = loader.load()
            
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
            chunks = text_splitter.split_documents(documents)
            
            if not chunks:
                if progress_callback: progress_callback("⚠️ No se encontraron documentos en medical_knowledge. Creando BD vacía...")
                # Create a minimal document so Chroma doesn't fail
                from langchain_core.documents import Document
                chunks = [Document(page_content="Medical Knowledge Base Initialized. Please add documents to medical_knowledge folder.", metadata={"source": "system"})]
            
            self.vector_db = Chroma.from_documents(
                documents=chunks,
                embedding=self.embeddings,
                persist_directory=str(self.db_dir)
            )

    def get_relevant_documents(self, query: str, k: int = 3) -> List[Any]:
        if not self.vector_db: return []
        return self.vector_db.similarity_search(query, k=k)

def enriquecer_query_con_ner(texto_en: str, resultados_ner: Dict) -> str:
    """Enriquece la consulta con entidades médicas detectadas."""
    query = f"Clinical case: {texto_en}\n\n"
    
    entidades = resultados_ner.get('entidades_por_categoria', {})
    
    if 'ENFERMEDAD' in entidades:
        query += "Conditions: " + ", ".join([e.get('nombre_normalizado', e['texto_original']) for e in entidades['ENFERMEDAD']]) + "\n"
    if 'SINTOMA' in entidades:
        query += "Symptoms: " + ", ".join([e.get('nombre_normalizado', e['texto_original']) for e in entidades['SINTOMA']]) + "\n"
    if 'MEDICAMENTO' in entidades:
        query += "Medications: " + ", ".join([e.get('nombre_normalizado', e['texto_original']) for e in entidades['MEDICAMENTO']]) + "\n"
        
    query += "\nAnalyze the case, provide differential diagnosis and management plan."
    return query
=======
RAG Processor - Lite & Complete Modes
=====================================
Lite: Only user documents (fast, low RAM)
Complete: UMLS + documents (heavy, requires ChromaDB UMLS)
"""

import os
import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

# ChromaDB
import chromadb
from sentence_transformers import SentenceTransformer

# Transformers (direct use, not langchain to avoid compatibility issues)
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import torch


class RAGMode(Enum):
    """RAG operation modes."""
    LITE = "lite"         # Only user documents (fast)
    COMPLETE = "complete" # UMLS + documents (heavy)


class LLMType(Enum):
    """LLM backend - Solo Llama2 via Ollama."""
    OLLAMA_LLAMA2 = "ollama_llama2"


@dataclass
class RAGResponse:
    """Response from RAG system."""
    answer: str
    sources: List[Dict[str, Any]]
    entities: List[Dict[str, Any]]
    llm_used: str
    mode: str


class RAGProcessor:
    """
    RAG Processor - Sistema de Recuperación Aumentada.
    
    Modos:
    - LITE: Solo busca en documentos subidos (rápido)
    - COMPLETE: Busca en UMLS + documentos (requiere ChromaDB UMLS)
    
    LLMs soportados:
    - Ollama (Phi, Llama2) - Requiere: ollama serve
    """
    
    # Configuración de LLM (solo Llama2 via Ollama)
    LLM_CONFIGS = {
        LLMType.OLLAMA_LLAMA2: {
            "type": "ollama",
            "model": "llama2",
            "url": "http://localhost:11434/api/generate",
            "description": "Llama2 via Ollama (~4GB)"
        }
    }
    
    # HuggingFace API token (set via UI or environment)
    hf_token: str = None
    
    def __init__(
        self,
        mode: RAGMode = RAGMode.LITE,
        chromadb_path: str = "Datasets/chromadb_umls",
        docs_chromadb_path: str = "Datasets/rag_documents",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        default_llm: LLMType = LLMType.OLLAMA_LLAMA2
    ):
        """
        Initialize RAG Processor.
        
        Args:
            mode: LITE (docs only) or COMPLETE (UMLS + docs)
            chromadb_path: Path to UMLS ChromaDB (only for COMPLETE mode)
            docs_chromadb_path: Path to documents ChromaDB (always loaded)
            embedding_model: Model for embeddings
            default_llm: Default LLM to use
        """
        self.mode = mode
        self.chromadb_path = chromadb_path
        self.docs_chromadb_path = docs_chromadb_path
        self.default_llm = default_llm
        
        # Initialize embeddings first
        print(f"⏳ Cargando embeddings...")
        self.embedder = SentenceTransformer(embedding_model)
        
        # Initialize ChromaDB collections based on mode
        self._init_collections()
        
        # LLM cache (lazy loading)
        self._llm_cache = {}
        self._tokenizer = None
        
        print(f"✅ RAGProcessor iniciado")
        print(f"   Modo: {mode.value.upper()}")
        print(f"   LLM: {default_llm.value}")
    
    def _init_collections(self):
        """Initialize ChromaDB collections based on mode."""
        
        # Always load documents collection (user uploads)
        os.makedirs(self.docs_chromadb_path, exist_ok=True)
        self.docs_client = chromadb.PersistentClient(path=self.docs_chromadb_path)
        self.docs_collection = self.docs_client.get_or_create_collection(
            name="rag_documents",
            metadata={"hnsw:space": "cosine"}
        )
        print(f"📄 Documentos: {self.docs_collection.count()} chunks")
        
        # Only load UMLS in COMPLETE mode
        if self.mode == RAGMode.COMPLETE:
            try:
                self.umls_client = chromadb.PersistentClient(path=self.chromadb_path)
                self.umls_collection = self.umls_client.get_collection("umls_concepts")
                print(f"📚 UMLS: {self.umls_collection.count():,} conceptos")
            except Exception as e:
                print(f"⚠️ UMLS no disponible: {e}")
                self.umls_collection = None
        else:
            self.umls_collection = None
            print("ℹ️ Modo LITE: UMLS no cargado")
    
    def add_document(self, text: str, metadata: dict = None) -> str:
        """
        Add a document chunk to the RAG collection.
        
        Args:
            text: Document text
            metadata: Optional metadata
            
        Returns:
            Document ID
        """
        doc_id = f"doc_{self.docs_collection.count() + 1}"
        embedding = self.embedder.encode([text])[0]
        
        self.docs_collection.add(
            documents=[text],
            embeddings=[embedding.tolist()],
            metadatas=[metadata or {}],
            ids=[doc_id]
        )
        
        return doc_id
    
    def search_documents(self, query: str, n_results: int = 5) -> List[Dict]:
        """Search in user documents collection."""
        
        if self.docs_collection.count() == 0:
            return []
        
        embedding = self.embedder.encode([query])[0]
        
        results = self.docs_collection.query(
            query_embeddings=[embedding.tolist()],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )
        
        formatted = []
        for i in range(len(results['documents'][0])):
            formatted.append({
                "content": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "score": 1 - results['distances'][0][i],
                "source": "Documentos"
            })
        
        return formatted
    
    def search_umls(self, query: str, n_results: int = 5) -> List[Dict]:
        """Search in UMLS collection (only in COMPLETE mode)."""
        
        if not self.umls_collection:
            return []
        
        embedding = self.embedder.encode([query])[0]
        
        results = self.umls_collection.query(
            query_embeddings=[embedding.tolist()],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )
        
        formatted = []
        for i in range(len(results['documents'][0])):
            formatted.append({
                "content": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "score": 1 - results['distances'][0][i],
                "source": "UMLS"
            })
        
        return formatted
    
    def search(self, query: str, n_results: int = 5) -> List[Dict]:
        """
        Search based on current mode.
        
        LITE: Only documents
        COMPLETE: UMLS + documents
        """
        doc_results = self.search_documents(query, n_results)
        
        if self.mode == RAGMode.COMPLETE:
            umls_results = self.search_umls(query, n_results)
            all_results = umls_results + doc_results
            all_results.sort(key=lambda x: x["score"], reverse=True)
            return all_results[:n_results * 2]
        
        return doc_results
    
    def _load_llm(self, llm_type: LLMType):
        """Load LLM with caching. Optimized for Apple M1."""
        
        if llm_type in self._llm_cache:
            return self._llm_cache[llm_type]
        
        config = self.LLM_CONFIGS[llm_type]
        
        # Detect best device: MPS (Mac), CUDA (NVIDIA), or CPU
        if torch.backends.mps.is_available():
            device = "mps"
            dtype = torch.float32  # MPS works better with float32
        elif torch.cuda.is_available():
            device = "cuda"
            dtype = torch.float16
        else:
            device = "cpu"
            dtype = torch.float32
        
        print(f"🔧 Usando dispositivo: {device}")
        
        if "adapter_path" in config:
            # Fine-tuned model with LoRA
            try:
                from peft import PeftModel
                
                base = AutoModelForCausalLM.from_pretrained(
                    config["base_model"],
                    torch_dtype=dtype,
                    device_map=device if device != "mps" else None,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True
                )
                
                if device == "mps":
                    base = base.to(device)
                
                llm = PeftModel.from_pretrained(base, config["adapter_path"])
                self._tokenizer = AutoTokenizer.from_pretrained(
                    config["adapter_path"],
                    trust_remote_code=True
                )
                
            except Exception as e:
                print(f"⚠️ Error cargando adapter: {e}")
                return self._load_llm(LLMType.SIMPLE)
        else:
            # Standard model via pipeline - optimized for M1
            llm = pipeline(
                "text-generation",
                model=config["model"],
                torch_dtype=dtype,
                device=device if device != "cpu" else -1,
                trust_remote_code=True,
                model_kwargs={"low_cpu_mem_usage": True}
            )
            self._tokenizer = llm.tokenizer
        
        self._llm_cache[llm_type] = llm
        print(f"✅ LLM cargado: {llm_type.value}")
        
        return llm
    
    def generate(self, query: str, context: List[Dict], llm_type: LLMType = None) -> str:
        """Generate response using LLM. Supports Ollama (fast) and HuggingFace."""
        
        llm_type = llm_type or self.default_llm
        config = self.LLM_CONFIGS[llm_type]
        
        # Build context from ChromaDB results
        context_text = "\n\n".join([
            f"[{c['source']}] {c['content'][:400]}"
            for c in context[:3]
        ])
        
        # Prompt
        prompt = f"""Eres un asistente médico. Responde basándote SOLO en el contexto dado.

CONTEXTO:
{context_text}

PREGUNTA: {query}

RESPUESTA:"""
        
        try:
            # HuggingFace Inference API (cloud)
            if config.get("type") == "hf_api":
                return self._generate_hf_api(prompt, config)
            
            # Ollama (HTTP request - fast!)
            if config.get("type") == "ollama":
                return self._generate_ollama(prompt, config)
            
            # HuggingFace local models
            llm = self._load_llm(llm_type)
            
            if config.get("type") == "adapter":
                # LoRA model
                inputs = self._tokenizer(prompt, return_tensors="pt")
                if hasattr(llm, 'device'):
                    inputs = {k: v.to(llm.device) for k, v in inputs.items()}
                
                outputs = llm.generate(
                    **inputs,
                    max_new_tokens=300,
                    temperature=0.3,
                    do_sample=True,
                    pad_token_id=self._tokenizer.eos_token_id
                )
                response = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
                response = response.split("RESPUESTA:")[-1].strip()
            else:
                # Pipeline model
                result = llm(
                    prompt,
                    max_new_tokens=300,
                    temperature=0.3,
                    do_sample=True,
                    pad_token_id=llm.tokenizer.eos_token_id
                )
                response = result[0]["generated_text"].split("RESPUESTA:")[-1].strip()
            
            return response
            
        except Exception as e:
            return f"Error generando respuesta: {str(e)}"
    
    def _generate_hf_api(self, prompt: str, config: dict) -> str:
        """Generate response using HuggingFace Inference API (cloud)."""
        
        if not self.hf_token:
            return "❌ Token de HuggingFace requerido. Ingresa tu token en el sidebar."
        
        try:
            response = requests.post(
                config["url"],
                headers={"Authorization": f"Bearer {self.hf_token}"},
                json={
                    "inputs": prompt,
                    "parameters": {
                        "max_new_tokens": 300,
                        "temperature": 0.3,
                        "return_full_text": False
                    }
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                if isinstance(result, list) and len(result) > 0:
                    return result[0].get("generated_text", "Sin respuesta")
                return str(result)
            elif response.status_code == 401:
                return "❌ Token inválido. Verifica tu token de HuggingFace."
            elif response.status_code == 503:
                return "⏳ Modelo cargando en HuggingFace. Intenta de nuevo en 30 segundos."
            else:
                return f"Error HF API: {response.status_code} - {response.text[:100]}"
                
        except requests.exceptions.Timeout:
            return "❌ Timeout: El servidor de HuggingFace tardó demasiado."
        except Exception as e:
            return f"Error HF API: {str(e)}"
    
    def _generate_ollama(self, prompt: str, config: dict) -> str:
        """Generate response using Ollama (HTTP request to localhost)."""
        
        try:
            response = requests.post(
                config["url"],
                json={
                    "model": config["model"],
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 300
                    }
                },
                timeout=180  # 3 minutos para primera carga
            )
            
            if response.status_code == 200:
                return response.json().get("response", "Sin respuesta")
            else:
                return f"Error Ollama: {response.status_code}"
                
        except requests.exceptions.ConnectionError:
            return "❌ Ollama no está corriendo. Ejecuta: ollama serve"
        except requests.exceptions.ReadTimeout:
            return "⏳ Timeout: Llama2 tardó demasiado. Intenta con una pregunta más corta."
        except Exception as e:
            return f"Error Ollama: {str(e)}"
    
    def query(self, question: str, llm_type: LLMType = None) -> RAGResponse:
        """
        Full RAG pipeline.
        
        Args:
            question: User question
            llm_type: LLM to use
            
        Returns:
            RAGResponse with answer and sources
        """
        llm_type = llm_type or self.default_llm
        
        # Search
        sources = self.search(question)
        
        # Generate
        if sources:
            answer = self.generate(question, sources, llm_type)
        else:
            answer = "No encontré información relevante en los documentos cargados."
        
        return RAGResponse(
            answer=answer,
            sources=sources,
            entities=[],
            llm_used=llm_type.value,
            mode=self.mode.value
        )
    
    def get_stats(self) -> Dict:
        """Get collection statistics."""
        return {
            "mode": self.mode.value,
            "documents": self.docs_collection.count(),
            "umls": self.umls_collection.count() if self.umls_collection else 0
        }
    
    def clear_documents(self):
        """Clear user documents collection."""
        self.docs_client.delete_collection("rag_documents")
        self.docs_collection = self.docs_client.create_collection(
            name="rag_documents",
            metadata={"hnsw:space": "cosine"}
        )
        print("🗑️ Documentos eliminados")
>>>>>>> 1153ffd7758bc340317c7e488255e2c36429ef08
