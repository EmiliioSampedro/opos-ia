"""
MOTOR SPARSE UNIFICADO - VERSIÓN FINAL CON TODAS LAS CORRECCIONES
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
        
        # Palabras ruido (las que no queremos en ningún sitio)
        self.palabras_ruido = {
            'mexico', 'méxico', 'mexican', 'argentina', 'chile', 'peru', 'colombia',
            'spanish', 'english', 'french', 'german', 'italian',
            'priest', 'church', 'god', 'jesus', 'bible',
            'house', 'car', 'coche', 'word', 'who', 'what',
            'mexican', 'argentinian', 'chilean', 'colombian',
            'brazil', 'brazilian', 'venezuela', 'venezuelan',
            'cuba', 'cuban', 'uruguay', 'paraguay', 'bolivia'
        }
        
        # FRASES ESPECIALES (peso extra cuando aparecen completas)
        self.frases_especiales = {
            'defensor del pueblo': 5.0,
            'libertad de expresión': 6.0,  # AHORA SÍ 6.0
            'libertad de expresion': 6.0,
            'tribunal constitucional': 5.0,
            'cortes generales': 4.0,
            'derechos fundamentales': 4.0
        }
        
        # PESOS PARA TOKENS ESPECÍFICOS
        self.pesos_tokens = {
            'ex': 3.0,
            '##pres': 3.0,
            '##ion': 3.0,
            'li': 3.0,
            '##bert': 3.0,
            'def': 3.0,
            'pueblo': 3.0,
        }
        
        # TOKENS A PENALIZAR
        self.tokens_penalizar = {
            '##pres': 0.2,
            '##bert': 0.2,
            '##ad': 0.1,
            'li': 0.3,
        }
        
        # TOKENS PARA ELIMINACIÓN NUCLEAR
        self.tokens_nucleares = [
            'spanish', 'english', 'french', 'german', 'italian',
            'mexico', 'mexican', 'argentina', 'chile', 'peru', 'colombia',
            'priest', 'church', 'god', 'jesus', 'bible', 'catholic',
            'casa', 'house', 'car', 'coche', 'word', 'who', 'what',
            'political', 'education', 'theory', 'doctrine', 'colonial',
            'cuba', 'cuban', 'venezuela', 'brazil', 'uruguay', 'paraguay',
            'bolivia', 'ecuador', 'guatemala', 'honduras', 'nicaragua'
        ]
        
        if not os.path.exists(self.ruta_cache):
            os.makedirs(self.ruta_cache)
        
        print("🔄 Cargando modelo...")
        self.modelo = SparseEncoder("naver/splade-v3", device='cpu')
        print("✅ Modelo listo")
    
    def _limpiar_texto(self, texto):
        """Limpia documentos eliminando palabras ruido"""
        texto_limpio = texto.lower()
        for palabra in self.palabras_ruido:
            patron = r'\b' + re.escape(palabra) + r'\b'
            texto_limpio = re.sub(patron, ' ', texto_limpio)
        texto_limpio = re.sub(r'\s+', ' ', texto_limpio).strip()
        return texto_limpio
    
    def _limpiar_consulta(self, consulta):
        """Limpia la consulta eliminando palabras ruido ANTES de procesarla"""
        consulta_limpia = consulta.lower()
        palabras_eliminadas = []
        
        for palabra in self.palabras_ruido:
            patron = r'\b' + re.escape(palabra) + r'\b'
            if re.search(patron, consulta_limpia):
                palabras_eliminadas.append(palabra)
                consulta_limpia = re.sub(patron, '', consulta_limpia)
        
        consulta_limpia = re.sub(r'\s+', ' ', consulta_limpia).strip()
        
        if palabras_eliminadas:
            print(f"🧹 Consulta limpiada: eliminadas {', '.join(palabras_eliminadas)}")
            if consulta_limpia != consulta.lower():
                print(f"   → '{consulta}' → '{consulta_limpia}'")
        
        return consulta_limpia if consulta_limpia else consulta.lower()
    
    def _aplicar_pesos_consulta(self, emb_numpy, consulta):
        """Aplica pesos especiales a los tokens según la consulta"""
        consulta_lower = consulta.lower()
        
        # Detectar si hay frases especiales
        frase_detectada = None
        peso_frase = 1.0
        for frase, peso in self.frases_especiales.items():
            if frase in consulta_lower:
                frase_detectada = frase
                peso_frase = peso
                print(f"\n⚡ FRASE DETECTADA: '{frase}' (peso x{peso_frase})")
                break
        
        # ===== APLICAR PESOS DE TOKENS (multiplicados por peso de frase) =====
        print("\n🔧 APLICANDO PESOS DE TOKENS:")
        for token, factor in self.pesos_tokens.items():
            token_id = self.modelo.tokenizer.convert_tokens_to_ids(token)
            if token_id < len(emb_numpy) and emb_numpy[token_id] > 0:
                valor_original = emb_numpy[token_id]
                emb_numpy[token_id] *= (factor * peso_frase)
                print(f"   • {token}: {valor_original:.2f} → {emb_numpy[token_id]:.2f} (x{factor} * x{peso_frase} = x{factor * peso_frase})")
        
        # ===== PENALIZAR TOKENS PROBLEMÁTICOS =====
        print("\n⚠️ PENALIZANDO TOKENS PROBLEMÁTICOS:")
        for token, penalizacion in self.tokens_penalizar.items():
            token_id = self.modelo.tokenizer.convert_tokens_to_ids(token)
            if token_id < len(emb_numpy) and emb_numpy[token_id] > 0:
                # Verificar contexto seguro
                en_contexto = False
                if token == '##pres' and ('ex' in consulta_lower or 'expres' in consulta_lower):
                    en_contexto = True
                elif token == '##bert' and ('li' in consulta_lower or 'libertad' in consulta_lower):
                    en_contexto = True
                
                if not en_contexto:
                    valor_original = emb_numpy[token_id]
                    emb_numpy[token_id] *= penalizacion
                    print(f"   • {token}: {valor_original:.2f} → {emb_numpy[token_id]:.2f} (x{penalizacion})")
        
        # ===== ELIMINACIÓN NUCLEAR =====
        eliminados = []
        for token in self.tokens_nucleares:
            token_id = self.modelo.tokenizer.convert_tokens_to_ids(token)
            if token_id < len(emb_numpy) and emb_numpy[token_id] > 0:
                eliminados.append(f"{token}({emb_numpy[token_id]:.2f})")
                emb_numpy[token_id] = 0
        
        if eliminados:
            print(f"\n💣 ELIMINACIÓN NUCLEAR: {', '.join(eliminados[:10])}")
            if len(eliminados) > 10:
                print(f"   ... y {len(eliminados)-10} más")
        
        return emb_numpy, frase_detectada
    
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
            
            texto_limpio = self._limpiar_texto(texto)
            self.documentos.append(texto_limpio)
            self.metadata.append({
                'articulo': str(row['cons_articulo']),
                'punto': str(row['cons_punto']) if row['cons_punto'] else '',
                'titulo': row['titulo'] or '',
                'texto_corto': row['cons_texto'][:200] + '...'
            })
        
        print(f"📦 Cargados {len(self.documentos)} artículos")
        return True
    
    def indexar(self, max_active_dims=64):
        if not self.documentos:
            return False
        
        print(f"\n🧠 Indexando {len(self.documentos)} documentos...")
        print(f"   Cada documento será ~{max_active_dims} palabras clave\n")
        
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
    
    def buscar(self, consulta, top_k=5):
        # Limpiar consulta ANTES de procesar
        consulta = self._limpiar_consulta(consulta)
        
        print(f"\n🔍 BÚSQUEDA: '{consulta}'")
        print("="*60)
        
        # Generar embedding de consulta
        emb = self.modelo.encode([consulta], max_active_dims=32)[0]
        
        # Convertir tensor a numpy
        if emb.is_sparse:
            emb = emb.to_dense().numpy()
        else:
            emb = emb.numpy() if hasattr(emb, 'numpy') else np.array(emb)
        
        # APLICAR PESOS Y ELIMINACIÓN NUCLEAR
        emb, frase_detectada = self._aplicar_pesos_consulta(emb, consulta)
        
        # Mostrar expansión de la consulta
        print("\n📌 EXPANSIÓN DE LA CONSULTA (resultado final):")
        indices_activos = np.where(emb > 0)[0]
        valores_activos = emb[indices_activos]
        orden = np.argsort(valores_activos)[::-1]
        
        for idx in orden[:15]:
            token_id = indices_activos[idx]
            palabra = self.modelo.tokenizer.decode([token_id])
            print(f"   {palabra}: {valores_activos[idx]:.2f}")
        
        # Preparar embeddings de documentos
        if hasattr(self.embeddings, 'numpy'):
            embeddings_np = self.embeddings.numpy()
        else:
            embeddings_np = self.embeddings
        
        # Calcular similitudes
        sims = emb @ embeddings_np.T
        top_indices = np.argsort(sims)[::-1][:top_k]
        
        print(f"\n📊 TOP {top_k} RESULTADOS:")
        for i, idx in enumerate(top_indices, 1):
            meta = self.metadata[idx]
            sim = sims[idx]
            
            # Bonus si el documento contiene la frase detectada
            if frase_detectada and frase_detectada in self.documentos[idx].lower():
                sim *= 1.3
                print(f"\n{i}. Artículo {meta['articulo']} - {meta['titulo']} ⚡ (CONTIENE LA FRASE)")
                print(f"   Similitud con bonus: {sim:.3f}")
            else:
                print(f"\n{i}. Artículo {meta['articulo']} - {meta['titulo']}")
                print(f"   Similitud: {sim:.3f}")
            
            # Coincidencias específicas
            inter = emb * embeddings_np[idx]
            inter_indices = np.where(inter > 0)[0]
            inter_valores = inter[inter_indices]
            inter_orden = np.argsort(inter_valores)[::-1]
            
            print(f"   🔍 COINCIDEN EN:")
            for j in inter_orden[:5]:
                token_id = inter_indices[j]
                palabra = self.modelo.tokenizer.decode([token_id])
                print(f"      • {palabra} ({inter_valores[j]:.2f})")