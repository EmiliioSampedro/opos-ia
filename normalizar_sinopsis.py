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

print(f"✍️ Normalizando {len(sinopsis)} sinopsis...")

for s in sinopsis:
    texto = s['sinopsis']
    
    # 1. Añadir espacio después de punto si no lo hay (pero no con números)
    texto = re.sub(r'\.([A-Za-zÁÉÍÓÚáéíóú])', r'. \1', texto)
    
    # 2. Añadir espacio después de coma si no lo hay
    texto = re.sub(r',([A-Za-zÁÉÍÓÚáéíóú])', r', \1', texto)
    
    # 3. Añadir espacio después de punto y coma
    texto = re.sub(r';([A-Za-zÁÉÍÓÚáéíóú])', r'; \1', texto)
    
    # 4. Añadir espacio después de dos puntos
    texto = re.sub(r':([A-Za-zÁÉÍÓÚáéíóú])', r': \1', texto)
    
    # 5. Eliminar espacios múltiples
    texto = re.sub(r'\s+', ' ', texto)
    
    # Actualizar base de datos
    cursor2 = conn.cursor()
    cursor2.execute(
        "UPDATE opouj_sinopsis SET sinopsis = %s WHERE id = %s",
        (texto, s['id'])
    )
    cursor2.close()
    
    print(f"✅ Artículo {s['articulo']} normalizado")

conn.commit()
conn.close()
print("\n✨ ¡Todas las sinopsis normalizadas!")
