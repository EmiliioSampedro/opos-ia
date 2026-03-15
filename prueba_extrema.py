from motor_sparse import MotorSparseOposiciones

print("🚀 PRUEBA EXTREMA")
print("="*50)

motor = MotorSparseOposiciones()

motor.conectar_mysql(
    host='PMYSQL139.dns-servicio.com',
    user='wordpress_6f',
    password='Asesorbd2017?',
    database='7973694_opoujier'
)

if not motor.cargar_cache():
    motor.cargar_constitucion()
    motor.indexar()

while True:
    consulta = input("\n❓ Pregunta (o 'salir'): ")
    if consulta.lower() == 'salir':
        break
    motor.buscar(consulta, top_k=5)