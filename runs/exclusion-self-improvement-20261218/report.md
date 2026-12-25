# Rapport — exclusion-exploration appliqué à lui-même (v1, EXPLORE, 2026-12-18)

## QUESTION

Quelles sont toutes les failles et tous les manques du plugin `exclusion-exploration` (SKILL.md v1 + plugin.json v1) qui l'empêchent d'atteindre l'objectif : une méthode qui explore un sujet de façon exhaustive et sans doublons, en orchestrant des agents qui ne repassent jamais sur ce qui est déjà couvert, et qui aboutit à chaque fois, avec la même fiabilité, à un rapport court d'insights vérifiés ?

## VERDICT

Tel qu'écrit, v1 n'atteint pas son objectif : 13 failles sont confirmées, dont 5 de sévérité haute (« saturation » déclarée alors que des angles productifs restent ouverts, budget de 10 tours trop petit pour le nombre d'angles, aucun dédoublonnage à l'intérieur d'un lot, aucun point de sauvegarde après la phase 1, rapport sans budget de longueur). Les 8 autres failles confirmées touchent la fermeture des angles, la recherche d'angles manquants, la calibration du juge, le contrôle des localisateurs, la part vérifiée, l'état de la boucle, la description de déclenchement et la description tronquée de plugin.json.

## KEPT

94 items gardés : 15 vérifiés (13 « vérifié : confirmé », 2 « cohérent, non discriminé »), 79 « non vérifié (budget) ». Pour chaque item non vérifié, le mécanisme, la prédiction (comment le tester), le localisateur et l'idée de correctif sont dans `rounds/rNN-verdicts.md` (NN = les deux chiffres de l'id).

### Vérifiés

Format : id (statut) → constat → preuve (localisateur) → sévérité.

