import PyPDF2

# Ruta de tu PDF
ruta_pdf = r"C:\IAS\busqueda_semantica_interna\pdfs\Tema1.pdf"

print("🔍 LEYENDO PDF:")
print("="*50)

try:
    with open(ruta_pdf, 'rb') as archivo:
        lector = PyPDF2.PdfReader(archivo)
        
        print(f"📄 Número de páginas: {len(lector.pages)}")
        print("="*50)
        
        # Leer solo las primeras 3 páginas
        for i, pagina in enumerate(lector.pages[:3]):
            texto = pagina.extract_text()
            print(f"\n--- PÁGINA {i+1} ---")
            print(texto[:500])  # Primeros 500 caracteres
            print("-"*30)
            
            # Buscar la palabra "derechos"
            if "derechos" in texto.lower():
                print("✅ ¡Encontré 'derechos' en esta página!")
            
except Exception as e:
    print(f"❌ Error: {e}")

input("\nPresiona Enter para salir...")