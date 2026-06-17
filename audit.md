# Audit Banque Eckmühl — Pipeline scoring crédit conso

> Document à rendre au DPO Klaus Eichmann. **Max 2 pages.**
> Public cible : DPO non-technicien — vocabulaire métier, pas de jargon scikit-learn.

## 1. Verdict qualité

1. **Cible déséquilibrée (70 % `good_credit` vs 30 % `bad_credit`)** :
  Risque: un futur modèle peut favoriser la classe majoritaire et sous-detecter les mauvais crédits.
  Traitement realise à ce stade: constat documenté dans l'audit (pas de reequilibrage en M2-B1, car on construit le pipeline de préparation uniquement).
  Recommandation DPO: exiger un suivi séparé des performances sur `bad_credit` (précision, recall, taux d'erreur) avant toute mise en production.

2. **Distribution très asymétrique de `credit_amount`** :
  (médiane 2319.5, Q3 3972.25, max 18424). Présence d'une longue queue droite.
  Risque: sensibilité aux valeurs extremes pour certains algorithmes.
  Traitement pipeline: numériques standardisés (`StandardScaler`) après imputation mediane.
  Recommandation DPO: demander une revue métier des dossiers très élevés (au-dela du P95/P99) pour vérifier qu'ils ne créent pas des décisions systématiquement défavorables à certains profils.

3. **Valeurs extrêmes marquées sur `credit_amount`** :
  Risque: instabilité des moyennes et des seuils de décision si non encadré.
  Traitement pipeline: conservation des valeurs (signal métier potentiel), avec normalisation pour limiter l'effet d'échelle.
  Recommandation DPO: faire valider une politique explicite de traitement des outliers et documenter l'impact légal potentiel.

4. **Hétérogénéité de structure entre sous-groupes sur `personal_status_sex`** :
  Risque: structure de données non uniforme selon les groupes sensibles.
  Traitement pipeline: variable sensible exclue des features modélisables.
  Recommandation DPO: imposer un controle périodique par sous-groupes sensibles sur les décisions finales (et pas seulement sur les variables d'entrée), avec trace d'audit conservée.

5. **Point positif de qualité: 0 valeur manquante explicite** sur le fichier principal (1000 lignes, 21 colonnes). Vigilance maintenue sur les manquants implicites (ex. modalités de type "unknown / no savings").
  Recommandation DPO: classifier les modalités "unknown" comme données à risque et suivre leur fréquence mensuelle par canal/agence pour détecter une dérive de collecte.

## 2. Verdict éthique

1. **Alerte sur `foreign_worker` (DI = 0.777, seuil 4/5 = 0.8).**
  Taux d'accés à `good_credit`:
  - groupe `no`: 89.2 %
  - groupe `yes`: 69.3 %
  Ecart: ~19.9 points en défaveur du groupe `yes`.
  Recommandation DPO: ouvrir un examen de conformité prioritaire (base legale, nécéssité/proportionnalité, tests d'impact) avant tout usage opérationnel.

2. **Alerte forte sur l'age (`age_group`) avec DI = 0.759.**
  Taux d'acces à `good_credit`:
  - `<25`: 57.9 % (groupe le plus pénalisé)
  - `25-35`: 70.4 %
  - `35-50`: 76.3 % (groupe le plus favorisé)
  - `50+`: 72.6 %
  Le signal provient surtout du désavantage des moins de 25 ans.
  Recommandation DPO: exiger une justification métier formelle des règles liées à l'age et imposer un seuil d'alerte avec revue humaine quand le DI passe sous 0.8.

3. **Pas d'alerte au seuil 4/5 sur le genre** (`sex`, DI = 0.897),
  mais **variable source composite** (`personal_status_sex` mélange sexe et statut marital), ce qui limite l'interprétabilité et la surveillance fine.
  Recommandation DPO: demander la séparation de la variable en 2 champs et la mise à jour du registre de traitement pour garantir une auditabilité par critère sensible.

## 3. Recommandations

1. **Gouvernance des variables sensibles**: ne pas utiliser `foreign_worker` et `personal_status_sex` comme variables de scoring en production tant que l'analyse de conformité n'est pas tranchée.

2. **Qualité de collecte**: séparer `personal_status_sex` en deux champs (`sex`, `marital_status`) pour permettre des controles de biais plus précis et auditables.

3. **Pilotage du biais en exploitation**: suivre mensuellement les DI (`foreign_worker`, `age_group`) avec seuil d'alerte automatique à 0.8.

4. **Préparation modélisation (étape suivante)**: traiter le déséquilibre de la cible lors de l'entrainement (pondération de classes, métriques adaptées type recall/F1 de la classe `bad_credit`).

5. **Traiter le fichier complémentaire** (`german_credit_supplement.csv`):
  clarifier l'usage de `customer_segment`, sa gestion des manquants (~4 %) et figer son impact dans le contrat de colonnes en sortie.

## 4. Limites de cet audit

- Pas de mitigation des biais à ce stade (conforme au cadre M2-B1).
- Pas de test de robustesse sur dataset d'évaluation séparé (déjà discutév avec Karim).
- Pas d'évaluation prédictive sur jeu de test séparé (pas de modèle de scoring entrainé ici, uniquement la préparation).
- Pas d'analyse causale (les DI mesurent des écarts, pas une intention discriminatoire).
- Pas d'analyse intersectionnelle approfondie (ex. age x statut migratoire).
- Sensibilité possible au contexte historique du dataset German Credit (représentativité à revalider pour un usage actuel).

---

*Audit produit par Romain boosté à l'IA, 2026-06-17, dans le cadre du brief M2-B1 ATOS.*