import requests
from bs4 import BeautifulSoup
import time
import mysql.connector
import urllib3

# Desactivar warnings SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Crear una sesión que ignore SSL
session = requests.Session()
session.verify = False

# Configuración MySQL
config = {
    'host': 'localhost',
    'user': 'oposiciones_user',
    'password': 'Alameda2024Osuna??',
    'database': 'opoujier'
}

# Crear tabla si no existe
conn = mysql.connector.connect(**config)
cursor = conn.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS opouj_sinopsis (
        id INT AUTO_INCREMENT PRIMARY KEY,
        articulo INT UNIQUE,
        sinopsis TEXT,
        concordancias TEXT,
        fecha_obtencion DATETIME DEFAULT CURRENT_TIMESTAMP
    )
""")
conn.commit()

# Rango de artículos (Constitución: 1-169)
for art in range(1, 170):
    url = f"https://app.congreso.es/consti/constitucion/indice/sinopsis/sinopsis.jsp?art={art}&tipo=2"
    
    print(f"📥 Descargando artículo {art}...", end=' ')
    
    try:
        # Usar la sesión en lugar de requests.get
        response = session.get(url, timeout=15)
        
        if response.status_code != 200:
            print(f"❌ HTTP {response.status_code}")
            continue
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Buscar el contenido (ajusta si es necesario)
        contenido = soup.find('div', class_='texto') or soup.find('body')
        texto = contenido.get_text(strip=True) if contenido else ''
        
        if len(texto) < 100:
            print("⚠️ Contenido muy corto, puede que no sea válido")
            continue
        
        # Guardar en BD
        cursor.execute("""
            INSERT INTO opouj_sinopsis (articulo, sinopsis) 
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE sinopsis = VALUES(sinopsis)
        """, (art, texto[:5000]))
        
        conn.commit()
        print("✅")
        
    except requests.exceptions.SSLError as e:
        print(f"❌ SSL Error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    time.sleep(1)

conn.close()
print("\n🎉 Proceso completado")
