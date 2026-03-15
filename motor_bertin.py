"""
Motor BERTIN - Versión basada en dccuchile/bert-base-spanish-wwm-uncased
- 768 dimensiones densas
- Tokenización por palabras completas (sin conflictos de subword)
- Ideal para textos legales españoles
"""

from transformers import AutoTokenizer, AutoModel
import mysql.connector
import pandas as pd
import pickle
import numpy as np
import torch
import os

class MotorBERTIN:
    def __init__(self, nombre="bertin_oposiciones"):
        self.nombre = nombre
        self.conexion = None
        self.documentos = []
        self.metadata = []
        self.embeddings = None
        self.ruta_cache = f"./cache_{nombre}"
        
        if not os.path.exists(self.ruta_cache):
            os.makedirs(self.ruta_cache)
        
        print("🔄 Cargando modelo BERTIN (dccuchile/bert-base-spanish-wwm-uncased)...")
        self.tokenizer = AutoTokenizer.from_pretrained("dccuchile/bert-base-spanish-wwm-uncased")
        self.model = AutoModel.from_pretrained("dccuchile/bert-base-spanish-wwm-uncased")
        self.dimension = 768
        print(f"✅ Modelo listo! Dimensiones: {self.dimension}")
    
    def conectar_mysql(self, host, user, password, database):
        try:
            self.conexion = mysql.connector.connect(
                host=host,
                user=user,
                password=password,
                database=database
            )
            print(f"✅ Conectado a {database}")
            return True
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
    
    def cargar_constitucion(self):
        """Carga artículos de la Constitución"""
        if not self.conexion:
            print("❌ No hay conexión")
            return False
        
        query = """
            SELECT cons_id, cons_articulo, cons_punto, cons_name as titulo, cons_texto
            FROM opouj_wp_constitucion
            WHERE cons_texto IS NOT NULL AND cons_texto != ''
        """
        df = pd.read_sql(query, self.conexion)
        
        for _, row in df.iterrows():
            # Texto completo del artículo
            texto = f"Artículo {row['cons_articulo']}"
            if row['cons_punto'] and pd.notna(row['cons_punto']):
                texto += f".{int(row['cons_punto'])}"
            texto += f" {row['titulo'] or ''}. {row['cons_texto']}"
            
            self.documentos.append(texto)
            self.metadata.append({
                'id': row['cons_id'],
                'articulo': str(row['cons_articulo']),
                'punto': str(row['cons_punto']) if pd.notna(row['cons_punto']) else '',
                'titulo': row['titulo'] or '',
                'tipo': 'constitucion',
                'texto_corto': row['cons_texto'][:200] + '...'
            })
        
        print(f"📦 Cargados {len(self.documentos)} artículos")
        return True
    
    def _encode_batch(self, textos, batch_size=32):
        """Codifica textos por lotes para no saturar memoria"""
        embeddings = []
        
        for i in range(0, len(textos), batch_size):
            batch = textos[i:i+batch_size]
            inputs = self.tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=512)
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                # Usar la media de los tokens como embedding
                batch_embeddings = outputs.last_hidden_state.mean(dim=1).numpy()
                embeddings.append(batch_embeddings)
            
            print(f"   Procesado lote {i//batch_size + 1}/{(len(textos)-1)//batch_size + 1}")
        
        return np.vstack(embeddings)
    
    def indexar(self):
        """Genera embeddings para todos los documentos"""
        if not self.documentos:
            print("❌ No hay documentos")
            return False
        
        print(f"\n🧠 Indexando {len(self.documentos)} documentos con BERTIN...")
        print(f"   Dimensiones de embedding: {self.dimension}")
        
        self.embeddings = self._encode_batch(self.documentos)
        
        # Guardar caché
        self._guardar_cache()
        
        print(f"\n📊 ESTADÍSTICAS:")
        print(f"   Documentos indexados: {len(self.documentos)}")
        print(f"   Shape embeddings: {self.embeddings.shape}")
        
        return True
    
    def _guardar_cache(self):
        archivo = os.path.join(self.ruta_cache, 'embeddings.pkl')
        with open(archivo, 'wb') as f:
            pickle.dump({
                'documentos': self.documentos,
                'metadata': self.metadata,
                'embeddings': self.embeddings
            }, f)
        print(f"💾 Caché guardado en {archivo}")
    
    def cargar_cache(self):
        archivo = os.path.join(self.ruta_cache, 'embeddings.pkl')
        if not os.path.exists(archivo):
            return False
        
        with open(archivo, 'rb') as f:
            data = pickle.load(f)
            self.documentos = data['documentos']
            self.metadata = data['metadata']
            self.embeddings = data['embeddings']
        
        print(f"📂 Caché cargado: {len(self.documentos)} documentos")
        return True
    
    def buscar(self, consulta, top_k=5):
        """Búsqueda semántica con BERTIN"""
        print(f"\n🔍 BÚSQUEDA: '{consulta}'")
        print("="*60)
        
        # Codificar consulta
        inputs = self.tokenizer([consulta], return_tensors="pt", padding=True, truncation=True, max_length=512)
        with torch.no_grad():
            emb_consulta = self.model(**inputs).last_hidden_state.mean(dim=1).numpy()[0]
        
        # Calcular similitudes (coseno)
        similitudes = []
        for doc_emb in self.embeddings:
            sim = np.dot(emb_consulta, doc_emb) / (np.linalg.norm(emb_consulta) * np.linalg.norm(doc_emb))
            similitudes.append(sim)
        
        similitudes = np.array(similitudes)
        top_indices = np.argsort(similitudes)[::-1][:top_k]
        
        print(f"\n📊 TOP {len(top_indices)} RESULTADOS:")
        for i, idx in enumerate(top_indices, 1):
            meta = self.metadata[idx]
            sim = similitudes[idx]
            
            print(f"\n{i}. Artículo {meta['articulo']} - {meta['titulo']}")
            print(f"   Similitud: {sim:.4f}")
            print(f"   📝 {meta['texto_corto']}")

# ============================================
# PRUEBA
# ============================================
if __name__ == "__main__":
    motor = MotorBERTIN()
    
    # Conectar
    motor.conectar_mysql(
        host='PMYSQL139.dns-servicio.com',
        user='wordpress_6f',
        password='Asesorbd2017?',
        database='7973694_opoujier'
    )
    
    # Cargar datos (desde caché o BD)
    if not motor.cargar_cache():
        motor.cargar_constitucion()
        motor.indexar()
    
    # Búsquedas de prueba
    while True:
        consulta = input("\n❓ Pregunta (o 'salir'): ")
        if consulta.lower() == 'salir':
            break
        motor.buscar(consulta, top_k=5)