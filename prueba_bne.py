from transformers import AutoTokenizer, AutoModel
import torch
import numpy as np

print("🚀 Probando modelo BNE (PlanTL-GOB-ES/roberta-base-bne)")
print("="*60)

# Forzar el uso del tokenizador lento (slow tokenizer)
print("Cargando modelo con slow tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(
    "PlanTL-GOB-ES/roberta-base-bne",
    use_fast=False  # ¡ESTA ES LA CLAVE!
)
model = AutoModel.from_pretrained("PlanTL-GOB-ES/roberta-base-bne")
print("✅ Modelo cargado")

# Función para obtener embedding
def obtener_embedding(texto):
    inputs = tokenizer(texto, return_tensors="pt", truncation=True, max_length=512)
    with torch.no_grad():
        outputs = model(**inputs)
    embedding = outputs.last_hidden_state.mean(dim=1).squeeze().numpy()
    return embedding

def similitud_coseno(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

# Textos de prueba
textos_prueba = {
    "defensor": "El Defensor del Pueblo es una institución que protege los derechos de los ciudadanos.",
    "art54": "Artículo 54. El Defensor del Pueblo es un alto comisionado de las Cortes Generales.",
    "libertad": "La libertad de expresión es un derecho fundamental recogido en el artículo 20.",
    "art20": "Artículo 20. Se reconocen y protegen los derechos a la libertad de expresión.",
    "tribunal": "El Tribunal Constitucional es el intérprete supremo de la Constitución.",
    "art159": "Artículo 159. El Tribunal Constitucional se compone de 12 miembros.",
}

embeddings = {}
for clave, texto in textos_prueba.items():
    embeddings[clave] = obtener_embedding(texto)
    print(f"📊 Embedding '{clave}': {embeddings[clave].shape}")

# Probar similitudes
print("\n" + "="*60)
print("🔍 PRUEBAS DE SIMILITUD SEMÁNTICA")
print("="*60)

pares_prueba = [
    ("defensor", "art54", "Defensor del Pueblo vs Art.54"),
    ("libertad", "art20", "Libertad de expresión vs Art.20"),
    ("tribunal", "art159", "Tribunal Constitucional vs Art.159"),
    ("defensor", "libertad", "Defensor vs Libertad (debería ser menor)"),
]

for a, b, desc in pares_prueba:
    sim = similitud_coseno(embeddings[a], embeddings[b])
    print(f"\n📌 {desc}")
    print(f"   Similitud: {sim:.4f}")

# Probar tokenización
print("\n" + "="*60)
print("🔤 ANÁLISIS DE TOKENIZACIÓN")
print("="*60)

terminos = ["expresión", "presidente", "libertad", "defensor", "tribunal", "constitucional"]

for termino in terminos:
    tokens = tokenizer.tokenize(termino)
    ids = tokenizer.convert_tokens_to_ids(tokens)
    print(f"\n📌 '{termino}'")
    print(f"   Tokens: {tokens}")
    print(f"   IDs: {ids}")