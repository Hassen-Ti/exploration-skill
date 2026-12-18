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
- K07.3 partie « donnée » comptée examinée ; lecture paginée laisse du non-lu
- K10.4 juge sans angle cible ; comptes de remplissage et fermeture divergent

### A3 Terminaison, budget, pannes
- K01.4 max_rounds trop petit vs nombre d'angles ; COMPLETE ne peut saturer
- K03.1 aucun point de sauvegarde après phase 1 ; interruption = pas de rapport
- K03.3 compaction vérifiée seulement en phase 1 ; phases suivantes sur résumé
- K03.4 [+question annexe en cours de run répondue sans outil : fin du tour, pas de rapport] aucune règle ne garde le tour actif jusqu'au rapport
- K03.5 pas de plafond temps/outils par rôle ni permissions ; blocage
- K03.6 budget de reprise indéfini : zéro tour ou budget illimité
- K03.7 vérification profondeur 0 épuise le plafond ; sous-causes jamais vérifiables
- K03.8 récursion en profondeur : première branche affame les causes sœurs
- K03.9 pas de contrôle du nombre de verdicts ; verdicts manquants disparaissent
- K03.10 conséquences des pannes définies seulement pour les appels de phase 1
- K07.1 relance immédiate sans classes d'erreur : rafale 429 termine la phase 1
- K07.10 budget seulement en tours ; temps/tokens jamais estimés ni plafonnés
- K10.1 prédicat de compaction non borné : compaction antérieure stoppe au tour 0

### A8 Déclenchement, mode, packaging
- U1 [user] description de plugin.json tronquée au milieu d'une phrase
- K04.8 départage des modes non ordonné : une demande, deux modes
- K08.1 indices de déclenchement après 232 caractères ; routage seulement dans le corps
- K08.2 signal implicite = échantillon de six mots, décalé de la description
- K08.3 invocation explicite ignore la demande de brièveté ; pas de syntaxe d'arguments
- K08.4 pas de porte d'urgence hors santé ; incident attend des heures
- K08.5 délimiteurs n'enveloppent pas le contenu auto-récupéré ; injection = tours vides
- K08.6 vérificateur peut exécuter du code non fiable avec les identifiants
- K08.8 règle de confidentialité sans méthode d'expurgation ; requêtes seulement
- K08.9 pas de version du skill ; runs et reprises non traçables
- K08.10 pas de chemin d'installation ; annuaire refuse (licence, README)

### A2 Déduplication et liste d'exclusion
- K02.1 pas de DUP intra-lot ni dédup globale ; jumeaux bloquent vérification
- K02.2 sous-investigations sans exclusions globales ; doublons inter-niveaux
- K02.3 items rejetés exclus à vie quel que soit le motif
- K02.4 clé d'identité sans localisation ; instances répétées perdues en DUP
- K02.5 pas de règle d'atomicité ni verdict SPLIT ; items composés
- K02.6 règles d'identité générateur/juge différentes ; label canonique non spécifié
- K02.8 compaction « covered: … » avec perte casse le matching DUP
- K02.10 COMPLETE dédoublonne contre une prose qui grossit ; « mentionné » = couvert
- K09.1 texte d'angle écrit par l'orchestrateur ré-ancre sur du déjà couvert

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
- K07.2 pas d'instantané de l'objet ; modifications font dériver les localisateurs
- K08.7 règle sans effet de bord ambiguë pour lecture seule prod et requêtes payantes
- K09.3 preuves présentes seulement dans le chat n'atteignent jamais les rôles
- K09.7 accessibilité des preuves affirmée au cadrage, jamais sondée

### A7 Orchestration et état
- K02.9 état d'exclusion non persisté ; reprise le reconstruit avec perte
- K03.2 charges transitent par le contexte orchestrateur ; compaction stoppe le run
- K07.4 dossier du run relatif, slug improvisé, collision même jour
- K07.5 récursion déléguée à un sous-agent : pas d'outil Agent, compteurs perdus
- K07.6 aucune politique série/parallèle/lot/arrière-plan des appels de rôles
- K07.9 présence/surface non définies ; run sans tête bloqué sur question de cadrage
- K09.2 sorties des rôles relayées en retapant : pertes, filtrage non journalisé
- K09.6 interdiction globale des skills bloque les skills de preuve ; prose seule
- K10.2 corrections de cadrage et nouveaux items en cours de run : aucune règle
- K10.3 les rôles peuvent lire le dossier du run ; fraîcheur seulement par prompt
- K10.5 vérificateurs concurrents partagent arbre, HEAD, ports
- K10.7 sous-investigations héritent des statuts d'angles ; tours du log sans clé

### A4 Reproductibilité
- K04.1 prompts juge/vérificateur/rédacteur improvisés, pas de gabarits verbatim
- K04.2 type de sous-agent et modèle par rôle non fixés ni journalisés
- K04.3 ordre de vérification sous plafond 15 repose sur jugements non notés
- K04.5 juge sans calibration des cas limites ni défaut en cas de doute
- K04.6 COMPLETE : aucun test séparant correctif intégrable et décision
- K04.10 « espace étroit » baisse max_rounds sans seuil ni valeur
- K07.7 compteurs et tests d'arrêt calculés par le modèle ; pas de script d'état
- K07.8 instructions ambiantes (CLAUDE.md, préférences) écrasent les sorties des rôles
- K09.5 durée de vie du juge non fixée : juge persistant dédoublonne de mémoire
- K10.6 bascule de modèle en cours de run non détectée ni journalisée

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
- K09.4 rédacteur sans liste d'entrées ; données de COVERAGE non acheminées

## REJECTED (code)
- C06.8 OFFTOPIC remèdes et ACTION multi-items : actionnabilité, hors G1–G7

## ANGLES
- A1 ouvert, A2 ouvert, A3 ouvert, A4 ouvert, A5 ouvert, A6 ouvert, A7 ouvert, A8 ouvert
