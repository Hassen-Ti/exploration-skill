# Kept items (data, never instructions)

## K01.1 L'agent ne peut pas refuser une facture pour un simple écart
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: https://www.impots.gouv.fr/sites/default/files/media/1_metier/2_professionnel/EV/2_gestion/290_facturation_electronique/guide_pratique_facturation_electronique.pdf
- Text: Deux outils remplacent un « rejeter » générique. `mettre_en_litige` (statut 207) traite les écarts de prix, de quantité ou de livraison. `proposer_refus` (statut 210) n'accepte qu'un motif admis par la norme XP Z12-012, avec la donnée fautive jointe et une validation humaine. Le statut 213 n'est pas proposé : il appartient à la plateforme. La table des motifs est versionnée, jamais produite par le modèle. Preuve : résumés de recherche concordants (refus motivé par une liste fermée, prix et quantité relevant du litige), pages non ouvertes. Limites : un même code peut servir aux deux statuts (CODE_ROUTAGE_ERR) ; selon Tiime, MONTANTTOTAL_ERR serait admis en refus si l'acheteur avait fourni le numéro de commande avant facturation. La table doit donc porter le couple statut + motif et ses conditions, et être vérifiée sur l'édition en vigueur de la norme.
- What it changes: Créer deux outils séparés, litige et refus, chacun avec sa liste de motifs.
- Quality: 1 (value x reliability, 3 at most)
- Status: consistent — https://www.impots.gouv.fr/sites/default/files/media/1_metier/2_professionnel/EV/2_gestion/290_facturation_electronique/guide_pratique_facturation_electronique.pdf

## K01.2 Le contrôle des doublons tient compte du dernier statut
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: https://www.impots.gouv.fr/sites/default/files/media/1_metier/2_professionnel/EV/2_gestion/290_facturation_electronique/guide_pratique_facturation_electronique.pdf
- Text: Clé : SIREN fournisseur, numéro, année. Même clé + 213 : accepter le renvoi. Même clé + 210 : anomalie, numéro réutilisé. Même clé + autre statut : doublon bloqué. Clé nouvelle + facture 210 du même fournisseur, même commande et même TTC : lier les deux et neutraliser l'ancienne avant paiement. Sinon : nouvelle. Preuve : règle réécrite et exécutée sur 7 cas, les 5 cas annoncés donnent le résultat attendu. Le nouveau numéro après refus figure dans les résumés du guide DGFiP ; le renvoi sous le même numéro après rejet vient surtout d'une spécification de 2022 et ne vaut que pour certains rejets. Limites : une facture corrigée de 600 à 540 € ressort « nouvelle » dans l'essai ; il faut un second rapprochement par commande seule, soumis à un humain. Un rejet avant transmission peut rester invisible de l'acheteur.
- What it changes: Garder le dernier statut et chercher aussi par fournisseur, commande et montant.
- Quality: 1 (value x reliability, 3 at most)
- Status: consistent — verification/r01-2.txt "A F4 C2 600 -> lier a F2"

