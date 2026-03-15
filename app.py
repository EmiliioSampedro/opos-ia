from flask import Flask, render_template, request, jsonify
import mysql.connector
from buscador import MotorSemantico
import os
import numpy as np

app = Flask(__name__)

# Inicializar el motor semántico (se carga una vez al arrancar)
print("🚀 Inicializando motor semántico...")
motor = MotorSemantico("oposiciones_web")
motor.inicializar_modelo()

# Intentar cargar caché
if not motor.cargar_cache():
    print("⚠️ No hay caché. Conectando a MySQL para indexar...")
    # Configuración MySQL (la misma que funciona)
    motor.conectar_mysql(
        host='PMYSQL139.dns-servicio.com',
        user='wordpress_6f',
        password='G6$T5v!k9@Lq2#Xz',
        database='7973694_opoujier'
    )
    
    # Cargar Constitución
    motor.cargar_tabla_constitucion()
    
    # Indexar
    motor.indexar(guardar_cache=True)
    
print("✅ Motor listo!")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/buscar', methods=['POST'])
def buscar():
    """Endpoint de búsqueda semántica"""
    try:
        data = request.json
        consulta = data.get('consulta', '')
        top_k = data.get('top_k', 10)
        
        if not consulta:
            return jsonify({'error': 'Consulta vacía'}), 400
        
        # Realizar búsqueda semántica
        resultados = motor.buscar(consulta, top_k=top_k)
        
        # Formatear resultados para la web (convirtiendo tipos numpy a Python)
        resultados_json = []
        for r in resultados:
            meta = r['metadata']
            
            # Convertir numpy types a Python types
            puntuacion = float(r['puntuacion'])  # float32 -> float
            relevancia = round(puntuacion * 100, 1)
            
            # Limpiar artículo y punto
            articulo_raw = meta.get('articulo', '')
            punto_raw = meta.get('punto', '')
            
            # Formatear artículo (quitar .0 si es float)
            if articulo_raw and articulo_raw != 'None' and str(articulo_raw) != 'nan':
                if isinstance(articulo_raw, float) and articulo_raw.is_integer():
                    articulo = str(int(articulo_raw))
                else:
                    articulo = str(articulo_raw)
            else:
                articulo = ''
            
            # Formatear punto (solo si existe y no es nan/None)
            if punto_raw and punto_raw != 'None' and str(punto_raw) != 'nan' and str(punto_raw).strip():
                if isinstance(punto_raw, float) and punto_raw.is_integer():
                    punto = str(int(punto_raw))
                else:
                    punto = str(punto_raw)
            else:
                punto = ''
            
            # Título (si existe)
            titulo_raw = meta.get('titulo', '')
            if titulo_raw and titulo_raw != 'None' and str(titulo_raw) != 'nan':
                titulo = str(titulo_raw)
            else:
                titulo = ''
            
            resultados_json.append({
                'articulo': articulo,
                'punto': punto,
                'titulo': titulo,
                'texto': str(meta.get('texto_corto', '')),
                'texto_completo': str(motor.documentos[r['indice']]),
                'relevancia': relevancia,
                'tipo': str(meta.get('tipo', ''))
            })
        
        return jsonify({
            'resultados': resultados_json,
            'total': len(resultados_json),
            'consulta': consulta
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/articulo/<int:idx>')
def obtener_articulo(idx):
    """Obtiene el texto completo de un artículo por su índice"""
    try:
        if 0 <= idx < len(motor.documentos):
            # Convertir metadata a strings limpios
            metadata_limpia = {}
            for k, v in motor.metadata[idx].items():
                if v is None or str(v) == 'nan':
                    metadata_limpia[k] = ''
                else:
                    metadata_limpia[k] = str(v)
            
            return jsonify({
                'texto': str(motor.documentos[idx]),
                'metadata': metadata_limpia
            })
        else:
            return jsonify({'error': 'Índice no válido'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/analizar', methods=['POST'])
def analizar():
    """Analiza una consulta sin buscar"""
    try:
        data = request.json
        consulta = data.get('consulta', '')
        
        analisis = motor.analizar_consulta(consulta)
        
        # Convertir todo a tipos Python serializables
        return jsonify({
            'palabras_clave': [str(p) for p in analisis.get('palabras_clave', [])],
            'articulos': [str(a) for a in analisis.get('articulos', [])]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("="*60)
    print("🌐 SERVIDOR WEB SEMÁNTICO")
    print("="*60)
    print("📌 Abre tu navegador en: http://localhost:5000")
    print("="*60)
    app.run(debug=True)