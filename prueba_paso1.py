# prueba_paso1.py - Versión completa con TODOS los módulos
from motor_sparse import MotorSparseOposiciones
import os

print("🚀 PRUEBA COMPLETA - PESOS + FRASES + FILTRO DE RUIDO")
print("="*60)

# Crear motor
motor = MotorSparseOposiciones()

# Conectar a MySQL
motor.conectar_mysql(
    host='PMYSQL139.dns-servicio.com',
    user='wordpress_6f',
    password='Asesorbd2017?',
    database='7973694_opoujier'
)

# Cargar datos (forzamos reindexación si no hay caché)
if not motor.cargar_cache():
    print("\n🔄 No hay caché, indexando documentos...")
    motor.cargar_constitucion()
    motor.indexar()
else:
    print("\n📂 Caché cargado. Para reindexar, borra la carpeta cache_sparse_oposiciones")

# Bucle de búsquedas
while True:
    consulta = input("\n❓ Pregunta (o 'salir'): ")
    if consulta.lower() == 'salir':
        break
    
    # Buscar con TODOS los módulos activados
    motor.buscar(consulta, top_k=5)

print("\n👋 ¡Hasta pronto!")