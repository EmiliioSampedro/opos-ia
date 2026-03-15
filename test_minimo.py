from motor_sparse import MotorSparseOposiciones

print("🔧 PRUEBA MÍNIMA")
print("="*50)

# Crear motor
motor = MotorSparseOposiciones()

# Conectar
motor.conectar_mysql(
    host='PMYSQL139.dns-servicio.com',
    user='wordpress_6f',
    password='Asesorbd2017?',
    database='7973694_opoujier'
)

# Cargar caché
if not motor.cargar_cache():
    motor.cargar_constitucion()
    motor.indexar()

# Probar búsqueda SIN argumentos adicionales
print("\n🔍 Prueba 1: SIN argumentos extra")
motor.buscar("defensor del pueblo")

print("\n🔍 Prueba 2: CON argumentos por posición")
motor.buscar("defensor del pueblo", 5, True, True, True)

print("\n✅ Pruebas completadas")