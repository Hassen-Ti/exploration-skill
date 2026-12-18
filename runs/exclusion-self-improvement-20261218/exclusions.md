# Liste d'exclusion (compacte, ≤ 12 mots par item, groupée par angle)

## KEPT

### A1 Exhaustivité et saturation
- K01.1 compteur global de tours vides déclare saturation avec angles productifs ouverts
- K01.2 un seul tour vide (même tout NOTEST) ferme l'angle définitivement
- K01.3 ordonnancement « moins rempli » affame angles riches ; surplus >10 perdu
- K01.5 partition des angles non validée ; recherche d'angles manquants rare
- K01.6 pas de tirage indépendant ; reste non estimé avant saturation
- K01.7 fermeture/couverture par angle, pas par angle × partie de l'objet
- K01.8 arrêt EXPLAIN ignore la part inexpliquée mesurée
- K01.9 COMPLETE : angles fermés jamais rouverts ; ajouts jamais réaudités
- K01.10 causes confirmées au-delà du top 3 non approfondies en silence

### A3 Terminaison, budget, pannes
- K01.4 max_rounds trop petit vs nombre d'angles ; COMPLETE ne peut saturer

### A8 Déclenchement, mode, packaging
- U1 [user] description de plugin.json tronquée au milieu d'une phrase

### A2 Déduplication et liste d'exclusion
- K02.1 pas de DUP intra-lot ni dédup globale ; jumeaux bloquent vérification
- K02.2 sous-investigations sans exclusions globales ; doublons inter-niveaux
- K02.3 items rejetés exclus à vie quel que soit le motif
- K02.4 clé d'identité sans localisation ; instances répétées perdues en DUP
- K02.5 pas de règle d'atomicité ni verdict SPLIT ; items composés
- K02.6 règles d'identité générateur/juge différentes ; label canonique non spécifié
- K02.8 compaction « covered: … » avec perte casse le matching DUP
- K02.10 COMPLETE dédoublonne contre une prose qui grossit ; « mentionné » = couvert

### A5 Vérification et preuves
- K02.7 fusions détachent l'énoncé de sa vérification ; statut conservé

### A7 Orchestration et état
- K02.9 état d'exclusion non persisté ; reprise le reconstruit avec perte

## REJECTED (code)

## ANGLES
- A1 ouvert, A2 ouvert, A3 ouvert, A4 ouvert, A5 ouvert, A6 ouvert, A7 ouvert, A8 ouvert
