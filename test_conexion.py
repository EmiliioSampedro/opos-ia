import mysql.connector

print("🔍 Probando conexión MySQL...")
print("="*50)

config = {
    'host': 'PMYSQL139.dns-servicio.com',
    'user': 'wordpress_6f',
    'password': 'Asesorbd2017?',  # Pon la que usas en phpMyAdmin
    'database': '7973694_opoujier',
    'port': 3306
}

try:
    conn = mysql.connector.connect(**config)
    print("✅ CONEXIÓN EXITOSA!")
    
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM opouj_wp_constitucion")
    total = cursor.fetchone()[0]
    print(f"📊 Total artículos: {total}")
    
    conn.close()
    
except mysql.connector.Error as err:
    print(f"❌ ERROR: {err}")
    print(f"   Código: {err.errno}")
    print(f"   SQLSTATE: {err.sqlstate}")
    
except Exception as e:
    print(f"❌ ERROR GENERAL: {e}")

input("\nPresiona Enter para salir...")