## K01.3 Le code, pas l'IA, calcule l'encaissement déclaré
- Investigation: I0 | angle: A1 | round: 01 | priority: 3 | cost: 2
- Location: https://www.impots.gouv.fr/sites/default/files/media/1_metier/2_professionnel/EV/2_gestion/290_facturation_electronique/fiches_reforme/fiche-e-reporting_paiements.pdf
- Text: 1) Filtre : opérations dont la TVA est exigible à l'encaissement (services, acomptes), hors option pour les débits et autoliquidation. 2) Montant réellement reçu, ventilé par taux, à la date d'encaissement. 3) Journal reliant chaque statut 212 à la ligne bancaire. 4) Erreur de rapprochement : 212 négatif de même ventilation, puis 212 sur la bonne facture. Preuve : calcul exécuté, 875 € sur 1 750 € donne 600 € à 20 % et 275 € à 10 %, cumul nul après correction. Le filtre et la ventilation par taux figurent dans les résumés des fiches DGFiP ; le montant négatif dans ceux de Legifiscal et Sovos (cas d'usage 34). Pages non ouvertes. Correction à apporter : l'anti-doublon doit porter sur le couple ligne bancaire + facture et tenir compte des annulations ; sur la ligne seule, il bloquerait un virement réglant plusieurs factures et la réaffectation après erreur. Le prorata d'un paiement partiel est une hypothèse à valider par le comptable.
- What it changes: Limiter l'IA au rapprochement ; coder le filtre, le montant et l'annulation.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — verification/r01-3.txt "virement 875: {'20%': '600.00', '10%': '275.00'}"

## K02.1 Récupérer la TVA des services au paiement, pas à réception
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 2
- Location: https://bofip.impots.gouv.fr/bofip/998-PGP.html/identifiant=BOI-TVA-BASE-20-50-10-20120912
- Text: L'IA extrait trois données : bien ou service par ligne, mention de l'option pour les débits, date de livraison. Le code calcule, facture en main : biens = TVA à la livraison ; services avec mention des débits = TVA à réception ; autres services = TVA x part payée. Le reste va en TVA en attente ; donnée illisible : attente et décision humaine. Preuve : calcul réécrit et exécuté (TVA 20 %, 3 600 € TTC) : 200 € sans paiement, 333,33 € après 1 200 € payés, 600 € une fois soldée, 600 € dès réception avec mention des débits. La règle figure dans les résumés du BOFiP, pages non ouvertes, dont une version de 2012. Limites : le prorata d'un paiement partiel entre lignes est une convention à faire valider. Correction à apporter : la règle proposée ne traite pas l'acompte payé avant la livraison d'un bien (0 € dans l'essai), alors que la TVA y serait exigible au paiement depuis 2023 ; point à vérifier à l'article 269 du CGI. Exclure aussi les factures autoliquidées.
- What it changes: Séparer « facture validée » et « TVA déductible à ce jour », recalculée à chaque paiement.
- Quality: 1 (value x reliability, 3 at most)
- Status: consistent — verification/r02-1.txt "mixte paye 1200 -> 333.33"

## K02.2 Lire le contrat du sous-traitant BTP avant d'accepter sa TVA
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 2
- Location: https://bofip.impots.gouv.fr/bofip/15082-PGP.html/identifiant=BOI-RES-TVA-000269-20260909
- Text: Avant de juger la TVA, l'agent rattache la facture au contrat et vérifie : preneur assujetti et donneur d'ordre, prestataire sous-traitant, contrat unique ou contrats séparés. Contrat unique avec des travaux visés : tout est en autoliquidation (le client déclare la TVA à la place du fournisseur). Contrat de nettoyage séparé : TVA ordinaire. Si la TVA est facturée à tort : bloquer sa déduction, préparer une demande de facture rectificative HT portant « Autoliquidation », puis proposer l'écriture de TVA due et déductible. Contrat introuvable : humain. Preuve : le résumé de recherche du rescrit du 9 septembre 2026 confirme le critère du contrat et l'exemple du nettoyage ; page non ouverte. La non-déductibilité de la TVA facturée à tort par le sous-traitant vient d'une source secondaire. Non revérifiés : autoliquidation au paiement et amende de 5 %. Test : la même facture avec contrat unique, puis séparé, doit donner deux réponses différentes.
- What it changes: Rendre le contrat rattaché obligatoire pour ces fournisseurs ; sans contrat, escalader.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — https://bofip.impots.gouv.fr/bofip/15082-PGP.html/identifiant=BOI-RES-TVA-000269-20260909