- **K01.1** (vérifié : confirmé) → un compteur global de tours vides déclare « saturation » alors que des angles productifs restent ouverts → SKILL.v1.md:134 "if empty_rounds = 2: stop = "saturation" ; break out of PHASE 1" ; simulation à 6 angles : arrêt au tour 7, 3 angles productifs jamais revus, 3 tours sur 10 inutilisés → haute
- **K01.4** (vérifié : confirmé) → max_rounds trop petit pour le nombre d'angles : saturation inatteignable, angles COMPLETE jamais essayés → SKILL.v1.md:39 "`max_rounds` = 10 per loop, `max_total_rounds` = 30 across all levels" ; simulation exhaustive (1024 motifs) : avec 8+3 angles, les 1024 finissent en « budget » avec au moins 1 angle jamais essayé ; ce run finit en « budget » au tour 10, les 8 angles ouverts → haute
- **K02.1** (vérifié : confirmé) → pas de code DUP intra-lot ni de passe de dédoublonnage globale : deux jumeaux d'un même lot sont gardés et se bloquent mutuellement en vérification → SKILL.v1.md:62 "`DUP(<kept twin>)`: same mechanism as a kept item." (test seulement contre un item déjà gardé) ; simulation hausse de prix +30 % : les deux jumeaux confirmés (2 vérifications sur 15) ou tous deux en TO SETTLE ; ce run a dû ajouter le code lui-même (prompts/judge.md:26) → haute
- **K03.1** (vérifié : confirmé) → aucun point de sauvegarde après la phase 1 : une interruption ou une session close ne laisse ni rapport ni résultat de vérification → SKILL.v1.md:286 "Append each round to `log.md` as soon as it ends: the angle, the object part given, the raw candidates, the judge's verdicts and codes." (les tours seulement) ; simulation : arrêt après le tour 9 ou après la vérification 15 → pas de report.md, 0 résultat sur disque, aucun marqueur de phase ; ce run : aucun fichier écrit entre 09:17 et 11:53 → haute
- **K03.4** (cohérent, non discriminé) → aucune règle ne garde le tour actif jusqu'au rapport ; les messages imposés en cours de run invitent à finir le tour [+ détail fusionné au tour 10 : une question annexe en cours de run, répondue sans outil, termine le tour sans rapport] → SKILL.v1.md:42 "send it to them in one message (question as read, mode, angles, budget) and continue without waiting" ; lus largement, :42, :159 et :206 interdisent l'arrêt avant le rapport, lus étroitement non ; plugin.v1.json n'a pas de Stop hook → haute
- **K06.2** (vérifié : confirmé) → ni budget de longueur, ni classement, ni règle de débordement : la longueur du rapport suit la liste gardée, pas les insights → SKILL.v1.md:247 "every kept item goes there with its status (verified / assessed / not verified), its relevance and how to test it." ; ce run : 94 entrées dans KEPT, dont au moins 79 non vérifiées → haute
- **K01.2** (vérifié : confirmé) → un seul tour vide, même un lot entièrement rejeté pour qualité, ferme l'angle pour de bon → SKILL.v1.md:157 "That covers a generator that answered zero and a batch that was entirely rejected, merged as DUP or restated an existing decision." ; simulation : un angle dont le seul tour rend 5 NOTEST est fermé au tour 2 et jamais revu → moyenne
- **K01.5** (vérifié : confirmé) → la partition des angles n'est jamais validée ; la recherche d'angles manquants est rare, sans prompt propre et non jugée → SKILL.v1.md:132 "new_angles ← fresh_generator(question, exclude = known angles)" ; simulation à 8 angles sur 1024 séquences : :132 ne s'exécute que dans 35 ; ce run : jamais appelée, aucun angle n'ayant fermé → moyenne
- **K03.9** (cohérent, non discriminé) → pas de contrôle de complétude des sorties de rôle : les verdicts sautés disparaissent, les items tronqués deviennent des rejets NOTEST → SKILL.v1.md:207 "If a role call errors, times out or returns malformed output, retry it once." ; « malformed » n'est pas défini : la faille disparaît si l'orchestrateur traite une réponse partielle comme malformée ; simulation : 8 verdicts rendus pour 10 candidats, les 2 sautés ne figurent nulle part → moyenne
- **K04.5** (vérifié : confirmé) → le juge n'a ni calibration des cas limites ni règle par défaut en cas de doute → SKILL.v1.md:71 "Fixed criteria and codes are what make the verdict the same from one run to the next." (seuls exemples : deux cas nets, :75) ; ce run : barre de garde improvisée (prompts/judge.md:32), le seul rejet tranché par elle, 44 notes « Distinct from … » sans règle calibrée → moyenne
- **K05.3** (vérifié : confirmé) → le juge ne voit jamais l'objet : les localisateurs des générateurs ne sont pas contrôlés et restent affichés pour les items non vérifiés → SKILL.v1.md:60 "the kept list, the rejected list with reasons, the decisions list in COMPLETE, and the whole round's batch, in one call." ; ce run : 90 des 106 paires citation+ligne correspondent ; deux items gardés (r05-verdicts.md:64, r06-verdicts.md:8) citent :100 comme "adds nothing", alors que le texte dit "adding nothing" → moyenne
- **K05.7** (vérifié : confirmé) → plafond fixe de 15 vérifications contre une liste gardée illimitée ; la part vérifiée n'est jamais affichée → SKILL.v1.md:140 "for c in kept + USER items, in that order, while verifications_used < 15:" ; COVERAGE de v1 sans champ « vérifiés k / n » (:238) ; ce run : 15 sur 94 → moyenne
- **K07.7** (vérifié : confirmé) → compteurs, choix d'angle et tests d'arrêt sont calculés par le modèle à chaque tour, sans fichier d'état ni script → SKILL.v1.md:117 "angle ← an untried angle first, else the least-filled open angle" ; ce run : au tour 9, compter par classement du juge donne A7, compter par rendement de tour donne A6, et le texte ne dit pas lequel → moyenne
- **K08.1** (vérifié : confirmé, en partie) → les indices de déclenchement commencent au caractère 232 de la description ; « high stakes » et la priorité de deep-research n'existent que dans le corps → SKILL.v1.md:3 ("Use when" au caractère 232, ni "high stakes" ni "deep-research") ; SKILL.v1.md:16 "or high stakes. Otherwise answer directly and offer the loop in one line." ; la coupe de la liste des skills à ~200 caractères touche d'autres skills (184 à 194) mais n'a pas été reproduite pour celui-ci → moyenne
- **U1** (vérifié : confirmé ; fourni par l'utilisateur) → la description de plugin.json est tronquée au milieu d'une phrase → plugin.v1.json:1 "qu'est-ce qu'on a oubli\u00e9, liste d'exclusion, couvrir"}" ; exactement 500 caractères, préfixe strict des 800 de SKILL.v1.md:3 ; le validateur passe (evidence/plugin-validate-v1.txt) ; impact limité, le routage lisant la description complète de SKILL.md → basse

### A1 Exhaustivité et saturation

