from sentence_transformers import SentenceTransformer
import numpy as np

print("🚀 Probando modelo fine-tuneado...")
modelo = SentenceTransformer('./modelo_oposiciones_final')

pruebas = [
    ("Artículo 54. El Defensor del Pueblo es una institución...", 
     "¿Quién puede nombrar al Defensor del Pueblo?"),
    ("Artículo 20. Se reconocen y protegen los derechos: a la libertad de expresión...", 
     "¿Qué artículo regula la libertad de expresión?"),
    ("Artículo 1. España se constituye en un Estado social y democrático de Derecho...", 
     "¿Qué dice el artículo 1 sobre la forma política del Estado?"),
    ("Defensor del Pueblo", 
     "Artículo 54"),
    ("Libertad de expresión", 
     "Artículo 20")
]

print("\n📊 RESULTADOS:")
for i, (art, preg) in enumerate(pruebas, 1):
    emb_art = modelo.encode(art)
    emb_preg = modelo.encode(preg)
    
    # Similitud coseno con numpy
    similitud = np.dot(emb_art, emb_preg) / (np.linalg.norm(emb_art) * np.linalg.norm(emb_preg))
    
    print(f"\n{i}. Artículo: {art[:50]}...")
    print(f"   Pregunta: {preg[:50]}...")
    print(f"   ⚡ SIMILITUD: {similitud:.4f}")

# Comparación con modelo original (opcional)
print("\n" + "="*60)
print("🔄 COMPARANDO CON MODELO ORIGINAL")
modelo_orig = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

for art, preg in pruebas[:2]:
    emb_art_orig = modelo_orig.encode(art)
    emb_preg_orig = modelo_orig.encode(preg)
    sim_orig = np.dot(emb_art_orig, emb_preg_orig) / (np.linalg.norm(emb_art_orig) * np.linalg.norm(emb_preg_orig))
    
    emb_art_fine = modelo.encode(art)
    emb_preg_fine = modelo.encode(preg)
    sim_fine = np.dot(emb_art_fine, emb_preg_fine) / (np.linalg.norm(emb_art_fine) * np.linalg.norm(emb_preg_fine))
    
    print(f"\n📌 {art[:50]}... vs {preg[:50]}...")
    print(f"   Original: {sim_orig:.4f}")
    print(f"   Fine-tuneado: {sim_fine:.4f}")
    print(f"   📈 Mejora: {(sim_fine - sim_orig) * 100:.2f}%")