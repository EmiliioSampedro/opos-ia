import ollama
from motor_sparse import MotorSparseOposiciones
import mysql.connector
import time
import hashlib
import sqlite3
import pickle
import json
from flask import Flask, request, jsonify, render_template_string

# ============================================
# ASISTENTE JURÍDICO SEMÁNTICO (VERSIÓN COMPLETA)
# ============================================

class AsistenteJuridico:
    def __init__(self, modelo="mistral:7b"):
        self.modelo = modelo
        
        # Conectar al motor semántico
        self.motor = MotorSparseOposiciones()
        self.motor.conectar_mysql('localhost','oposiciones_user','Alameda2024Osuna??','opoujier')
        self.motor.cargar_cache()
    
    def _get_cache(self, pregunta):
        """Busca en caché (creando conexión nueva)"""
        conn = sqlite3.connect('cache_asistente.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS respuestas_cache (
                pregunta_hash TEXT PRIMARY KEY,
                pregunta TEXT,
                respuesta TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        hash_p = hashlib.md5(pregunta.encode()).hexdigest()
        cursor.execute(
            "SELECT respuesta FROM respuestas_cache WHERE pregunta_hash = ?",
            (hash_p,)
        )
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None
    
    def _save_cache(self, pregunta, respuesta):
        """Guarda en caché (creando conexión nueva)"""
        conn = sqlite3.connect('cache_asistente.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS respuestas_cache (
                pregunta_hash TEXT PRIMARY KEY,
                pregunta TEXT,
                respuesta TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        hash_p = hashlib.md5(pregunta.encode()).hexdigest()
        cursor.execute(
            "INSERT OR REPLACE INTO respuestas_cache (pregunta_hash, pregunta, respuesta) VALUES (?, ?, ?)",
            (hash_p, pregunta, respuesta)
        )
        conn.commit()
        conn.close()
    
    def buscar_en_ley(self, pregunta, top_k=5):
        """Busca artículos relevantes en el motor semántico"""
        print(f"   🔍 Buscando en la ley...")
        
        # 🔥 PARCHE 1: Verificar que el motor existe
        if not hasattr(self, 'motor') or self.motor is None:
            print("   ⚠️ Motor no inicializado")
            return "El motor semántico no está disponible."
        
        # 🔥 PARCHE 2: Ejecutar búsqueda con try/except
        try:
            resultados = self.motor.buscar(pregunta, top_k=top_k)
        except Exception as e:
            print(f"   ⚠️ Error en búsqueda: {e}")
            return "Error al buscar en la base de datos."
        
        # 🔥 PARCHE 3: Verificar que resultados no es None
        if resultados is None:
            print("   ⚠️ Búsqueda devolvió None")
            return "No se encontraron resultados."

        contexto = []
        
        # 🔥 PARCHE 4: Verificar que resultados es una lista
        if not isinstance(resultados, list):
            print(f"   ⚠️ Resultados no son lista: {type(resultados)}")
            return "Formato de resultados inesperado."
        
        for r in resultados:
            # 🔥 PARCHE 5: Verificar que cada resultado no es None
            if r is None:
                continue
                
            # 🔥 PARCHE 6: Verificar que tiene metadata
            if not isinstance(r, dict):
                continue
                
            if 'metadata' not in r:
                continue
                
            meta = r['metadata']
            if meta is None:
                continue
                
            # Extraer datos con get (seguro)
            tipo = meta.get('tipo', 'desconocido')
            articulo = meta.get('articulo', '')
            texto = meta.get('texto_corto', meta.get('texto', ''))
            
            # Mapear tipo a nombre legible
            nombre_fuente = {
                'constitucion': 'Constitución',
                'ley_igualdad': 'Ley de Igualdad',
                'reglamento_congreso': 'Reglamento del Congreso',
                'reglamento_senado': 'Reglamento del Senado'
            }.get(tipo, tipo.replace('_', ' ').title())
            
            entrada = f"[Artículo {articulo} - {nombre_fuente}]\n{texto}"
            
            # Añadir sinopsis si es constitución
            if tipo == 'constitucion':
                try:
                    if hasattr(self.motor, 'conexion') and self.motor.conexion:
                        cursor = self.motor.conexion.cursor(dictionary=True)
                        cursor.execute(
                            "SELECT sinopsis FROM opouj_sinopsis WHERE articulo = %s",
                            (articulo,)
                        )
                        sinopsis = cursor.fetchone()
                        cursor.close()
                        
                        if sinopsis and sinopsis.get('sinopsis'):
                            entrada += f"\n📘 Sinopsis: {sinopsis['sinopsis'][:200]}..."
                except Exception as e:
                    print(f"   ⚠️ Error sinopsis: {e}")
                    # Continuamos sin sinopsis
            
            contexto.append(entrada)
        
        # 🔥 PARCHE 7: Verificar que hay contexto
        if not contexto:
            return "No se encontró información específica en la legislación."
        
        return "\n\n".join(contexto)
    
    def generar_respuesta(self, pregunta):
        """Genera respuesta usando el modelo local + contexto legal"""
        
        hash_pregunta=haslib.sha256(pregunta,encode()).hexdigest()

        #Buscar en cahé MYSQL
        cursor = self.conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT respuesta FROM cache_embeddings
            WHERE consulta_hash= %s AND respuesta IS NOT NULL
        """, (hash_pregunta,))

        # Verificar caché
        cached = cursor.fetchone()
        cursor.close()
    
        if cached:
            print("   💾 Respuesta desde caché MYSQL")
            return json.loads(cached['respuesta'])
        
        # Si no está en la  tabla vcache, verifica antiguo cahe
        cached = self._get_cache(pregunta)
        if cached:
            print(" respuesta desde cache")
            return cached

        # Obtener contexto legal
        contexto = self.buscar_en_ley(pregunta)
        
        # 🔥 PARCHE: Asegurar que contexto es string
        if contexto is None:
            contexto = "No se pudo obtener contexto legal."
        elif not isinstance(contexto, str):
            contexto = str(contexto)
        
        # Prompt equilibrado
        prompt = f"""Eres un asistente jurídico especializado en Derecho español.

DIRECTRICES:
- Puedes usar tu conocimiento general para aportar contexto histórico, explicativo o comparativo (como el origen sueco del Defensor del Pueblo).
- Pero cuando te refieras a la legislación española vigente, DEBES basarte en el CONTEXTO LEGAL proporcionado.
- CITA SIEMPRE el artículo y la fuente (Constitución, Ley Igualdad, etc.) cuando uses información del contexto legal.
- Si el contexto legal NO contiene información sobre algún aspecto legal que se te pregunta, admite que no lo sabes.
- Distingue claramente entre: "Según la ley..." (contexto legal) y "A modo de contexto histórico..." (tu conocimiento).

CONTEXTO LEGAL (extraído de la base de datos):
{contexto}

PREGUNTA DEL USUARIO:
{pregunta}

RESPUESTA (mezcla conocimiento general + citas legales cuando corresponda):"""

        print(f"   🤖 Generando respuesta con {self.modelo}...")
        start = time.time()
        
        try:
            response = ollama.chat(
                model=self.modelo,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.3, "max_tokens": 1000}
            )
            respuesta = response['message']['content']
            elapsed = time.time() - start
            print(f"   ✅ Respuesta generada en {elapsed:.1f}s")
            
            self._save_cache(pregunta, respuesta)
            return respuesta
            
        except Exception as e:
            return f"❌ Error generando respuesta: {e}"
    
    def responder(self, pregunta):
        """Método principal"""
        print(f"\n🔍 Pregunta: {pregunta}")
        print("-" * 60)
        respuesta = self.generar_respuesta(pregunta)
        print("\n📝 Respuesta:\n")
        print(respuesta)
        return respuesta


# ============================================
# INTERFAZ WEB
# ============================================

app = Flask(__name__)
asistente = AsistenteJuridico(modelo="mistral:7b")

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Asistente Jurídico</title>
    <style>
        body { font-family: Arial; max-width: 800px; margin: 0 auto; padding: 20px; background: #f5f5f5; }
        .container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h1 { color: #2c3e50; }
        .pregunta { width: 100%; padding: 15px; font-size: 16px; border: 2px solid #e0e0e0; border-radius: 5px; margin: 20px 0; }
        .btn { background: #667eea; color: white; padding: 12px 30px; border: none; border-radius: 5px; cursor: pointer; }
        .respuesta { background: #f8f9fa; padding: 20px; border-radius: 5px; margin-top: 20px; white-space: pre-wrap; }
        .loading { color: #667eea; display: none; }
    </style>
</head>
<body>
    <div class="container">
        <h1>⚖️ Asistente Jurídico</h1>
        <p>Pregunta sobre la Constitución, leyes y reglamentos.</p>
        
        <textarea class="pregunta" id="pregunta" rows="3" placeholder="Ej: ¿Qué dice el artículo 54?"></textarea>
        <button class="btn" onclick="preguntar()">Preguntar</button>
        
        <div class="loading" id="loading">🤔 Pensando...</div>
        <div class="respuesta" id="respuesta"></div>
    </div>

    <script>
        async function preguntar() {
            const pregunta = document.getElementById('pregunta').value;
            if (!pregunta) return;
            
            document.getElementById('loading').style.display = 'block';
            document.getElementById('respuesta').innerHTML = '';
            
            const res = await fetch('/api/preguntar', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({pregunta: pregunta})
            });
            
            const data = await res.json();
            document.getElementById('loading').style.display = 'none';
            
            if (data.error) {
                document.getElementById('respuesta').innerHTML = `❌ Error: ${data.error}`;
            } else {
                document.getElementById('respuesta').innerHTML = data.respuesta;
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(HTML)

@app.route('/api/preguntar', methods=['POST'])
def preguntar():
    data = request.json
    pregunta = data.get('pregunta', '')
    if not pregunta:
        return jsonify({'error': 'Pregunta vacía'}), 400
    
    respuesta = asistente.responder(pregunta)
    return jsonify({'respuesta': respuesta})

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 ASISTENTE JURÍDICO SEMÁNTICO")
    print("="*60)
    print("📍 Accede en: http://185.237.253.17:5001")
    print("="*60)
    app.run(host='0.0.0.0', port=5001)
