from motor_sparse import MotorSparseOposiciones

print("🚀 Conectando a MySQL...")
motor = MotorSparseOposiciones()
motor.conectar_mysql(
    host='localhost',
    user='oposiciones_user',
    password='Alameda2024Osuna??',
    database='opoujier'
)

print("📚 Cargando artículos...")
motor.cargar_constitucion()
print(f"✅ {len(motor.documentos)} artículos cargados")

print("🧠 Indexando (puede tardar)...")
motor.indexar()

print("✅ Listo para buscar")
motor.buscar("defensor del pueblo", top_k=3)