- K01.3 ordonnancement « moins rempli » affame angles riches ; surplus >10 perdu — non vérifié (budget)
- K01.6 pas de tirage indépendant ; reste non estimé avant saturation — non vérifié (budget)
- K01.7 fermeture/couverture par angle, pas par angle × partie de l'objet — non vérifié (budget)
- K01.8 arrêt EXPLAIN ignore la part inexpliquée mesurée — non vérifié (budget)
- K01.9 COMPLETE : angles fermés jamais rouverts ; ajouts jamais réaudités — non vérifié (budget)
- K01.10 causes confirmées au-delà du top 3 non approfondies en silence — non vérifié (budget)
- K07.3 partie « donnée » comptée examinée ; lecture paginée laisse du non-lu — non vérifié (budget)
- K10.4 juge sans angle cible ; comptes de remplissage et fermeture divergent — non vérifié (budget)

### A2 Déduplication et mécanique de la liste d'exclusion

- K02.2 sous-investigations sans exclusions globales ; doublons inter-niveaux — non vérifié (budget)
- K02.3 items rejetés exclus à vie quel que soit le motif — non vérifié (budget)
- K02.4 clé d'identité sans localisation ; instances répétées perdues en DUP — non vérifié (budget)
- K02.5 pas de règle d'atomicité ni verdict SPLIT ; items composés — non vérifié (budget)
- K02.6 règles d'identité générateur/juge différentes ; label canonique non spécifié — non vérifié (budget)
- K02.8 compaction « covered: … » avec perte casse le matching DUP — non vérifié (budget)
- K02.10 COMPLETE dédoublonne contre une prose qui grossit ; « mentionné » = couvert — non vérifié (budget)
- K09.1 texte d'angle écrit par l'orchestrateur ré-ancre sur du déjà couvert — non vérifié (budget)

### A3 Terminaison, budgets et gestion des pannes

- K03.3 compaction vérifiée seulement en phase 1 ; phases suivantes sur résumé — non vérifié (budget)
- K03.5 pas de plafond temps/outils par rôle ni permissions ; blocage — non vérifié (budget)
- K03.6 budget de reprise indéfini : zéro tour ou budget illimité — non vérifié (budget)
- K03.7 vérification profondeur 0 épuise le plafond ; sous-causes jamais vérifiables — non vérifié (budget)
- K03.8 récursion en profondeur : première branche affame les causes sœurs — non vérifié (budget)
- K03.10 conséquences des pannes définies seulement pour les appels de phase 1 — non vérifié (budget)
- K07.1 relance immédiate sans classes d'erreur : rafale 429 termine la phase 1 — non vérifié (budget)
- K07.10 budget seulement en tours ; temps/tokens jamais estimés ni plafonnés — non vérifié (budget)
- K10.1 prédicat de compaction non borné : compaction antérieure stoppe au tour 0 — non vérifié (budget)

### A4 Reproductibilité

- K04.1 prompts juge/vérificateur/rédacteur improvisés, pas de gabarits verbatim — non vérifié (budget)
- K04.2 type de sous-agent et modèle par rôle non fixés ni journalisés — non vérifié (budget)
- K04.3 ordre de vérification sous plafond 15 repose sur jugements non notés — non vérifié (budget)
- K04.6 COMPLETE : aucun test séparant correctif intégrable et décision — non vérifié (budget)
- K04.10 « espace étroit » baisse max_rounds sans seuil ni valeur — non vérifié (budget)
- K07.8 instructions ambiantes (CLAUDE.md, préférences) écrasent les sorties des rôles — non vérifié (budget)
- K09.5 durée de vie du juge non fixée : juge persistant dédoublonne de mémoire — non vérifié (budget)
- K10.6 bascule de modèle en cours de run non détectée ni journalisée — non vérifié (budget)

### A5 Vérification et preuves

- K02.7 fusions détachent l'énoncé de sa vérification ; statut conservé — non vérifié (budget)
- K04.4 rivals(c) non défini : même preuve bascule confirmé/cohérent — non vérifié (budget)
- K04.7 drapeau sujet réglementé : qui, quand, portée run vs item — non vérifié (budget)
- K05.1 pas de statut ni de localisateur pour une absence vérifiée — non vérifié (budget)
- K05.2 confirmation et re-contrôle testent la présence, pas le soutien — non vérifié (budget)
- K05.4 réfutations jamais re-contrôlées et pourtant définitives — non vérifié (budget)
- K05.5 « réfuté » n'exige pas que les données puissent montrer X — non vérifié (budget)
- K05.6 réconciliation renvoie un item USER vérifié en RULED OUT — non vérifié (budget)
- K05.9 pas de règle de qualité des sources hors sujets réglementés — non vérifié (budget)
- K05.10 sorties des contrôles exécutés jamais sauvegardées — non vérifié (budget)
- K07.2 pas d'instantané de l'objet ; modifications font dériver les localisateurs — non vérifié (budget)
- K08.7 règle sans effet de bord ambiguë pour lecture seule prod et requêtes payantes — non vérifié (budget)
- K09.3 preuves présentes seulement dans le chat n'atteignent jamais les rôles — non vérifié (budget)
- K09.7 accessibilité des preuves affirmée au cadrage, jamais sondée — non vérifié (budget)

