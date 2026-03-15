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

print(f"📚 Procesando {len(sinopsis)} sinopsis...")

actualizados = 0
for s in sinopsis:
    texto = s['sinopsis']
    
    # Buscar el patrón "Concordancias: Artículos X,X,X..."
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

print(f"📚 Procesando {len(sinopsis)} sinopsis...")

actualizados = 0
for s in sinopsis:
    texto = s['sinopsis']
    
    # Buscar el patrón "Concordancias: Artículos X,X,X..."
    patron = r'Concordancias:\s*Artículos?\s*([\d,\s]+)'
    match = re.search(patron, texto)
    
    if match:
        # Extraer los números
        concordancias_raw = match.group(1)
        # Limpiar espacios y separar por comas
        numeros = [n.strip() for n in concordancias_raw.split(',')]
        concordancias = ','.join(numeros)
        
        # Actualizar la base de datos
        cursor2 = conn.cursor()
        cursor2.execute(
            "UPDATE opouj_sinopsis SET concordancias = %s WHERE id = %s",
            (concordancias, s['id'])
        )
        cursor2.close()
        actualizados += 1
        print(f"✅ Artículo {s['articulo']}: {concordancias}")
    else:
        print(f"⚠️ Artículo {s['articulo']}: no se encontraron concordancias")

conn.commit()
conn.close()

print(f"\n🎉 Procesado. {actualizados} artículos actualizados con concordancias.")
