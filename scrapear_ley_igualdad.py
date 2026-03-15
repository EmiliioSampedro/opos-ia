# scrapear_ley_igualdad.py
import requests
from bs4 import BeautifulSoup
import mysql.connector
import re

# --- Configuración de la Base de Datos (¡CÁMBIALA SI ES NECESARIO!) ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'oposiciones_user',
    'password': 'Alameda2024Osuna??', # Tu contraseña
    'database': 'opoujier'
}
# --- URL de la Ley en el BOE ---
URL_LEY = "https://www.boe.es/buscar/act.php?id=BOE-A-2007-6115"

def limpiar_numero_articulo(texto_id):
    """Extrae el número de un ID como 'a1', 'a14', 'daprimera'."""
    if texto_id.startswith('a'):
        return texto_id[1:]  # Quita la 'a'
    # Aquí podríamos añadir lógica para disposiciones (da, dt, df)
    # Por simplicidad, las trataremos como 'adicional1', etc.
    if texto_id.startswith('da'):
        return 'adicional_' + texto_id[2:]
    return texto_id

def main():
    print(f"📥 Descargando HTML desde {URL_LEY}...")
    try:
        response = requests.get(URL_LEY, timeout=15)
        response.raise_for_status()
        print("✅ HTML descargado correctamente.")
    except requests.exceptions.RequestException as e:
        print(f"❌ Error al descargar la página: {e}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')

    # Conectar a la base de datos
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        print("✅ Conectado a la base de datos.")
    except mysql.connector.Error as err:
        print(f"❌ Error al conectar a MySQL: {err}")
        return

    # Crear la tabla si no existe (con la misma estructura que la Constitución)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS opouj_wp_igualdad (
            art_id INT AUTO_INCREMENT PRIMARY KEY,
            art_titulo INT,
            art_capitulo INT,
            art_seccion INT,
            art_articulo VARCHAR(10) NOT NULL,
            art_punto INT,
            art_texto TEXT NOT NULL,
            art_idea VARCHAR(300),
            art_conceptos VARCHAR(100)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """)
    conn.commit()
    print("✅ Tabla 'opouj_wp_igualdad' verificada/creada.")

    # Buscar todos los bloques que podrían ser artículos
    # Usamos un selector CSS para encontrar los divs con clase 'bloque' y un id que empiece por 'a'
    bloques_articulos = soup.select('div.bloque[id^="a"]')
    print(f"🔍 Encontrados {len(bloques_articulos)} posibles artículos.")

    contador = 0
    for bloque in bloques_articulos:
        bloque_id = bloque.get('id')
        if not bloque_id:
            continue

        # --- Extraer el número de artículo ---
        num_articulo_raw = limpiar_numero_articulo(bloque_id)
        # Por ahora, guardamos el raw, luego podríamos mapear 'adicional_primera' a 'DA1'
        num_articulo = num_articulo_raw

        # --- Extraer el título del artículo ---
        titulo_tag = bloque.find('h5', class_='articulo')
        titulo_articulo = titulo_tag.get_text(strip=True) if titulo_tag else ''

        # --- Extraer el texto completo ---
        # El texto está en varios párrafos. Los juntamos todos.
        parrafos = bloque.find_all('p', class_=re.compile('parrafo.*'))
        texto_completo = []
        for p in parrafos:
            texto_limpio = p.get_text(strip=True)
            if texto_limpio:
                texto_completo.append(texto_limpio)

        if not texto_completo:
            print(f"  ⚠️ Artículo {num_articulo} sin texto, saltando.")
            continue

        texto_final = '\n\n'.join(texto_completo)

        # --- Insertar en la base de datos ---
        try:
            # Por ahora, art_titulo, art_capitulo, art_seccion los dejamos como NULL o 0
            # art_punto lo dejamos como NULL, asumimos que el artículo se inserta entero.
            sql = """
                INSERT INTO opouj_wp_igualdad
                (art_articulo, art_texto, art_idea, art_titulo, art_capitulo, art_seccion, art_punto)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            valores = (num_articulo, texto_final, titulo_articulo, 0, 0, 0, None)
            cursor.execute(sql, valores)
            conn.commit()
            contador += 1
            print(f"  ✅ Insertado Artículo {num_articulo}: {titulo_articulo[:50]}...")
        except mysql.connector.Error as err:
            print(f"  ❌ Error al insertar artículo {num_articulo}: {err}")

    cursor.close()
    conn.close()
    print(f"\n🎉 Proceso completado. Se insertaron {contador} artículos.")

if __name__ == "__main__":
    main()
