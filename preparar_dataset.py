import mysql.connector
import pandas as pd
import json
import random

# Configuración MySQL (TUS DATOS)
MYSQL_CONFIG = {
    'host': 'PMYSQL139.dns-servicio.com',
    'user': 'wordpress_6f',
    'password': 'Asesorbd2017?',
    'database': '7973694_opoujier'
}

print("="*60)
print("📡 PREPARANDO DATASET PARA FINE-TUNING")
print("="*60)

# Conectar a MySQL
print("\n🔌 Conectando a MySQL...")
try:
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    print("✅ Conexión exitosa!")
except Exception as e:
    print(f"❌ Error: {e}")
    exit()

# ============================================
# 1. CARGAR ARTÍCULOS DE LA CONSTITUCIÓN
# ============================================
print("\n📚 Cargando artículos de la Constitución...")
df_articulos = pd.read_sql("""
    SELECT cons_id, cons_articulo, cons_punto, cons_name as titulo, cons_texto
    FROM opouj_wp_constitucion
    WHERE cons_texto IS NOT NULL AND cons_texto != ''
""", conn)

# Crear un diccionario para buscar artículos por ID
articulos_dict = {}
for _, row in df_articulos.iterrows():
    # Crear texto de referencia del artículo
    texto_articulo = f"Artículo {row['cons_articulo']}"
    if row['cons_punto'] and pd.notna(row['cons_punto']):
        texto_articulo += f".{int(row['cons_punto'])}"
    texto_articulo += f" {row['titulo'] or ''}. {row['cons_texto']}"
    
    articulos_dict[row['cons_id']] = {
        'id': row['cons_id'],
        'articulo': row['cons_articulo'],
        'texto': texto_articulo,
        'texto_corto': texto_articulo[:200]
    }

print(f"✅ Cargados {len(articulos_dict)} artículos")

# ============================================
# 2. CARGAR PREGUNTAS
# ============================================
print("\n📝 Cargando preguntas...")
df_preguntas = pd.read_sql("""
    SELECT pre_id, pre_dificultad, pre_tema, pre_art_doc as articulo_relacionado,
           prepregunta, pre_correcta, pre_falsa1, pre_falsa2, pre_falsa3,
           pre_falsa4, pre_falsa5, pre_falsa6, pre_acierto
    FROM opouj_wp_preguntas_test
    WHERE prepregunta IS NOT NULL AND prepregunta != ''
    LIMIT 2000
""", conn)

print(f"✅ Cargadas {len(df_preguntas)} preguntas")

# ============================================
# 3. CREAR PARES POSITIVOS
# ============================================
print("\n🔗 Creando pares de entrenamiento...")

pares_entrenamiento = []
contador_pares = 0

for _, pregunta in df_preguntas.iterrows():
    # Construir texto completo de la pregunta
    texto_pregunta = f"PREGUNTA: {pregunta['prepregunta']}\n"
    texto_pregunta += f"A) {pregunta['pre_correcta']}\n"
    texto_pregunta += f"B) {pregunta['pre_falsa1']}\n"
    texto_pregunta += f"C) {pregunta['pre_falsa2']}\n"
    texto_pregunta += f"D) {pregunta['pre_falsa3']}\n"
    
    if pregunta['pre_falsa4'] and pd.notna(pregunta['pre_falsa4']):
        texto_pregunta += f"E) {pregunta['pre_falsa4']}\n"
    
    # Buscar artículo relacionado
    articulo_id = pregunta['articulo_relacionado']
    
    if articulo_id and articulo_id in articulos_dict:
        # PAR POSITIVO
        pares_entrenamiento.append({
            'texto1': texto_pregunta[:500],
            'texto2': articulos_dict[articulo_id]['texto'][:500],
            'label': 1.0,
            'tipo': 'positivo'
        })
        contador_pares += 1

print(f"✅ Creados {contador_pares} pares positivos")

# ============================================
# 4. CREAR PARES NEGATIVOS
# ============================================
print("\n❌ Creando pares negativos...")

articulos_ids = list(articulos_dict.keys())
negativos_creados = 0

for _ in range(min(contador_pares, 500)):  # Máximo 500 negativos
    art_id = random.choice(articulos_ids)
    idx_random = random.randint(0, len(df_preguntas) - 1)
    pregunta_random = df_preguntas.iloc[idx_random]
    
    texto_pregunta_random = f"PREGUNTA: {pregunta_random['prepregunta']}\n"
    texto_pregunta_random += f"A) {pregunta_random['pre_correcta']}\n"
    
    pares_entrenamiento.append({
        'texto1': texto_pregunta_random[:500],
        'texto2': articulos_dict[art_id]['texto'][:500],
        'label': 0.0,
        'tipo': 'negativo'
    })
    negativos_creados += 1

print(f"✅ Creados {negativos_creados} pares negativos")

# ============================================
# 5. MEZCLAR Y GUARDAR
# ============================================
print("\n🔄 Mezclando pares...")
random.shuffle(pares_entrenamiento)

print("\n💾 Guardando dataset...")
with open('dataset_entrenamiento.json', 'w', encoding='utf-8') as f:
    json.dump(pares_entrenamiento, f, ensure_ascii=False, indent=2)

print(f"✅ Dataset guardado con {len(pares_entrenamiento)} pares")

# Estadísticas
positivos = sum(1 for p in pares_entrenamiento if p['label'] == 1.0)
negativos = sum(1 for p in pares_entrenamiento if p['label'] == 0.0)

print("\n📊 ESTADÍSTICAS FINALES:")
print(f"   Total pares: {len(pares_entrenamiento)}")
print(f"   Positivos: {positivos}")
print(f"   Negativos: {negativos}")
print(f"   Archivo: dataset_entrenamiento.json")

conn.close()
print("\n✅ ¡LISTO PARA FINE-TUNING!")