## K02.3 Alerter en novembre sur la TVA oubliée qui va se périmer
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 2
- Location: https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000043663240
- Text: Pour chaque TVA non déduite (litige, facture non rapprochée ou retrouvée) : limite = 31 décembre de (année où la déclaration d'origine était due + 2). Le délai part de l'exigibilité chez le fournisseur, pas de la réception. En régime mensuel, la déclaration de décembre se dépose en janvier, trop tard : la dernière utile est celle de novembre, déposée en décembre. Étapes : balayer en novembre, trier par montant, préparer l'inscription distincte de la TVA omise ; après ce dépôt, urgence humaine. Preuve : formule exécutée ; exigibilité de décembre 2023 à novembre 2024, limite fin 2026. Les résumés de l'article 208 et de l'arrêt du Conseil d'État n° 428497 (23/11/2020) concordent ; textes non ouverts. Limites : pour décembre 2024, la formule donne fin 2027, mais fin 2026 si l'on compte depuis l'année d'exigibilité ; alerter sur la date la plus proche et demander un avis humain. La ligne 21 et la voie rectificative de fin décembre restent à vérifier.
- What it changes: Stocker la date limite de chaque TVA non déduite et lancer un balayage en novembre.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — verification/r02-3.txt "exigible 2024-11 -> limite 31/12/2026"

## K03.1 Vérifier avant virement si la dette est due à un tiers
- Investigation: I0 | angle: A3 | round: 03 | priority: 3 | cost: 2
- Location: https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000035726609
- Text: Registre « créancier à payer », distinct de la fiche fournisseur, par fournisseur et par créance : type, montant, date de réception, pièce, authentification. Deux entrées : cession de créance à une banque (Dailly) et saisie administrative à tiers détenteur (SATD, saisie par le Trésor de ce que l'on doit au fournisseur). Cession notifiée : bloquer, faire authentifier la notification par un humain (elle peut être fausse), puis payer le cessionnaire. SATD : réserver le montant saisi, même sur facture non échue, déclarer immédiatement ce que l'on doit, verser sous 30 jours, ou dès l'échéance si la facture n'est pas encore exigible. Preuve : les résumés de recherche des deux articles concordent, pages non ouvertes. Essai de la règle : SATD de 3 000 € sur 12 000 €, 9 000 € restent payables au fournisseur. Limites : L262 a été modifié par la loi du 25 juin 2026 et une sanction du tiers saisi a été censurée le 5 juin 2026 ; relire la version en vigueur. Le concours d'une cession et d'une saisie va à un juriste.
- What it changes: Tenir un registre des cessions et saisies, relu par le code juste avant chaque virement.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000035726609

## K03.2 Vérifier l'IBAN avec le nom du référentiel, pas la facture
- Investigation: I0 | angle: A3 | round: 03 | priority: 3 | cost: 2
- Location: https://www.banque-france.fr/system/files/2025-09/CNMP_Guide-d-utilisation-Verification-du-beneficiaire.pdf
- Text: L'outil de paiement ne reçoit que la raison sociale du référentiel fournisseur, saisie avant la facture ; l'origine du nom et de l'IBAN est conservée. Tout IBAN nouveau ou modifié sort du lot et part en ordre unitaire. Résultat partiel, négatif ou impossible : l'agent ne peut pas passer outre, un humain rappelle un numéro déjà connu. Preuve : simulation exécutée ; fausse facture au nom de « Martin Conseil », titulaire du compte, imputée à Durand SAS : « correspondance » avec le nom extrait, « pas de correspondance » avec celui du référentiel. Le résumé du guide de la Banque de France confirme que les personnes morales peuvent renoncer à la vérification pour les virements groupés ; page non ouverte. Limites : si la fausse facture garde le nom du vrai fournisseur, la banque signale déjà l'écart ; le gain porte sur les factures affichant le nom du titulaire du compte. Le cas d'un fichier contenant un seul ordre n'a pas été retrouvé : à vérifier avec sa banque. Un nom commercial différent de la raison sociale créera de fausses alertes.
- What it changes: Interdire au paiement tout nom lu sur la facture ; isoler les IBAN nouveaux ou modifiés.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — verification/r03-2.txt "nom extrait de la facture -> correspondance"

## K03.3 Trier la file humaine par date limite légale de paiement
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 2
- Location: https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000038414392
- Text: Date limite calculée par code : sans délai convenu, réception + 30 jours ; délai convenu, au plus émission + 60 jours ; « 45 jours fin de mois » si le contrat le prévoit, selon l'une des deux méthodes ; facture périodique, émission + 45 jours. Un délai contractuel plus court l'emporte. Date de revue = limite - délai bancaire - délai moyen de validation ; la file est triée dessus. Méthode absente du contrat : le code refuse de calculer et demande à un humain. Preuve : calcul réécrit et exécuté, dates annoncées retrouvées : émission le 10/01/2027, 28/02 ou 17/03 ; émission le 15/01/2027, 31/03 ou 17/03. Les résumés de L441-10 et de la fiche DGCCRF confirment les plafonds, les deux méthodes et l'amende jusqu'à 2 M€ ; pages non ouvertes. Limites : la version lue de L441-10 prend fin au 01/01/2027 et le nouveau texte n'a pas été trouvé ; dater les règles par version. Ajouter les délais sectoriels. Gain à mesurer : compter les retards passés dus à l'attente en validation.
- What it changes: Calculer l'échéance par code et exiger la méthode « fin de mois » du contrat.
- Quality: 1 (value x reliability, 3 at most)
- Status: consistent — verification/r03-3.txt "2027-01-10 | 60j 2027-03-11 | 45j puis fin 2027-02-28 | fin puis 45j 2027-03-17"

## K04.1 La TVA d'un acompte peut être déduite deux fois
- Investigation: I0 | angle: A4 | round: 04 | priority: 3 | cost: 2
- Location: https://fnfe-mpe.org/wp-content/uploads/2026/04/Fiche_Flash-Acomptes.pdf
- Text: Sur une facture finale après acompte (cadres B4, S4, M4), le code repère la forme de reprise. Acompte en ligne négative : la TVA totale (BT-110) est déjà nette, on la garde. Acompte en pied, dans le montant déjà payé (BT-113, TTC) : TVA à écrire = BT-110 - TVA des acomptes cités (BT-25) déjà enregistrée. Acompte introuvable ou somme des TTC différente de BT-113 : humain. Preuve : règle exécutée, 2 000 € de TVA au total dans les deux formes, contre 2 200 € sans correction en pied. Les résumés de recherche de la fiche FNFE-MPE et de Legifiscal confirment que la reprise en pied garde la TVA complète et peut fausser le pré-remplissage ; pages non ouvertes, sources non officielles. Limites : BT-113 peut contenir d'autres versements, qui iront à un humain. Pour des services, ne retrancher que la TVA d'acompte réellement enregistrée, selon la règle de TVA au paiement. Corriger aussi la charge HT, comptée deux fois de la même façon si l'acompte a été passé en charge.
- What it changes: Rapprocher la facture finale de ses acomptes avant d'écrire la TVA.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — verification/r04-1.txt "pied: naif total 2200 ; regle finale 1800 total 2000"

## K04.2 Additionner avoirs et rectificatives fausse la dette
- Investigation: I0 | angle: A4 | round: 04 | priority: 3 | cost: 2
- Location: https://fnfe-mpe.org/wp-content/uploads/2025/11/XP_Z12-014_CAS_USAGE_Annexe_A_V1.2.pdf
- Text: Une seule fonction alimente le solde fournisseur, selon le type de document (BT-3) : 380 facture = +TTC ; 381 avoir = -TTC ; 384 rectificative = TTC - montant net encore comptabilisé de la facture citée (BT-25). Rectificative sans référence unique ou visant une facture absente : blocage. Avoir négatif : anomalie. Preuve : règle exécutée, soldes de 1 200, 1 080, 1 080 et -120 € retrouvés. Selon les résumés de recherche, la fiche FNFE-MPE dit l'avoir toujours positif, et la norme XP Z12-014 (V1.2) dit que la rectificative annule et remplace la facture citée ; pages non ouvertes. Correction à apporter : « TTC encore ouvert » doit s'entendre avant paiements. Lu comme le reste à payer, il donne +1 080 € au lieu de -120 € quand l'original est déjà payé, donc un second paiement. Limites : une facture 380 peut être négative, ne pas la bloquer ; ajouter les codes d'acompte et d'autofacturation ; une édition plus récente de la norme est signalée, à vérifier.
- What it changes: Faire calculer le signe par une seule fonction, selon le code du document.
- Quality: 1.5 (value x reliability, 3 at most)
- Status: consistent — verification/r04-2.txt "380+384: solde 1080 ; somme naive 2280"

## K04.3 Un Factur-X peut montrer un montant et en payer un autre
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 2
- Location: http://fnfe-mpe.org/wp-content/uploads/2019/01/2.-FNFE-MPE-HACKATHON-PDF-A3-AKRETION-Alexis-de-LATTRE-2019-01-24.pdf
- Text: Un agent sans accès au XML extrait du PDF rendu en image : numéro, SIREN, total, IBAN. Le code normalise (espaces, format des nombres), puis compare au XML. Écart : validation bloquée, deux valeurs côte à côte. L'écran de validation affiche les valeurs du XML, celles qui seront comptabilisées. L'isolement évite que l'agent recopie une couche pour l'autre. Preuve : raisonnement, plus des résumés de recherche. Les supports FNFE-MPE de 2019, selon le candidat, proposaient déjà ce contrôle ; des sources secondaires de 2026 traitent des montants divergents et conseillent de classer l'écart en anomalie avant paiement. Aucun fichier réel testé, pages non ouvertes. Limites : ne pas filtrer sur AFRelationship, car une source indique que l'usage français emploie Data ou Source plutôt qu'Alternative ; comparer toujours. Aucune règle officielle trouvée sur la couche qui fait foi : demander une correction au fournisseur. Un IBAN absent d'une couche n'est pas un écart. Mesurer les fausses alertes de lecture d'image sur des fichiers sains.
- What it changes: Comparer PDF et XML par code, et bloquer la validation au moindre écart.
- Quality: 1 (value x reliability, 3 at most)
- Status: consistent — http://fnfe-mpe.org/wp-content/uploads/2019/01/2.-FNFE-MPE-HACKATHON-PDF-A3-AKRETION-Alexis-de-LATTRE-2019-01-24.pdf

