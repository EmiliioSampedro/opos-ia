import mysql.connector
import random
import csv
from datetime import datetime

# Configuración MySQL
config = {
    'host': 'localhost',
    'user': 'oposiciones_user',
    'password': 'Alameda2024Osuna??',
    'database': 'opoujier'
}

print("🔌 Conectando a MySQL...")
conn = mysql.connector.connect(**config)
cursor = conn.cursor(dictionary=True)

print("📚 Cargando artículos...")
cursor.execute("""
    SELECT cons_articulo, cons_name as titulo, cons_texto 
    FROM opouj_wp_constitucion 
    WHERE cons_texto IS NOT NULL
    ORDER BY cons_articulo
""")
articulos = cursor.fetchall()
print(f"✅ {len(articulos)} artículos cargados")

# Plantillas de preguntas
plantillas = [
    {
        'tipo': 'definicion',
        'patron': '¿Qué establece el artículo {0}?',
        'extraer': lambda t: t[:150] + '...'
    },
    {
        'tipo': 'derecho',
        'patron': '¿Qué derecho fundamental reconoce el artículo {0}?',
        'extraer': lambda t: t[:150] + '...'
    },
    {
        'tipo': 'institucion',
        'patron': '¿Qué institución regula el artículo {0}?',
        'extraer': lambda t: t[:150] + '...'
    },
    {
        'tipo': 'competencia',
        'patron': '¿Qué competencia atribuye el artículo {0}?',
        'extraer': lambda t: t[:150] + '...'
    }
]

# Generar preguntas
print("🎲 Generando preguntas...")
preguntas_generadas = []
for art in articulos[:1212]:  # Limitamos a 1212
    plantilla = random.choice(plantillas)
    pregunta = plantilla['patron'].format(art['cons_articulo'])
    respuesta = plantilla['extraer'](art['cons_texto'])
    
    preguntas_generadas.append({
        'articulo': art['cons_articulo'],
        'pregunta': pregunta,
        'respuesta': respuesta,
        'tipo': plantilla['tipo']
    })

# Guardar en CSV
print("💾 Guardando CSV...")
with open('preguntas_1212.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['articulo', 'pregunta', 'respuesta', 'tipo', 'seleccion'])
    for p in preguntas_generadas:
        writer.writerow([p['articulo'], p['pregunta'], p['respuesta'], p['tipo'], ''])

print(f"✅ Generadas {len(preguntas_generadas)} preguntas en preguntas_1212.csv")
conn.close()