### A6 Rapport

- K04.9 « vérifié » conditionne VERDICT mais n'est pas un statut — non vérifié (budget)
- K05.8 poids, part expliquée, donnée manquante : aucun rôle ne les produit — non vérifié (budget)
- K06.1 réconciliation après rédaction ; déclassements n'atteignent pas VERDICT/ACTION — non vérifié (budget)
- K06.3 règles de placement se contredisent avec « une seule section » — non vérifié (budget)
- K06.4 langue du rapport vs citations verbatim casse le re-contrôle — non vérifié (budget)
- K06.5 rapport COMPLETE cache le but et les limites supposés — non vérifié (budget)
- K06.6 section REJECTED de COMPLETE rejoue le remplissage du juge — non vérifié (budget)
- K06.7 VERDICT ne distingue pas rien trouvé, non prouvé, run tronqué — non vérifié (budget)
- K06.8 rapport repris ne marque pas les ajouts ; écrase le précédent — non vérifié (budget)
- K06.9 résumé final dans le chat = second rapport non réconcilié — non vérifié (budget)
- K09.4 rédacteur sans liste d'entrées ; données de COVERAGE non acheminées — non vérifié (budget)

### A7 Orchestration et gestion d'état dans Claude Code

- K02.9 état d'exclusion non persisté ; reprise le reconstruit avec perte — non vérifié (budget)
- K03.2 charges transitent par le contexte orchestrateur ; compaction stoppe le run — non vérifié (budget)
- K07.4 dossier du run relatif, slug improvisé, collision même jour — non vérifié (budget)
- K07.5 récursion déléguée à un sous-agent : pas d'outil Agent, compteurs perdus — non vérifié (budget)
- K07.6 aucune politique série/parallèle/lot/arrière-plan des appels de rôles — non vérifié (budget)
- K07.9 présence/surface non définies ; run sans tête bloqué sur question de cadrage — non vérifié (budget)
- K09.2 sorties des rôles relayées en retapant : pertes, filtrage non journalisé — non vérifié (budget)
- K09.6 interdiction globale des skills bloque les skills de preuve ; prose seule — non vérifié (budget)
- K10.2 corrections de cadrage et nouveaux items en cours de run : aucune règle — non vérifié (budget)
- K10.3 les rôles peuvent lire le dossier du run ; fraîcheur seulement par prompt — non vérifié (budget)
- K10.5 vérificateurs concurrents partagent arbre, HEAD, ports — non vérifié (budget)
- K10.7 sous-investigations héritent des statuts d'angles ; tours du log sans clé — non vérifié (budget)

### A8 Déclenchement, choix du mode, packaging, métadonnées et sécurité

- K04.8 départage des modes non ordonné : une demande, deux modes — non vérifié (budget)
- K08.2 signal implicite = échantillon de six mots, décalé de la description — non vérifié (budget)
- K08.3 invocation explicite ignore la demande de brièveté ; pas de syntaxe d'arguments — non vérifié (budget)
- K08.4 pas de porte d'urgence hors santé ; incident attend des heures — non vérifié (budget)
- K08.5 délimiteurs n'enveloppent pas le contenu auto-récupéré ; injection = tours vides — non vérifié (budget)
- K08.6 vérificateur peut exécuter du code non fiable avec les identifiants — non vérifié (budget)
- K08.8 règle de confidentialité sans méthode d'expurgation ; requêtes seulement — non vérifié (budget)
- K08.9 pas de version du skill ; runs et reprises non traçables — non vérifié (budget)
- K08.10 pas de chemin d'installation ; annuaire refuse (licence, README) — non vérifié (budget)

## RULED OUT

Aucun : aucune des 15 vérifications n'a conclu « réfuté ». Le seul rejet du juge (C06.8, OFFTOPIC : remèdes et ACTION multi-items jugés hors des objectifs G1–G7) n'est pas une réfutation ; il figure dans `exclusions.md`.

## TO SETTLE

