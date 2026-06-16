"""M2-B1 — Pipeline de préparation pour le scoring crédit Eckmühl.

À compléter par toi pendant le brief. Le squelette pose les bonnes briques
scikit-learn (ColumnTransformer + Pipeline) mais les listes de features et
les choix d'encodage sont des TODO — c'est ce que ton audit qualité va
trancher.
"""
from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

# ---------------------------------------------------------------------------
# 1 — Remplir les 3 listes de features à partir de ton EDA
# ---------------------------------------------------------------------------
# Une feature peut être :
#   • Numérique continue          → NUMERIC_FEATURES
#   • Catégorielle ordonnée       → ORDINAL_FEATURES (modalités à ordonner)
#   • Catégorielle non ordonnée   → CATEGORICAL_FEATURES (faible cardinalité)
#
# Décide en regardant le notebook (distribution, sens métier).
# Tu peux exclure des features (ex. variable sensible évidente) — argumente
# ce choix dans ton notebook ET ton audit.md. TODO

NUMERIC_FEATURES: list[str] = [
    "duration_months",
    "credit_amount",
    "installment_rate_pct_income",
    "residence_since_years",
    "age",
    "n_existing_credits",
    "n_people_liable",
]
ORDINAL_FEATURES: dict[str, list[str]] = {
    "checking_account_status": [
        "no checking account",
        "< 0 DM",
        "0 to 200 DM",
        ">= 200 DM / salary assignments for at least 1 year",
    ],
    "savings_account": [
        "unknown / no savings",
        "< 100 DM",
        "100-500 DM",
        "500-1000 DM",
        ">= 1000 DM",
    ],
    "employment_since": [
        "unemployed",
        "< 1 year",
        "1-4 years",
        "4-7 years",
        ">= 7 years",
    ],
    "job": [
        "unemployed / unskilled non-resident",
        "unskilled resident",
        "skilled employee / official",
        "management / self-employed / highly qualified",
    ],
}
CATEGORICAL_FEATURES: list[str] = [
    "credit_history",
    "purpose",
    "other_debtors",
    "property",
    "other_installment_plans",
    "housing",
]
TARGET_COLUMN: str = "credit_risk"
TARGET_MAPPING: dict[str, int] = {"good_credit": 0, "bad_credit": 1}


def load_dataset(path: Path) -> tuple[pd.DataFrame, pd.Series]:
    """Charge le CSV German Credit et retourne (X, y).

    Les features sont sélectionnées d'après les 3 listes définies ci-dessus.
    Les colonnes du CSV qui ne sont dans aucune liste sont **droppées**
    — sois explicite sur tes choix.
    """
    df = pd.read_csv(path)
    # TODO (tâche 5 bis — geste « adapter ») : un complément arrive en cours de
    # mission → data/german_credit_supplement.csv (colonne `customer_segment`,
    # même ordre de lignes). Charge-le, joins-le ici par position, décide de sa
    # nature (numérique / ordinale / nominale ?) et ajoute-la à la BONNE liste
    # de features ci-dessus. N'oublie pas ses ~4 % de manquants.
    # (À toi de trouver comment charger et joindre ce complément — c'est le geste « adapter ».)
    y = df[TARGET_COLUMN].map(TARGET_MAPPING)
    if y.isna().any():
        unknown = df.loc[y.isna(), TARGET_COLUMN].unique().tolist()
        raise ValueError(f"Cible non mappée : {unknown}")
    
    supplement_path = Path("data/german_credit_supplement.csv")
    if supplement_path.exists():
        df_supplement = pd.read_csv(supplement_path)
        if len(df_supplement) != len(df):
            raise ValueError("Le complément n'a pas le même nombre de lignes que le CSV principal.")
        df = pd.concat([df, df_supplement], axis=1)
        ORDINAL_FEATURES["customer_segment"] = [
            "basic",
            "plus",
            "premium",
            "private",
        ]  # ← tâche 5 bis : ajoute la feature ici
        # gérer les manquants pour cette nouvelle feature
        df["customer_segment"] = df["customer_segment"].fillna("basic")
        #print("romain: complément german_credit_supplement.csv trouvé → ajout de la feature customer_segment")
    all_features = NUMERIC_FEATURES + list(ORDINAL_FEATURES) + CATEGORICAL_FEATURES
    missing = [c for c in all_features if c not in df.columns]
    if missing:
        raise KeyError(f"Colonnes attendues absentes du CSV : {missing}")
    X = df[all_features].copy()
    return X, y


def build_preprocessor() -> ColumnTransformer:
    """Construit le ColumnTransformer.

    3 branches :
      • num : imputation médiane + scaling
      • ord : imputation modale + ordinal encoding (ordre défini par dict)
      • cat : imputation modale + one-hot
    """
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    ordinal_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            (
                "ordinal",
                OrdinalEncoder(
                    categories=[ORDINAL_FEATURES[c] for c in ORDINAL_FEATURES],
                    handle_unknown="use_encoded_value",
                    unknown_value=-1,
                ),
            ),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, NUMERIC_FEATURES),
            ("ord", ordinal_pipeline, list(ORDINAL_FEATURES)),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def fit_and_save(data_path: Path, output_path: Path) -> None:
    """Fit le pipeline sur tout le dataset et sauve avec joblib.

    Note : on fit ici sur tout le dataset (pas de split) car en M2-B1
    on produit le **pipeline de préparation**, pas un modèle de scoring.
    Le pipeline sera rejoué tel quel sur tout nouveau lot de données.
    """
    X, _y = load_dataset(data_path)
    preprocessor = build_preprocessor()
    preprocessor.fit(X)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(preprocessor, output_path, compress=3)
    print(f"Pipeline saved → {output_path}")


if __name__ == "__main__":
    fit_and_save(
        data_path=Path("data/german_credit_raw.csv"),
        output_path=Path("src/pipeline.joblib"),
    )