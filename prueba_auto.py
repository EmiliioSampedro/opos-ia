from motor_sparse import MotorSparseOposiciones
import time

print("🚀 Iniciando prueba automática...")
print("="*50)

# Inicializar motor
print("🔄 Cargando motor...")
motor = MotorSparseOposiciones()

# Conectar a MySQL
print("🔌 Conectando a MySQL...")
motor.conectar_mysql(
    host='localhost',
    user='oposiciones_user',
    password='Alameda2024Osuna??',
    database='opoujier'
)

# Cargar caché o indexar
if not motor.cargar_cache():
    print("📚 No hay caché, cargando artículos...")
    motor.cargar_constitucion()
    print(f"✅ {len(motor.documentos)} artículos cargados")
    print("🧠 Indexando (puede tardar 1-2 minutos)...")
    motor.indexar()
else:
    print("✅ Caché cargado")

print("\n" + "="*50)
print("🔍 Probando búsquedas automáticas:")
print("="*50)

# Lista de búsquedas a probar
busquedas = [
    "defensor del pueblo",
    "libertad de expresión",
    "cortes generales",
    "tribunal constitucional"
]

# Ejecutar cada búsqueda
for i, consulta in enumerate(busquedas, 1):
    print(f"\n▶ Búsqueda {i}/4: '{consulta}'")
    try:
        motor.buscar(consulta, top_k=3)
        time.sleep(1)  # Pausa entre búsquedas
    except Exception as e:
        print(f"❌ Error: {e}")

print("\n" + "="*50)
print("✅ Prueba completada")
print("="*50)
