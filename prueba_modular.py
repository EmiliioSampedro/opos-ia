"""
Script para probar el motor modular
"""
import sys
sys.path.append('.')  # Para que encuentre el modulo

from motor_sparse import MotorSparseOposiciones

def main():
    motor = MotorSparseOposiciones()
    
    # Conectar
    motor.conectar_mysql(
        host='PMYSQL139.dns-servicio.com',
        user='wordpress_6f',
        password='Asesorbd2017?',
        database='7973694_opoujier'
    )
    
    # Cargar datos (desde cache o BD)
    if not motor.cargar_cache():
        motor.cargar_constitucion()
        motor.indexar(max_active_dims=64)
    
    # Busquedas de prueba
    while True:
        print("\n" + "="*60)
        print("MENU DE CONFIGURACION")
        print("="*60)
        print("1. Buscar con TODOS los modulos (recomendado)")
        print("2. Buscar SIN pesos legales")
        print("3. Buscar SIN deteccion de frases")
        print("4. Buscar SIN filtro de ruido")
        print("5. Buscar solo lo basico (sin modulos)")
        print("6. Salir")
        
        opcion = input("\nElige opcion (1-6): ")
        
        if opcion == "6":
            break
        
        configs = {
            "1": {"nombre": "TODOS los modulos", "pesos": True, "frases": True, "filtro": True},
            "2": {"nombre": "SIN pesos legales", "pesos": False, "frases": True, "filtro": True},
            "3": {"nombre": "SIN deteccion de frases", "pesos": True, "frases": False, "filtro": True},
            "4": {"nombre": "SIN filtro de ruido", "pesos": True, "frases": True, "filtro": False},
            "5": {"nombre": "SIN modulos (solo base)", "pesos": False, "frases": False, "filtro": False},
        }
        
        if opcion in configs:
            config = configs[opcion]
            print(f"\nModo: {config['nombre']}")
            
            consulta = input("\nPregunta: ")
            if consulta:
                motor.buscar(
                    consulta,
                    top_k=5,
                    aplicar_pesos=config['pesos'],
                    aplicar_frases=config['frases'],
                    aplicar_filtro=config['filtro']
                )
        else:
            print("Opcion no valida")

if __name__ == "__main__":
    main()