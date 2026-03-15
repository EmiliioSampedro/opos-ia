"""
MOTOR SPARSE - VERSIÓN LIMPIA Y FUNCIONAL
"""

from sentence_transformers import SparseEncoder
import mysql.connector
import pandas as pd
import pickle
import numpy as np
import os
import re

class MotorSparseOposiciones:
    def __init__(self, nombre="sparse_oposiciones"):
        self.nombre = nombre
        self.conexion = None
        self.documentos = []
        self.metadata = []
        self.embeddings = None
        self.ruta_cache = f"./cache_{nombre}"
        
        if not os.path.exists(self.ruta_cache):
            os.makedirs(self.ruta_cache)
        
        print("🔄 Cargando modelo...")
        self.modelo = SparseEncoder("opensearch-project/opensearch-neural-sparse-encoding-v2-distill", device='cpu')
        print("✅ Modelo listo")
    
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
        if not self.conexion:
            return False
        
        query = """
            SELECT cons_articulo, cons_punto, cons_name as titulo, cons_texto 
            FROM opouj_wp_constitucion 
            WHERE cons_texto IS NOT NULL
        """
        df = pd.read_sql(query, self.conexion)
        
        for _, row in df.iterrows():
            texto = f"Artículo {row['cons_articulo']}"
            if row['cons_punto']:
                texto += f".{row['cons_punto']}"
            texto += f" {row['titulo'] or ''}. {row['cons_texto']}"
            
            self.documentos.append(texto)
            self.metadata.append({
                'articulo': str(row['cons_articulo']),
                'punto': str(row['cons_punto']) if row['cons_punto'] else '',
                'titulo': row['titulo'] or '',
                'tipo': 'constitucion',
                'texto_corto': row['cons_texto'][:200] + '...'
            })
        
        print(f"📦 Cargados {len(self.documentos)} artículos")
        return True
        
    def cargar_reglamento_congreso(self):
        """Carga el Reglamento del Congreso"""
        if not self.conexion:
            return False
    
        query = """
            SELECT art_articulo, art_punto, art_idea as titulo, art_texto 
            FROM opouj_wp_articulos_reglamento 
            WHERE art_texto IS NOT NULL
            ORDER BY art_articulo, art_punto
        """
        df = pd.read_sql(query, self.conexion)
    
        for _, row in df.iterrows():
            texto = f"Reglamento Congreso Artículo {row['art_articulo']}"
            if row['art_punto']:
                texto += f".{row['art_punto']}"
            texto += f" {row['titulo'] or ''}. {row['art_texto']}"
        
            self.documentos.append(texto)
            self.metadata.append({
                'articulo': str(row['art_articulo']),
                'punto': str(row['art_punto']) if row['art_punto'] else '',
                'titulo': row['titulo'] or '',
                'tipo': 'reglamento_congreso',
                'texto_corto': row['art_texto'][:200] + '...'
            })
    
        print(f"📦 Cargados {len(df)} artículos del Reglamento del Congreso")
        return True

    def cargar_reglamento_senado(self):
        """Carga el Reglamento del Senado"""
        if not self.conexion:
            return False
    
        query = """
            SELECT art_articulo, art_punto, art_idea as titulo, art_texto 
            FROM opouj_wp_articulos_regSenado 
            WHERE art_texto IS NOT NULL
            ORDER BY art_articulo, art_punto
        """
        df = pd.read_sql(query, self.conexion)
    
        for _, row in df.iterrows():
            texto = f"Reglamento Senado Artículo {row['art_articulo']}"
            if row['art_punto']:
                texto += f".{row['art_punto']}"
            texto += f" {row['titulo'] or ''}. {row['art_texto']}"
        
            self.documentos.append(texto)
            self.metadata.append({
                'articulo': str(row['art_articulo']),
                'punto': str(row['art_punto']) if row['art_punto'] else '',
                'titulo': row['titulo'] or '',
                'tipo': 'reglamento_senado',
                'texto_corto': row['art_texto'][:200] + '...'
            })
    
        print(f"📦 Cargados {len(df)} artículos del Reglamento del Senado")
        return True

    def cargar_ley_igualdad(self):
        """Carga la Ley Orgánica 3/2007 para la igualdad efectiva"""
        if not self.conexion:
            return False
    
        query = """
            SELECT art_articulo, art_idea as titulo, art_texto 
            FROM opouj_wp_igualdad 
            WHERE art_texto IS NOT NULL
            ORDER BY art_articulo
        """
        df = pd.read_sql(query, self.conexion)
    
        for _, row in df.iterrows():
            texto = f"Ley Igualdad Artículo {row['art_articulo']}. {row['titulo'] or ''}. {row['art_texto']}"
        
            self.documentos.append(texto)
            self.metadata.append({
                'articulo': str(row['art_articulo']),
                'titulo': row['titulo'] or '',
                'tipo': 'ley_igualdad',
                'texto_corto': row['art_texto'][:200] + '...'
            })
    
        print(f"📦 Cargados {len(df)} artículos de la Ley de Igualdad")
        return True
    
    def indexar(self, max_active_dims=64):
        if not self.documentos:
            return False
        
        print(f"\n🧠 Indexando {len(self.documentos)} documentos...")
        self.embeddings = self.modelo.encode(
            self.documentos, 
            max_active_dims=max_active_dims,
            show_progress_bar=True
        )
        
        with open(os.path.join(self.ruta_cache, 'embeddings.pkl'), 'wb') as f:
            pickle.dump({
                'documentos': self.documentos,
                'metadata': self.metadata,
                'embeddings': self.embeddings
            }, f)
        print("✅ Indexación completa")
        return True
    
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
    
    def buscar(self, consulta, top_k=5, 
        aplicar_pesos=True, aplicar_frases=True, aplicar_filtro=True):
        """Búsqueda con pesos especiales para igualdad"""
        
        if not consulta:
            return []
        
        consulta_lower = consulta.lower()
        print(f"\n🔍 BÚSQUEDA: '{consulta}'")
        print("="*60)
        
        # Generar embedding de consulta
        emb = self.modelo.encode([consulta])[0]
        if emb.is_sparse:
            emb = emb.to_dense().numpy()
        else:
            emb = emb.numpy() if hasattr(emb, 'numpy') else np.array(emb)
        
        # Preparar embeddings de documentos
        if hasattr(self.embeddings, 'is_sparse') and self.embeddings.is_sparse:
            docs = self.embeddings.to_dense().numpy()
        elif hasattr(self.embeddings, 'numpy'):
            docs = self.embeddings.numpy()
        else:
            docs = self.embeddings
        
        # 🔥 PARCHE: Verificar que docs no es None
        if docs is None:
            print("   ⚠️ docs es None, no se puede calcular similitud")
            return []
        
        # Calcular similitudes
        sims = emb @ docs.T
        
        # ============================================
        # APLICAR PESOS ESPECIALES
        # ============================================
        print("\n⚖️ APLICANDO PESOS ESPECIALES:")
        
        # Pesos por tipo de fuente
        pesos_fuente = {
            'constitucion': 3.0,      # La Constitución manda
            'ley_igualdad': 1.3,       # Ley de Igualdad relevante
            'reglamento_congreso': 1.0,
            'reglamento_senado': 1.0
        }
        
        for i, meta in enumerate(self.metadata):
            tipo = meta.get('tipo', 'desconocido')
            if tipo in pesos_fuente:
                sims[i] *= pesos_fuente[tipo]
                if pesos_fuente[tipo] != 1.0:
                    print(f"   • {tipo} (Art. {meta.get('articulo', '')}) x{pesos_fuente[tipo]}")
            
            # Bonus específico para "igualdad"
            if 'igualdad' in consulta_lower:
                if tipo == 'constitucion' and meta.get('articulo') in ['9', '14']:
                    sims[i] *= 2.0
                    print(f"   ⭐ Art. {meta.get('articulo')} (Constitución) x2.0 (igualdad)")
                elif tipo == 'ley_igualdad':
                    sims[i] *= 1.8  # Bonus para toda la ley
                    print(f"   📙 Bonus x1.3 para Ley Igualdad (Art. {meta.get('articulo')})")
        
        # Obtener top resultados
        top_indices = np.argsort(sims)[::-1][:top_k]
        
        resultados = []
        for idx in top_indices:
            resultados.append({
                'indice': int(idx),
                'puntuacion': float(sims[idx]),
                'metadata': self.metadata[idx]
            })
        
        print(f"\n📊 {len(resultados)} resultados")
        return resultados
    
    def buscar_por_tipo(self, consulta, tipos, top_k=5):
        """
        Busca SOLO en documentos de los tipos especificados.
        tipos: lista de strings, ej: ['ley_igualdad', 'constitucion']
        """
        if not consulta:
            return []
        
        print(f"\n🔍 BÚSQUEDA ESPECÍFICA en tipos {tipos}: '{consulta}'")
        print("="*60)
        
        # Generar embedding de consulta
        emb = self.modelo.encode([consulta])[0]
        if emb.is_sparse:
            emb = emb.to_dense().numpy()
        else:
            emb = emb.numpy() if hasattr(emb, 'numpy') else np.array(emb)
        
        # Filtrar índices por tipo
        indices_filtrados = []
        for i, meta in enumerate(self.metadata):
            if meta.get('tipo') in tipos:
                indices_filtrados.append(i)
        
        print(f"   📌 Documentos encontrados del tipo solicitado: {len(indices_filtrados)}")
        
        if not indices_filtrados:
            return []
        
        # Preparar embeddings solo de esos documentos
        if hasattr(self.embeddings, 'is_sparse') and self.embeddings.is_sparse:
            docs = self.embeddings.to_dense().numpy()[indices_filtrados]
        elif hasattr(self.embeddings, 'numpy'):
            docs = self.embeddings.numpy()[indices_filtrados]
        else:
            docs = self.embeddings[indices_filtrados]
        
        # 🔥 PARCHE: Verificar que docs no es None
        if docs is None:
            print("   ⚠️ docs es None, no se puede calcular similitud")
            return []
        
        # Calcular similitudes solo con esos documentos
        sims = emb @ docs.T
        
        # Aplicar pesos especiales (los mismos que en buscar normal)
        print("\n⚖️ APLICANDO PESOS ESPECIALES:")
        for i, idx_real in enumerate(indices_filtrados):
            meta = self.metadata[idx_real]
            tipo = meta.get('tipo', 'desconocido')
            
            if tipo == 'constitucion':
                sims[i] *= 1.2
                print(f"   • {tipo} (Art. {meta.get('articulo', '')}) x1.5")
            elif tipo == 'ley_igualdad':
                sims[i] *= 1.3
                print(f"   • {tipo} (Art. {meta.get('articulo', '')}) x1.3")
            
            # Bonus específico para "igualdad" en artículos clave
            if 'igualdad' in consulta.lower():
                if tipo == 'constitucion' and meta.get('articulo') in ['9', '14']:
                    sims[i] *= 2.0
                    print(f"   ⭐ Art. {meta.get('articulo')} (Constitución) x2.0 (igualdad)")
        
        # Obtener top resultados
        top_indices_locales = np.argsort(sims)[::-1][:top_k]
        
        resultados = []
        for idx_local in top_indices_locales:
            idx_real = indices_filtrados[idx_local]
            resultados.append({
                'indice': int(idx_real),
                'puntuacion': float(sims[idx_local]),
                'metadata': self.metadata[idx_real]
            })
        
        print(f"\n📊 {len(resultados)} resultados")
        return resultados