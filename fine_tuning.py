from sentence_transformers import SentenceTransformer, InputExample, losses
from torch.utils.data import DataLoader
import json
import torch
import os

print("="*60)
print("🚀 INICIANDO FINE-TUNING DEL MODELO")
print("="*60)

# ============================================
# 1. VERIFICAR GPU DISPONIBLE
# ============================================
print("\n🔍 Verificando hardware...")
if torch.cuda.is_available():
    print(f"✅ GPU disponible: {torch.cuda.get_device_name(0)}")
    device = 'cuda'
else:
    print("⚠️ GPU no disponible, usando CPU (será más lento)")
    device = 'cpu'

# ============================================
# 2. CARGAR MODELO EXPERTO LEGAL
# ============================================
print("\n📥 Cargando modelo littlejohn-ai/bge-m3-spa-law-qa...")
try:
    modelo = SentenceTransformer('littlejohn-ai/bge-m3-spa-law-qa')
    print(f"✅ Modelo cargado. Dimensiones: {modelo.get_sentence_embedding_dimension()}")
except Exception as e:
    print(f"❌ Error cargando modelo: {e}")
    print("   Usando modelo multilingüe como fallback...")
    modelo = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

# ============================================
# 3. CARGAR DATASET
# ============================================
print("\n📂 Cargando dataset...")
try:
    with open('dataset_entrenamiento.json', 'r', encoding='utf-8') as f:
        pares = json.load(f)
    print(f"✅ Cargados {len(pares)} pares")
except Exception as e:
    print(f"❌ Error cargando dataset: {e}")
    exit()

# Convertir a InputExamples
ejemplos = []
for i, par in enumerate(pares):
    try:
        ejemplos.append(InputExample(
            texts=[str(par['texto1']), str(par['texto2'])],
            label=float(par['label'])
        ))
    except Exception as e:
        print(f"⚠️ Error en par {i}: {e}")

print(f"✅ Preparados {len(ejemplos)} ejemplos para entrenamiento")

# ============================================
# 4. PREPARAR ENTRENAMIENTO
# ============================================
print("\n⚙️ Preparando entrenamiento...")

dataloader = DataLoader(ejemplos, batch_size=8, shuffle=True)
loss = losses.CosineSimilarityLoss(modelo)

# ============================================
# 5. ENTRENAR (FINE-TUNING)
# ============================================
print("\n🧠 ENTRENANDO...")
print("   Esto puede tardar 15-30 minutos dependiendo de tu hardware")
print("   (Verás una barra de progreso durante el entrenamiento)\n")

try:
    modelo.fit(
        train_objectives=[(dataloader, loss)],
        epochs=3,
        warmup_steps=100,
        output_path='./checkpoints',
        show_progress_bar=True,
        use_amp=True  # Aceleración si hay GPU
    )
    print("\n✅ Entrenamiento completado!")
except Exception as e:
    print(f"\n❌ Error durante el entrenamiento: {e}")
    exit()

# ============================================
# 6. GUARDAR MODELO FINAL
# ============================================
print("\n💾 Guardando modelo final...")
try:
    modelo.save('./modelo_oposiciones_final')
    print("✅ Modelo guardado en ./modelo_oposiciones_final")
except Exception as e:
    print(f"❌ Error guardando modelo: {e}")

# ============================================
# 7. PROBAR EL MODELO
# ============================================
print("\n🧪 Probando el modelo con ejemplos...")

# Cargar el modelo guardado para probar
try:
    modelo_test = SentenceTransformer('./modelo_oposiciones_final')
except:
    modelo_test = modelo

pruebas = [
    ("Artículo 54. El Defensor del Pueblo es una institución...", 
     "¿Quién puede nombrar al Defensor del Pueblo?"),
    ("Artículo 20. Se reconocen y protegen los derechos: a la libertad de expresión...", 
     "¿Qué artículo regula la libertad de expresión?"),
    ("Artículo 1. España se constituye en un Estado social y democrático de Derecho...", 
     "¿Qué dice el artículo 1 sobre la forma política del Estado?")
]

print("\n📊 RESULTADOS:")
for i, (art, preg) in enumerate(pruebas, 1):
    emb_art = modelo_test.encode(art)
    emb_preg = modelo_test.encode(preg)
    
    # Similitud coseno
    similitud = (emb_art @ emb_preg.T) / (emb_art.norm() * emb_preg.norm())
    
    print(f"\n{i}. Artículo: {art[:70]}...")
    print(f"   Pregunta: {preg[:70]}...")
    print(f"   ⚡ SIMILITUD: {similitud:.4f}")

# ============================================
# 8. COMPARACIÓN CON MODELO ORIGINAL (OPCIONAL)
# ============================================
print("\n🔄 Comparando con modelo original...")
modelo_original = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

for art, preg in pruebas[:1]:  # Solo primera prueba
    emb_art_orig = modelo_original.encode(art)
    emb_preg_orig = modelo_original.encode(preg)
    sim_orig = (emb_art_orig @ emb_preg_orig.T) / (emb_art_orig.norm() * emb_preg_orig.norm())
    
    emb_art_fine = modelo_test.encode(art)
    emb_preg_fine = modelo_test.encode(preg)
    sim_fine = (emb_art_fine @ emb_preg_fine.T) / (emb_art_fine.norm() * emb_preg_fine.norm())
    
    print(f"\n📊 COMPARACIÓN:")
    print(f"   Modelo original: {sim_orig:.4f}")
    print(f"   Modelo fine-tuneado: {sim_fine:.4f}")
    print(f"   Mejora: {(sim_fine - sim_orig) * 100:.2f}%")

print("\n" + "="*60)
print("✅ ¡FINE-TUNING COMPLETADO!")
print("="*60)
print("\n📌 Para usar el modelo en tu buscador:")
print("   En app.py, cambia motor.inicializar_modelo() por:")
print("   from sentence_transformers import SentenceTransformer")
print("   motor.modelo = SentenceTransformer('./modelo_oposiciones_final')")