Aucun item non jugé : les 94 candidats ont tous reçu un verdict. Pertinence en doute : les deux items « cohérent, non discriminé » du bloc Vérifiés (fin de tour sans rapport ; sorties de rôle incomplètes), listés une seule fois dans KEPT. Leur faille n'existe que sous une lecture étroite de v1 ; v2 doit trancher cette lecture par une règle explicite.

## COVERAGE

- **Cadrage** : mode EXPLORE (le départage de v1 aurait dit COMPLETE, mais COMPLETE interdit de réécrire le contenu de l'utilisateur ; le conflit a été soumis au juge comme faille possible). Question lue comme ci-dessus. Objet gelé : `object/SKILL.v1.md` (285 lignes) et `object/plugin.v1.json`, donnés en entier à chaque générateur. Preuves : localisateurs fichier:ligne, simulations locales à blanc, doc Claude Code. 8 angles de départ : A1 Exhaustivité et saturation, A2 Déduplication et liste d'exclusion, A3 Terminaison, budgets et pannes, A4 Reproductibilité, A5 Vérification et preuves, A6 Rapport, A7 Orchestration et état dans Claude Code, A8 Déclenchement, mode, packaging et sécurité. Budget : max_rounds = 10, max_total_rounds = 30, max_depth = 2 (pas de récursion en EXPLORE), 15 vérifications au plus.
- **Tours** : 10 tours, plus 1 tentative échouée au tour 07 (générateur : limite de débit API, HTTP 429), relancée une fois.
- **Arrêt** : « budget » (round = max_rounds = 10). Aucun angle jamais fermé : aucun tour vide en 10 tours (empty_rounds = 0 après le tour 08, quand tous les angles avaient eu un tour).
- **Angles explorés** : A7 3 tours (07, 09, 10) ; A1, A2, A3, A4, A5, A6 et A8 1 tour chacun. La recherche de nouveaux angles n'a jamais tourné.
- **Résultat** : 94 candidats jugés, 94 gardés (93 + 1 item fourni par l'utilisateur), 1 rejeté, 1 fusion (détail du tour 10 ajouté à un item déjà gardé). **15 vérifiés sur 94 gardés** (13 confirmés, 2 cohérents non discriminés, 0 réfuté) ; 79 non vérifiés (budget).
- **Écarts d'exécution (log)** : (a) les sous-agents lisent l'objet par chemin de fichier au lieu de le recevoir collé entre délimiteurs ; (b) la liste d'exclusion vit dans `exclusions.md`, les candidats et verdicts bruts dans `rounds/` ; (c) vérifications regroupées en 3 lots (V1 à V3), chaque item comptant pour une ; (d) pendant le tour 10, les lots V1 et V2 (10 items) ont été lancés en parallèle, alors que v1 enchaîne la phase 2 après la phase 1 ; (e) l'ordre de vérification (impact puis coût) est un jugement de l'orchestrateur, aucun rôle n'ayant noté l'impact. Relevé aussi par les vérificateurs : le prompt du juge de ce run ajoute l'objet, un code DUP intra-lot et une barre de garde absents de v1 (prompts/judge.md), et le générateur numérote ses candidats (prompts/generator.md).
- **Observations de l'orchestrateur** : le plafond de 10 candidats a été atteint dans 8 tours sur 10 (tours 01 à 08 ; 7 aux tours 09 et 10) ; 1 rejet sur 94 candidats jugés. Dès le tour 04, « jusqu'à 10, zéro accepté » se comportait comme un quota et le juge n'avait encore rien rejeté.

## ACTION

Réécrire v2 en corrigeant d'abord les 5 failles confirmées de sévérité haute :
1. **Saturation** : ne déclarer « saturation » que si chaque angle ouvert a eu un tour vide depuis son dernier tour productif ; sinon continuer jusqu'au budget.
2. **Budget de tours** : dériver max_rounds du nombre d'angles (au moins 2 × angles, sous le plafond global), laisser une boucle sans récursion puiser dans le budget global, corriger la fourchette d'angles de :40.
3. **Doublons** : ajouter un code DUP intra-lot et, avant la phase 2, une passe de dédoublonnage sur tous les items gardés ; fusionner un rival de même mécanisme au lieu de le vérifier comme rival.
4. **Sauvegarde** : après chaque tour et chaque vérification, écrire statut, localisateur et compteurs dans le log, et réécrire un report.md provisoire marqué « in progress (PHASE k) ».
5. **Longueur du rapport** : plafonner VERDICT (3 items au plus) et chaque section (10 au plus, classés par impact × confiance), renvoyer le reste vers un fichier séparé par une ligne, limiter COVERAGE à environ 5 lignes.

Log : runs/exclusion-self-improvement-20261218/log.md
