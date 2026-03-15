"""
generador_simple_final.py - Versión ultra simple que funciona
"""

import mysql.connector
import random
import re
from datetime import datetime

config = {
    'host': 'PMYSQL139.dns-servicio.com',
    'user': 'wordpress_6f',
    'password': 'Asesorbd2017?',
    'database': '7973694_opoujier'
}

def generar_pregunta_segura(articulo, todos_articulos):
    """Genera preguntas de forma SEGURA y CONTROLADA"""
    
    num = articulo['cons_articulo']
    titulo = articulo['cons_name'] or ""
    texto = articulo['cons_texto']
    
    # 1. SOLO preguntas de definición (las más seguras)
    pregunta = f"¿Qué establece el artículo {num}?"
    
    # 2. Respuesta correcta: el inicio del artículo
    correcta = texto[:150] + "..." if len(texto) > 150 else texto
    
    # 3. Respuestas incorrectas: inicios de OTROS artículos (sin modificar)
    otros = [a for a in todos_articulos if a['cons_articulo'] != num]
    seleccionados = random.sample(otros, 3)
    
    falsas = []
    for a in seleccionados:
        t = a['cons_texto']
        falsa = t[:150] + "..." if len(t) > 150 else t
        falsas.append(falsa)
    
    # 4. Mezclar para que no sea siempre A la correcta
    opciones = [correcta] + falsas
    random.shuffle(opciones)
    
    # Encontrar qué letra es la correcta
    letras = ['A', 'B', 'C', 'D']
    indice_correcta = opciones.index(correcta)
    letra_correcta = letras[indice_correcta]
    
    return {
        'articulo': num,
        'pregunta': pregunta,
        'opcion_a': opciones[0],
        'opcion_b': opciones[1],
        'opcion_c': opciones[2],
        'opcion_d': opciones[3],
        'correcta': letra_correcta,
        'explicacion': f"Artículo {num}: {titulo}. {texto[:300]}"
    }

def main():
    print("="*60)
    print("✅ GENERADOR SIMPLE (FUNCIONA SEGURO)")
    print("="*60)
    
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT cons_articulo, cons_name, cons_texto 
        FROM opouj_wp_constitucion 
        WHERE cons_texto IS NOT NULL
        ORDER BY cons_articulo
    """)
    articulos = cursor.fetchall()
    conn.close()
    
    random.shuffle(articulos)
    aprobadas = []
    
    for i, art in enumerate(articulos[:10]):
        print(f"\n{'='*60}")
        print(f"📝 PREGUNTA {i+1}/10 (Art. {art['cons_articulo']})")
        print('='*60)
        
        p = generar_pregunta_segura(art, articulos)
        
        print(f"\n{p['pregunta']}\n")
        print(f"A) {p['opcion_a']}")
        print(f"B) {p['opcion_b']}")
        print(f"C) {p['opcion_c']}")
        print(f"D) {p['opcion_d']}")
        
        print(f"\n✅ Correcta: {p['correcta']}")
        print(f"\n📝 Explicación: {p['explicacion'][:200]}...")
        
        if input("\n¿Aprobar? (s/n): ").lower() == 's':
            aprobadas.append(p)
            print("✅ Aprobada")
        else:
            print("⏭️  Rechazada")
    
    if aprobadas:
        print("\n" + "="*60)
        print("📥 INSERTS SQL")
        print("="*60)
        print("-- Copia y pega en phpMyAdmin\n")
        
        for i, p in enumerate(aprobadas, 1):
            tema = int(p['articulo']) // 20 + 1
            if tema > 9: tema = 9
            dificultad = random.randint(1,3)
            
            sql = f"""INSERT INTO opouj_preguntas (pre_dificultad, pre_tema, pre_articulo, prepregunta, pre_correcta, pre_falsa1, pre_falsa2, pre_falsa3, pre_acierto, pre_fecha) VALUES ({dificultad}, {tema}, {p['articulo']}, '{p['pregunta'].replace("'", "''")}', '{p['opcion_a'].replace("'", "''")}', '{p['opcion_b'].replace("'", "''")}', '{p['opcion_c'].replace("'", "''")}', '{p['opcion_d'].replace("'", "''")}', '{p['explicacion'].replace("'", "''")[:200]}', NOW());"""
            print(sql)
        
        print(f"\n✅ {len(aprobadas)} preguntas generadas")

if __name__ == "__main__":
    main()