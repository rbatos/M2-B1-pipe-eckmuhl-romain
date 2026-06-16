# test_reload.py (à lancer dans un terminal séparé)
import joblib, pandas as pd

# Recharge le pipeline sérialisé sur disque.
pipe = joblib.load("src/pipeline.joblib")

# Recharge le jeu brut et retire la cible : le pipeline attend uniquement les features.
df = pd.read_csv("data/german_credit_raw.csv").drop(columns=["credit_risk"])

# Fait une transformation sur un petit lot pour vérifier rapidement le rechargement.
out = pipe.transform(df.head(10))

# Vérifie que le pipeline retourne bien le même nombre de lignes en sortie.
assert out.shape[0] == 10, "Reload broken"
print(f"OK — output shape {out.shape}")