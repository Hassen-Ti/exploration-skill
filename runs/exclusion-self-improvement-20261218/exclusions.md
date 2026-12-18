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
- K03.1 aucun point de sauvegarde après phase 1 ; interruption = pas de rapport
- K03.3 compaction vérifiée seulement en phase 1 ; phases suivantes sur résumé
- K03.4 aucune règle ne garde le tour actif jusqu'au rapport
- K03.5 pas de plafond temps/outils par rôle ni permissions ; blocage
- K03.6 budget de reprise indéfini : zéro tour ou budget illimité
- K03.7 vérification profondeur 0 épuise le plafond ; sous-causes jamais vérifiables
- K03.8 récursion en profondeur : première branche affame les causes sœurs
- K03.9 pas de contrôle du nombre de verdicts ; verdicts manquants disparaissent
- K03.10 conséquences des pannes définies seulement pour les appels de phase 1

### A8 Déclenchement, mode, packaging
- U1 [user] description de plugin.json tronquée au milieu d'une phrase
- K04.8 départage des modes non ordonné : une demande, deux modes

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
- K04.4 rivals(c) non défini : même preuve bascule confirmé/cohérent
- K04.7 drapeau sujet réglementé : qui, quand, portée run vs item
- K05.1 pas de statut ni de localisateur pour une absence vérifiée
- K05.2 confirmation et re-contrôle testent la présence, pas le soutien
- K05.3 juge sans l'objet ; localisateurs non contrôlés jusqu'au rapport
- K05.4 réfutations jamais re-contrôlées et pourtant définitives
- K05.5 « réfuté » n'exige pas que les données puissent montrer X
- K05.6 réconciliation renvoie un item USER vérifié en RULED OUT
- K05.7 plafond fixe 15 vs liste gardée illimitée ; part vérifiée cachée
- K05.9 pas de règle de qualité des sources hors sujets réglementés
- K05.10 sorties des contrôles exécutés jamais sauvegardées

### A7 Orchestration et état
- K02.9 état d'exclusion non persisté ; reprise le reconstruit avec perte
- K03.2 charges transitent par le contexte orchestrateur ; compaction stoppe le run

### A4 Reproductibilité
- K04.1 prompts juge/vérificateur/rédacteur improvisés, pas de gabarits verbatim
- K04.2 type de sous-agent et modèle par rôle non fixés ni journalisés
- K04.3 ordre de vérification sous plafond 15 repose sur jugements non notés
- K04.5 juge sans calibration des cas limites ni défaut en cas de doute
- K04.6 COMPLETE : aucun test séparant correctif intégrable et décision
- K04.10 « espace étroit » baisse max_rounds sans seuil ni valeur

### A6 Rapport
- K04.9 « vérifié » conditionne VERDICT mais n'est pas un statut
- K05.8 poids, part expliquée, donnée manquante : aucun rôle ne les produit
- K06.1 réconciliation après rédaction ; déclassements n'atteignent pas VERDICT/ACTION
- K06.2 pas de budget de longueur, classement ni débordement du rapport
- K06.3 règles de placement se contredisent avec « une seule section »
- K06.4 langue du rapport vs citations verbatim casse le re-contrôle
- K06.5 rapport COMPLETE cache le but et les limites supposés
- K06.6 section REJECTED de COMPLETE rejoue le remplissage du juge
- K06.7 VERDICT ne distingue pas rien trouvé, non prouvé, run tronqué
- K06.8 rapport repris ne marque pas les ajouts ; écrase le précédent
- K06.9 résumé final dans le chat = second rapport non réconcilié

## REJECTED (code)
- C06.8 OFFTOPIC remèdes et ACTION multi-items : actionnabilité, hors G1–G7

## ANGLES
- A1 ouvert, A2 ouvert, A3 ouvert, A4 ouvert, A5 ouvert, A6 ouvert, A7 ouvert, A8 ouvert
