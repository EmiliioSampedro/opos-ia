import mysql.connector

print("🔍 Probando conexión a MySQL...")
print("-" * 40)

# CONFIGURACIÓN - PON TU CONTRASEÑA REAL
config = {
    'host': 'PMYSQL139.dns-servicio.com',
    'user': 'wordpress_6f',
    'password': 'Asesorbd2017?', 
    'database': '7973694_opoujier',
    'port': 3306
}

try:
    # 1. Probar conexión básica
    print("1️⃣ Conectando...")
    conn = mysql.connector.connect(**config)
    print("✅ Conexión establecida!")
    
    # 2. Ver bases de datos disponibles
    cursor = conn.cursor()
    cursor.execute("SHOW DATABASES")
    bases_datos = cursor.fetchall()
    print("\n2️⃣ Bases de datos disponibles:")
    for bd in bases_datos[:5]:  # Mostrar solo 5
        print(f"   - {bd[0]}")
    
    # 3. Ver tablas
    cursor.execute("SHOW TABLES")
    tablas = cursor.fetchall()
    print(f"\n3️⃣ Tablas encontradas: {len(tablas)}")
    for tabla in tablas[:5]:  # Mostrar solo 5
        print(f"   - {tabla[0]}")
    
    # 4. Ver estructura de tu tabla
    print("\n4️⃣ Estructura de opouj_wp_constitucion:")
    cursor.execute("DESCRIBE opouj_wp_constitucion")
    columnas = cursor.fetchall()
    for col in columnas:
        print(f"   - {col[0]}: {col[1]}")
    
    # 5. Ver algunos registros
    print("\n5️⃣ Primeros 3 registros:")
    cursor.execute("SELECT * FROM opouj_wp_constitucion LIMIT 3")
    registros = cursor.fetchall()
    for reg in registros:
        print(f"   {reg[:3]}...")  # Mostrar solo primeras 3 columnas
    
    conn.close()
    print("\n✅ Prueba completada!")
    
except mysql.connector.Error as err:
    print(f"\n❌ ERROR DE MYSQL: {err}")
    print(f"   Código: {err.errno}")
    print(f"   SQLSTATE: {err.sqlstate}")
    
except Exception as e:
    print(f"\n❌ ERROR GENERAL: {e}")
    
input("\nPresiona Enter para salir...")