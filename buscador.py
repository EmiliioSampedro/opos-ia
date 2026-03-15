"""
MOTOR SEMÁNTICO PROFESIONAL v6.0 - CON ALMACENAMIENTO EN BD
"""

import mysql.connector
import pandas as pd
import numpy as np
import pickle
import os
import re
import json
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

class MotorSemantico:
    """Clase principal que maneja toda la lógica semántica"""
    
    def __init__(self, nombre="motor_oposiciones"):
        self.nombre = nombre
        self.conexion = None
        self.modelo = None
        
        # Datos indexados
        self.documentos = []      # Textos originales
        self.embeddings = None    # Vectores semánticos
        self.metadata = []         # Información adicional
        self.indices = {}          # Índices para búsqueda rápida
        
        # Configuración
        self.ruta_cache = f"./cache_{nombre}"
        if not os.path.exists(self.ruta_cache):
            os.makedirs(self.ruta_cache)
    
    # ============================================
    # PARTE 1: INICIALIZACIÓN
    # ============================================
    
    def inicializar_modelo(self, modelo='paraphrase-multilingual-MiniLM-L12-v2'):
        """Carga el modelo de IA (solo una vez)"""
        print(f"🔄 Cargando modelo semántico: {modelo}")
        self.modelo = SentenceTransformer(modelo)
        print("✅ Modelo listo!")
        return self
    
    # ============================================
    # PARTE 2: CONEXIÓN A DATOS
    # ============================================
    
    def conectar_mysql(self, host, user, password, database):
        """Conecta a base de datos MySQL"""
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
    
    def cargar_tabla_constitucion(self, tabla='opouj_wp_constitucion'):
        """Carga los artículos de la constitución"""
        if not self.conexion:
            print("❌ No hay conexión a BD")
            return False
        
        query = f"""
            SELECT cons_id, cons_articulo, cons_punto, cons_name as cons_titulo, cons_texto, cons_tema
            FROM {tabla}
            WHERE cons_texto IS NOT NULL AND cons_texto != ''
            ORDER BY cons_articulo, cons_punto
        """
        df = pd.read_sql(query, self.conexion)
        
        # Procesar cada artículo
        for _, row in df.iterrows():
            # Crear texto enriquecido para búsqueda
            texto_busqueda = f"Artículo {row['cons_articulo']}"
            if row['cons_punto']:
                texto_busqueda += f".{row['cons_punto']}"
            texto_busqueda += f" {row['cons_titulo'] or ''}. {row['cons_texto']}"
            
            # Guardar documento
            self.documentos.append(texto_busqueda)
            
            # Guardar metadata
            self.metadata.append({
                'id': row['cons_id'],
                'articulo': row['cons_articulo'],
                'punto': row['cons_punto'],
                'titulo': row['cons_titulo'] or '',
                'tema': row['cons_tema'],
                'tipo': 'constitucion',
                'texto_corto': row['cons_texto'][:200] + '...' if row['cons_texto'] else ''
            })
        
        print(f"📦 Cargados {len(self.documentos)} artículos")
        return True
    
    # ============================================
    # PARTE 3: INDEXACIÓN SEMÁNTICA
    # ============================================
    
    def indexar(self, guardar_cache=True):
        """Convierte todos los documentos a vectores semánticos"""
        if not self.modelo:
            print("❌ Inicializa el modelo primero")
            return False
        
        if not self.documentos:
            print("❌ No hay documentos cargados")
            return False
        
        print(f"\n🧠 Indexando {len(self.documentos)} documentos...")
        
        # Generar embeddings por lotes
        batch_size = 32
        embeddings_list = []
        
        for i in range(0, len(self.documentos), batch_size):
            batch = self.documentos[i:i+batch_size]
            batch_embeddings = self.modelo.encode(batch, show_progress_bar=False)
            embeddings_list.append(batch_embeddings)
            print(f"   Procesado lote {i//batch_size + 1}/{(len(self.documentos)-1)//batch_size + 1}")
        
        self.embeddings = np.vstack(embeddings_list)
        
        # Crear índices
        self._crear_indices()
        
        # Guardar en caché
        if guardar_cache:
            self._guardar_cache()
        
        print(f"✅ Indexación completa: {len(self.embeddings)} vectores")
        return True
    
    def _crear_indices(self):
        """Crea índices para búsqueda rápida"""
        self.indices['por_tipo'] = {}
        for i, meta in enumerate(self.metadata):
            tipo = meta.get('tipo', 'desconocido')
            if tipo not in self.indices['por_tipo']:
                self.indices['por_tipo'][tipo] = []
            self.indices['por_tipo'][tipo].append(i)
        
        self.indices['por_articulo'] = {}
        for i, meta in enumerate(self.metadata):
            if meta.get('tipo') == 'constitucion':
                art = meta.get('articulo')
                if art not in self.indices['por_articulo']:
                    self.indices['por_articulo'][art] = []
                self.indices['por_articulo'][art].append(i)
    
    def _guardar_cache(self):
        """Guarda el índice en disco"""
        archivo = os.path.join(self.ruta_cache, 'index_completo.pkl')
        with open(archivo, 'wb') as f:
            pickle.dump({
                'documentos': self.documentos,
                'embeddings': self.embeddings,
                'metadata': self.metadata,
                'indices': self.indices
            }, f)
        print(f"💾 Caché guardado en {archivo}")
    
    def cargar_cache(self):
        """Carga el índice desde disco"""
        archivo = os.path.join(self.ruta_cache, 'index_completo.pkl')
        if not os.path.exists(archivo):
            return False
        
        with open(archivo, 'rb') as f:
            data = pickle.load(f)
            self.documentos = data['documentos']
            self.embeddings = data['embeddings']
            self.metadata = data['metadata']
            self.indices = data['indices']
        
        print(f"📂 Caché cargado: {len(self.documentos)} documentos")
        return True
    
    # ============================================
    # PARTE 4: ALMACENAMIENTO EN BASE DE DATOS
    # ============================================
    
    def guardar_embeddings_en_bd(self):
        """Guarda los embeddings en MySQL"""
        if not self.conexion:
            print("❌ No hay conexión a BD")
            return False
        
        if self.embeddings is None or len(self.embeddings) == 0:
            print("❌ No hay embeddings para guardar")
            return False
        
        print(f"\n💾 Guardando {len(self.embeddings)} embeddings en BD...")
        cursor = self.conexion.cursor()
        
        # Limpiar embeddings antiguos
        cursor.execute("DELETE FROM opouj_embeddings WHERE tipo = 'constitucion'")
        
        # Insertar cada embedding
        for i, (doc, meta, emb) in enumerate(zip(self.documentos, self.metadata, self.embeddings)):
            # Serializar embedding a bytes
            emb_bytes = pickle.dumps(emb)
            
            documento_id = meta.get('id', i)
            articulo = meta.get('articulo', '')
            punto = meta.get('punto')
            titulo = meta.get('titulo', '')
            
            # Si punto es None, lo guardamos como NULL
            if punto is None or (isinstance(punto, float) and np.isnan(punto)):
                punto = None
            
            sql = """
                INSERT INTO opouj_embeddings 
                (documento_id, tipo, articulo, punto, titulo, texto, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            values = (
                documento_id,
                'constitucion',
                str(articulo) if articulo else None,
                punto,
                str(titulo) if titulo else None,
                doc[:500],
                emb_bytes
            )
            
            cursor.execute(sql, values)
            
            if i % 50 == 0 and i > 0:
                print(f"   Guardados {i}/{len(self.embeddings)} embeddings...")
        
        self.conexion.commit()
        print(f"✅ {len(self.embeddings)} embeddings guardados en BD")
        return True
    
    def cargar_embeddings_desde_bd(self):
        """Carga los embeddings desde MySQL"""
        if not self.conexion:
            print("❌ No hay conexión a BD")
            return False
        
        print(f"\n📂 Cargando embeddings desde BD...")
        cursor = self.conexion.cursor(dictionary=True)
        
        cursor.execute("""
            SELECT documento_id, tipo, articulo, punto, titulo, texto, embedding
            FROM opouj_embeddings
            WHERE tipo = 'constitucion'
            ORDER BY id
        """)
        
        registros = cursor.fetchall()
        
        if not registros:
            print("📭 No hay embeddings en BD")
            return False
        
        self.documentos = []
        self.metadata = []
        embeddings_list = []
        
        for reg in registros:
            # Deserializar embedding
            emb = pickle.loads(reg['embedding'])
            embeddings_list.append(emb)
            
            # Reconstruir metadata
            self.metadata.append({
                'id': reg['documento_id'],
                'tipo': reg['tipo'],
                'articulo': reg['articulo'],
                'punto': reg['punto'],
                'titulo': reg['titulo'] or '',
                'texto_corto': reg['texto'] or ''
            })
            
            self.documentos.append(reg['texto'] or '')
        
        self.embeddings = np.array(embeddings_list)
        self._crear_indices()
        
        print(f"✅ Cargados {len(self.embeddings)} embeddings desde BD")
        return True
    
    # ============================================
    # PARTE 5: BÚSQUEDA SEMÁNTICA
    # ============================================
    
    def buscar(self, consulta, top_k=10, filtros=None):
        """Búsqueda semántica"""
        if self.embeddings is None:
            print("❌ No hay embeddings. Carga desde BD o caché primero.")
            return []
        
        print(f"\n🔍 CONSULTA: '{consulta}'")
        print("="*60)
        
        # Generar embedding de la consulta
        emb_consulta = self.modelo.encode([consulta])[0]
        
        # Calcular similitudes
        similitudes = cosine_similarity([emb_consulta], self.embeddings)[0]
        
        # Aplicar filtros
        indices_validos = self._aplicar_filtros(filtros)
        
        # Crear resultados
        resultados = []
        for idx in indices_validos:
            resultados.append({
                'indice': idx,
                'puntuacion': float(similitudes[idx]),
                'metadata': self.metadata[idx]
            })
        
        # Ordenar
        resultados.sort(key=lambda x: x['puntuacion'], reverse=True)
        
        # Mostrar
        print(f"\n📊 Top {min(top_k, len(resultados))} resultados:\n")
        for i, res in enumerate(resultados[:top_k], 1):
            meta = res['metadata']
            punt = res['puntuacion']
            
            barra = '█' * int(punt * 20) + '░' * (20 - int(punt * 20))
            
            if meta.get('tipo') == 'constitucion':
                articulo = meta.get('articulo', '')
                punto = meta.get('punto', '')
                titulo = meta.get('titulo', '')
                
                print(f"{i}. [Art. {articulo}{'.' + str(punto) if punto else ''}] {titulo}")
                print(f"   Relevancia: [{barra}] {punt:.2%}")
                print(f"   📝 {meta.get('texto_corto', '')[:200]}...")
            else:
                print(f"{i}. [{meta.get('tipo', 'Documento')}]")
                print(f"   Relevancia: [{barra}] {punt:.2%}")
                print(f"   📝 {meta.get('texto_corto', '')[:200]}...")
            print()
        
        return resultados[:top_k]
    
    def _aplicar_filtros(self, filtros):
        """Aplica filtros a los índices"""
        if not filtros:
            return list(range(len(self.metadata)))
        
        indices = set(range(len(self.metadata)))
        
        for clave, valor in filtros.items():
            if clave == 'tipo' and clave in self.indices['por_tipo']:
                indices &= set(self.indices['por_tipo'].get(valor, []))
            elif clave == 'articulo' and 'por_articulo' in self.indices:
                indices &= set(self.indices['por_articulo'].get(valor, []))
        
        return list(indices)
    
    # ============================================
    # PARTE 6: ANÁLISIS
    # ============================================
    
    def analizar_consulta(self, consulta):
        """Analiza una consulta y extrae información útil"""
        palabras = re.findall(r'\b\w{4,}\b', consulta.lower())
        ignorar = {'dime', 'busca', 'encuentra', 'quiero', 'saber', 'sobre', 'todos', 'tiene'}
        palabras_clave = [p for p in palabras if p not in ignorar]
        
        patron_articulo = r'art[íi]culo\s*(\d+)'
        articulos = re.findall(patron_articulo, consulta.lower())
        
        return {
            'palabras_clave': palabras_clave,
            'articulos': articulos
        }
    
    def estadisticas(self):
        """Muestra estadísticas del motor"""
        print("\n📊 ESTADÍSTICAS DEL MOTOR SEMÁNTICO")
        print("="*50)
        print(f"📁 Documentos indexados: {len(self.documentos)}")
        print(f"🧠 Dimensión embeddings: {self.embeddings.shape[1] if self.embeddings is not None else 'N/A'}")
        
        tipos = {}
        for meta in self.metadata:
            tipo = meta.get('tipo', 'desconocido')
            tipos[tipo] = tipos.get(tipo, 0) + 1
        
        print("\n📋 Distribución:")
        for tipo, count in tipos.items():
            print(f"   • {tipo}: {count}")
        
        if self.embeddings is not None:
            memoria = self.embeddings.nbytes / 1024 / 1024
            print(f"\n💾 Memoria embeddings: {memoria:.2f} MB")
        
    def cargar_preguntas(self, limite=None):
        """Carga las preguntas del test"""
        if not self.conexion:
       	    print("❌ No hay conexión a BD")
            return False
    
        query = """
            SELECT pre_id, pre_dificultad, pre_tema, pre_articulo, 
                   prepregunta, pre_correcta, pre_falsa1, pre_falsa2, 
                   pre_falsa3, pre_falsa4, pre_falsa5, pre_falsa6,
                   pre_acierto, pre_cor_cor
            FROM opouj_preguntas
            WHERE prepregunta IS NOT NULL AND prepregunta != ''
        """
        if limite:
            query += f" LIMIT {limite}"
    
        df = pd.read_sql(query, self.conexion)
    
        for _, row in df.iterrows():
            # Construir texto completo de la pregunta
            texto_pregunta = f"PREGUNTA: {row['prepregunta']}\n"
            texto_pregunta += f"A) {row['pre_correcta']}\n"
            texto_pregunta += f"B) {row['pre_falsa1']}\n"
            texto_pregunta += f"C) {row['pre_falsa2']}\n"
            texto_pregunta += f"D) {row['pre_falsa3']}\n"
        
            if row['pre_falsa4']:
                texto_pregunta += f"E) {row['pre_falsa4']}\n"
        
            if row['pre_acierto']:
                texto_pregunta += f"\nEXPLICACIÓN: {row['pre_acierto']}\n"
        
            self.documentos.append(texto_pregunta)
            self.metadata.append({
                'id': row['pre_id'],
                'tipo': 'pregunta',
                'dificultad': row['pre_dificultad'],
                'tema': row['pre_tema'],
                'articulo': row['pre_articulo'],
                'texto_corto': row['prepregunta'][:200] + '...'
            })
    
        print(f"📦 Cargadas {len(df)} preguntas")
        return True
# ============================================
# EJEMPLO DE USO
# ============================================

if __name__ == "__main__":
    motor = MotorSemantico("oposiciones")
    motor.inicializar_modelo()
    
    # Intentar cargar desde BD primero
    print("\n🔍 Probando conexión a MySQL...")
    motor.conectar_mysql(
        host='PMYSQL139.dns-servicio.com',
        user='wordpress_6f',
        password='Asesorbd2017?',
        database='7973694_opoujier'
    )
    
    if not motor.cargar_embeddings_desde_bd():
        print("🔄 No hay embeddings en BD, generando desde cero...")
        motor.cargar_tabla_constitucion()
        motor.indexar(guardar_cache=True)
        motor.guardar_embeddings_en_bd()
    
    motor.estadisticas()
    
    while True:
        consulta = input("\n❓ Pregunta (o 'salir'): ")
        if consulta.lower() == 'salir':
            break
        motor.buscar(consulta, top_k=5)
