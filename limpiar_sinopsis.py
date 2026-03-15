import mysql.connector
import re

# Configuración MySQL
config = {
    'host': 'localhost',
    'user': 'oposiciones_user',
    'password': 'Alameda2024Osuna??',
    'database': 'opoujier'
}

# Conectar
conn = mysql.connector.connect(**config)
cursor = conn.cursor(dictionary=True)

# Obtener todas las sinopsis
cursor.execute("SELECT id, articulo, sinopsis FROM opouj_sinopsis")
sinopsis = cursor.fetchall()

print(f"🧹 Limpiando {len(sinopsis)} sinopsis...")

for s in sinopsis:
    texto = s['sinopsis']
    
    # Buscar el inicio real de la sinopsis (después de "Sinopsis")
    # Normalmente después de "SinopsisVersión para imprimir" o similar
    inicio = texto.find('SinopsisVersión para imprimir')
    if inicio != -1:
        texto_limpio = texto[inicio + len('SinopsisVersión para imprimir'):]
    else:
        # Si no encuentra, buscar otro patrón
        inicio = texto.find('artículo')
        if inicio != -1:
            texto_limpio = texto[inicio:]
        else:
            texto_limpio = texto
    
    # Eliminar el final basura (menús, "Cerrar", "Mapa web", etc.)
    # Buscar palabras clave que indican el final
    final = texto_limpio.find('Cerrar')
    if final != -1:
        texto_limpio = texto_limpio[:final]
    
    # Limpiar espacios y saltos de línea excesivos
    texto_limpio = re.sub(r'\s+', ' ', texto_limpio).strip()
    
    # Actualizar base de datos
    cursor2 = conn.cursor()
    cursor2.execute(
        "UPDATE opouj_sinopsis SET sinopsis = %s WHERE id = %s",
        (texto_limpio, s['id'])
    )
    cursor2.close()
    
    print(f"✅ Artículo {s['articulo']} limpiado")

conn.commit()
conn.close()
print("\n🎨 ¡Todas las sinopsis limpiadas!")
