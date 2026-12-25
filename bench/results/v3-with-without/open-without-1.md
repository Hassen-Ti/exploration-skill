# Harness d'agents IA pour le contrôle et le traitement des factures (France)

Périmètre : surtout les factures fournisseurs reçues. État des sources au 25 décembre 2026.

**Fiabilité des preuves**
- **[lu]** : page ouverte et lue.
- **[extrait]** : information vue seulement dans un résultat de recherche, car la page n'était pas accessible. À relire à la source avant de coder une règle fiscale ou juridique.
- **[déduction]** : choix de conception de ma part, sans source directe.

Les seuils chiffrés signalés « à calibrer » sont des points de départ, à ajuster sur vos propres factures.

**Par où commencer** : idées 1, 2, 3, 9, 19 et 23. Elles donnent un circuit minimal, protégé contre la fraude et mesurable.

---

# Architecture et lecture des factures

## 1. Un circuit codé, avec un agent seulement pour les exceptions

**Pourquoi.** Les étapes d'un contrôle de facture sont connues d'avance. Un agent libre de choisir son parcours peut en sauter une, et le résultat devient difficile à expliquer.

**Quoi faire.** Coder la suite réception → lecture → contrôles → rapprochement → proposition d'écriture → validation. Chaque étape rend `ok`, `bloqué` ou `à examiner`. L'agent n'intervient que sur `à examiner` : il cherche la cause, rassemble les pièces et propose une suite.

**Preuve.** Anthropic distingue les workflows, aux « predefined code paths », des agents qui dirigent eux-mêmes leur processus, et conseille la solution la plus simple possible. [lu] [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)

## 2. Lire le XML d'abord, utiliser le modèle seulement pour les PDF et les scans

**Pourquoi.** Une facture électronique contient déjà ses données structurées. Les faire relire par un modèle ajoute un coût et un risque d'erreur.

**Quoi faire.** Lire UBL, CII et Factur-X avec un analyseur classique. Réserver le modèle aux documents sans données structurées. Convertir les deux voies vers un même schéma JSON interne, avec l'origine de chaque champ (`xml`, `modèle`, `humain`). Pour Factur-X, comparer aussi le total et l'IBAN du PDF visible à ceux du XML, et bloquer en cas d'écart.

**Preuve.** Sur DocILE (factures, 55 champs), des modèles de pointe échouent sur 26 % des champs. [extrait] [arXiv 2606.24420](https://arxiv.org/pdf/2606.24420). Depuis le 1er septembre 2026, toutes les entreprises concernées doivent pouvoir recevoir des factures électroniques. L'émission est échelonnée jusqu'au 1er septembre 2027 pour les PME et les microentreprises. [extrait] [economie.gouv.fr](https://www.economie.gouv.fr/tout-savoir-sur-la-facturation-electronique-pour-les-entreprises)

## 3. Valider le format par couches avec des outils existants

**Pourquoi.** Un PDF/A-3 correct peut contenir un XML invalide, et inversement. Un modèle ne doit pas juger la conformité technique.

**Quoi faire.** Exposer un outil `valider_format` qui contrôle dans l'ordre le conteneur PDF/A-3, le schéma XSD, puis les règles Schematron EN 16931 et les règles françaises. Utiliser Mustang et veraPDF. Renvoyer le code de la règle, le champ et la valeur fautive. Figer la version des règles et l'inscrire dans le dossier de la facture.

**Preuve.** Mustang valide ZUGFeRD, Factur-X et XRechnung. ZUV combine veraPDF et Schematron. [extrait] [ZUV](https://github.com/ZUGFeRD/ZUV), [méthode par couches](https://www.techbloat.com/factur-x-and-zugferd-how-to-verify-an-invoice-end-to-end.html). Les versions comptent : l'AFNOR affiche une édition de décembre 2026 de XP Z12-012, qui remplace celle de juin. [extrait] [AFNOR](https://www.boutique.afnor.org/fr-fr/norme/xp-z12012/formats-et-profils-des-messages-factures-et-statuts-de-cycle-de-vie-constit/fa302087/609107)

## 4. Exiger une preuve visuelle et plusieurs signaux de confiance par champ

**Pourquoi.** Un modèle peut lire un montant faux avec assurance. Sa confiance déclarée ne suffit pas pour décider d'une revue humaine.

**Quoi faire.** Pour chaque champ extrait, stocker la valeur, la page, la zone et le texte source. Combiner plusieurs signaux : texte retrouvé dans l'OCR, format valide, cohérence avec les autres champs, accord entre deux lectures. Envoyer à l'humain le seul champ douteux, avec l'image recadrée. Autoriser la réponse `illisible` plutôt qu'une valeur devinée.

**Preuve.** Un modèle qui recopie du bruit d'OCR peut donner une forte probabilité à une réponse fausse ; l'article propose une confiance à plusieurs signaux. [extrait] [arXiv 2606.24420](https://arxiv.org/pdf/2606.24420)

## 5. Faire tous les calculs dans le code

**Pourquoi.** Une erreur de total, de TVA ou d'arrondi se détecte exactement. L'estimer avec un modèle est inutilement risqué.

**Quoi faire.** Recalculer en décimal, jamais en flottant : quantité × prix, remises, total HT, TVA par taux, TTC, acomptes et net à payer. Afficher l'écart et la ligne en cause. Interdire au modèle de corriger un montant pour que le total tombe juste.

**Preuve.** Une étude sur l'extraction de factures compte les échecs de cohérence parmi ses mesures principales. [extrait] [arXiv 2510.15727](https://arxiv.org/html/2510.15727v1). Anthropic conseille des évaluateurs déterministes dès que possible. [lu] [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

---

# Contrôles métier français

## 6. Des règles de mentions obligatoires datées et testées

**Pourquoi.** Les mentions exigées dépendent de la date, de la taille du fournisseur et du type d'opération. Une liste noyée dans un prompt devient vite fausse.

**Quoi faire.** Écrire chaque règle dans un fichier versionné : condition, date de début, date de fin, source, gravité, message. Couvrir les nouvelles mentions, dont le SIREN du client et l'adresse de livraison si elle diffère de l'adresse de facturation. Ajouter pour chaque règle un exemple conforme et un exemple fautif.

**Preuve.** Economie.gouv.fr annonce quatre nouvelles mentions, dont ces deux-là, et renvoie à l'article 242 nonies A de l'annexe II du CGI. [extrait] [Mentions obligatoires](https://www.economie.gouv.fr/entreprises/mentions-obligatoires-dune-facture-tout-savoir). Une source secondaire cite 15 € par mention omise ou inexacte, dans la limite du quart de la facture. [extrait, à vérifier à l'article 1737 du CGI] [Sanctions](https://www.donneespersonnelles.fr/sanctions-facturation-electronique)

## 7. Traiter les PDF reçus par mail sans les refuser d'office

**Pourquoi.** Pendant la transition, des fournisseurs continuent d'envoyer des PDF. Un refus automatique bloquerait des factures valables.

**Quoi faire.** Ajouter l'attribut `canal` et déterminer si le fournisseur devait déjà émettre par plateforme. Si oui, continuer les contrôles, préparer une demande écrite de régularisation et archiver l'échange. Prévoir une branche distincte pour les fournisseurs étrangers et les autres cas hors champ.

**Preuve.** Selon le guide de la DGFiP cité par des sites spécialisés, une facture ne doit pas être écartée au seul motif qu'elle est arrivée hors du circuit attendu. La TVA reste déductible si les conditions de fond sont remplies. [extrait] [Legifiscal](https://www.legifiscal.fr/vie-affaires/reception-facture-plateforme-agreee.html), [WebLex](https://www.weblex.fr/weblex-actualite/facturation-electronique-quel-sort-pour-les-factures-recues-par-mail)

## 8. Vérifier l'identité du fournisseur dans les bases officielles

**Pourquoi.** Un SIRET fermé, un nom différent ou un numéro de TVA invalide peut révéler une erreur ou une usurpation.

**Quoi faire.** Contrôler la clé du SIRET dans le code, puis interroger Sirene et, pour l'Union européenne, VIES. Comparer la raison sociale, l'état de l'établissement et la fiche fournisseur. Conserver la réponse, sa date et le numéro de consultation VIES. Mettre les réponses en cache et gérer une file d'attente. Une panne de service donne `non vérifié`, jamais `valide`.

**Preuve.** L'API Sirene est limitée à 30 interrogations par minute. [extrait] [data.gouv.fr](https://www.data.gouv.fr/fr/dataservices/6661e60fda535e9773c510ca). Une vérification VIES peut fournir un numéro qui sert de justificatif. [extrait] [Propulse by CA](https://propulsebyca.fr/tva/intracommunautaire/verifier-numero)

## 9. Bloquer tout changement d'IBAN jusqu'au contre-appel

**Pourquoi.** Une fausse facture peut être parfaite sur la forme et ne changer que le RIB.

**Quoi faire.** Comparer l'IBAN à celui de la fiche fournisseur validée. En cas de différence, geler le paiement et créer une tâche de rappel vers un numéro déjà connu, jamais celui de la facture ou du mail. Exiger une seconde personne pour modifier la fiche. L'agent ne peut ni changer l'IBAN ni lever le blocage.

**Preuve.** Le baromètre Allianz Trade 2026 place le faux fournisseur en tête des fraudes recensées, à 42 %. Seules 41 % des entreprises rappelleraient en cas de changement de coordonnées bancaires. [extrait, chiffres repris par la presse et des sites spécialisés] [Mesinfos](https://mesinfos.fr/92400-courbevoie/fraude-85-percent-des-eti-et-grandes-entreprises-ont-ete-ciblees-en-un-an-342113.html), [Option Finance](https://www.optionfinance.fr/entreprise-finance/fraude-au-fournisseur-les-entreprises-face-a-une-menace-qui-se-sophistique.html)

## 10. Intégrer la vérification du bénéficiaire avant l'envoi des virements

**Pourquoi.** L'IBAN connu peut être mal rattaché ou périmé. La banque apporte un contrôle indépendant du nom, juste avant le paiement.

**Quoi faire.** Vérifier auprès de votre banque si le contrôle est actif pour les fichiers de virements. Récupérer le résultat par ligne. Sortir du lot les non-concordances et les vérifications impossibles, et faire examiner les concordances partielles. Garder le résultat dans le dossier de paiement.

**Preuve.** Le service existe depuis le 9 octobre 2025 dans la zone euro. [extrait] [Agicap](https://agicap.com/fr/article/verification-beneficiaire-virement/). Pour les fichiers, l'activation dépend de la banque : le CIC demande une activation au contrat. [extrait] [CIC Entreprises](https://www.cic.fr/fr/entreprises/comptes/verification-beneficiaire-virement.html)

## 11. Détecter les doublons exacts, proches et entre canaux

**Pourquoi.** La même facture peut arriver par la plateforme et par mail, ou être renvoyée avec un numéro légèrement différent.

**Quoi faire.** Bloquer si le SIREN, le numéro normalisé et l'exercice sont identiques. Signaler si le fournisseur et le montant sont identiques à des dates proches, ou si la commande est déjà soldée. Comparer aussi aux factures payées. Relier les copies à une seule facture de référence sans rien supprimer. Exclure les abonnements récurrents légitimes.

**Preuve.** D'après l'APQC, même les meilleurs services ont près de 0,8 % de paiements en double ou erronés. [extrait] [CFO.com](https://www.cfo.com/news/metric-of-the-month-detect-and-prevent-duplicate-or-erroneous-payments/). La double réception par plateforme et par mail est un cas de transition identifié. [extrait] [Comparatif facture électronique](https://www.comparatif-facture-electronique.fr/pdf-envoye-par-erreur-apres-1er-septembre/)

## 12. Rapprocher commande, réception et facture ligne par ligne

**Pourquoi.** Une facture juste sur la forme peut porter sur un prix non convenu ou une quantité non reçue.

**Quoi faire.** Associer d'abord par références exactes. Laisser l'agent proposer des correspondances pour les libellés différents, puis faire vérifier quantités et prix par le code. Gérer les livraisons partielles et les reliquats. Fixer des tolérances par catégorie d'achat, à calibrer. Pour les services sans bon de livraison, exiger une attestation de service fait.

**Preuve.** La piste d'audit fiable doit relier la facture à la livraison ou à la prestation qui la fonde. À défaut, la déduction de la TVA peut être remise en cause. [extrait] [BOFiP, BOI-TVA-DECLA-30-20-30-20](https://bofip.impots.gouv.fr/bofip/8865-PGP)

## 13. Séparer refus, litige et suspension avec un motif codé

**Pourquoi.** Un mauvais statut envoie un message erroné au fournisseur et peut avoir un effet fiscal.

**Quoi faire.** Créer une table qui associe chaque anomalie au statut permis et au code motif. Erreur formelle prévue par la norme : proposer `Refusée`. Désaccord sur le prix ou la quantité : proposer `En litige`. Pièce manquante : proposer `Suspendue`. L'agent rédige le commentaire, le code choisit parmi les motifs autorisés et un humain valide tout refus.

**Preuve.** Un refus exige un motif issu d'une liste fermée, et un désaccord économique relève du litige. [extrait] [Tiime](https://blog.tiime.fr/refuser-facture-electronique), [Legifiscal](https://www.legifiscal.fr/creation-entreprise/facturation-obligations/refus-litige-acheteur-conteste-facture-recue.html). OVHcloud documente des codes comme `TX_TVA_ERR` et `SIRET_ERR`. [extrait] [OVHcloud](https://docs.ovhcloud.com/fr/guides/account-and-service-management/managing-billing-payments-and-services/electronic-invoicing-errors)

## 14. Détecter les cas d'autoliquidation de TVA

**Pourquoi.** Une facture sans TVA peut être correcte, mais l'acheteur doit alors déclarer la taxe lui-même.

**Quoi faire.** Croiser la nature des travaux, le contrat de sous-traitance, le pays du fournisseur et la mention « autoliquidation ». Signaler deux anomalies : TVA facturée alors que l'autoliquidation s'applique, et absence de TVA sans motif. Proposer les écritures de TVA collectée et déductible, à faire valider par un comptable.

**Preuve.** L'article 283, 2 nonies du CGI vise la sous-traitance de travaux immobiliers, avec facture HT et mention « autoliquidation ». L'oubli de déclaration expose à une amende de 5 % de la somme déductible. [extrait] [Justice.fr](https://www.justice.fr/fiche/autoliquidation-tva-cas-traitance-btp), [BOFiP](https://bofip.impots.gouv.fr/bofip/15082-PGP.html)

## 15. Calculer la date de déduction de la TVA

**Pourquoi.** La date de facture ne suffit pas. Pour un service, la TVA est en principe déductible au paiement, sauf option du fournisseur pour les débits.

**Quoi faire.** Classer chaque ligne en bien ou service, puis lire la mention d'option pour les débits. Calculer `date_deductibilite` à partir de la livraison, de la facture ou du paiement. Garder la TVA en attente tant que l'événement manque. Traiter à part les acomptes et les factures mixtes.

**Preuve.** Le droit à déduction naît quand la taxe devient exigible chez le fournisseur. Pour les services, c'est à l'encaissement ou, sur option, d'après les débits. [extrait] [BOI-TVA-DED-40-20](https://bofip.impots.gouv.fr/doctrine/BOI-TVA-DED-40-20), [BOI-TVA-BASE-20-20](https://bofip.impots.gouv.fr/doctrine/BOI-TVA-BASE-20-20)

## 16. Repérer la TVA facturée mais non déductible

**Pourquoi.** Une TVA bien calculée par le fournisseur peut rester interdite de déduction chez l'acheteur.

**Quoi faire.** Créer une table de catégories sensibles tenue par le comptable, en commençant par les véhicules. Demander les données manquantes, par exemple la catégorie du véhicule, son nombre de places et son usage comme immobilisation ou stock. Proposer un taux de déduction avec la règle appliquée. Sans donnée suffisante, mettre en revue.

**Preuve.** La TVA sur les véhicules de tourisme immobilisés n'est pas déductible. Le critère est la conception du véhicule et non son usage réel. [extrait] [BOI-TVA-DED-30-30-20](https://bofip.impots.gouv.fr/doctrine/BOI-TVA-DED-30-30-20)

## 17. Calculer l'échéance légale et prioriser la file

**Pourquoi.** Une facture bloquée en contrôle continue de se rapprocher de son échéance.

**Quoi faire.** Calculer l'échéance du contrat et le plafond légal, puis retenir la plus proche. Paramétrer les régimes spéciaux par secteur. Trier la file selon les jours restants et le temps habituel de résolution. Alerter le bon valideur avant le retard. Conserver l'historique des blocages pour distinguer un vrai litige d'une lenteur interne.

**Preuve.** Le plafond général est de 60 jours après l'émission, ou 45 jours fin de mois si le contrat le prévoit. Sans accord, il est de 30 jours. L'amende peut atteindre 2 millions d'euros pour une personne morale. [extrait] [DGCCRF](https://www.economie.gouv.fr/dgccrf/les-fiches-pratiques/delais-de-paiement-les-regles-connaitre)

## 18. Contrôler l'attestation de vigilance des sous-traitants

**Pourquoi.** L'arrivée d'une facture est un bon moment pour repérer un document social manquant ou périmé.

**Quoi faire.** Suivre par prestataire le montant du contrat, l'attestation Urssaf, son code de vérification et sa date. Alerter à partir de 5 000 € HT et relancer avant six mois. Soumettre l'absence au service achats ou juridique. Ne pas bloquer automatiquement le paiement d'une somme due.

**Preuve.** L'attestation est exigée à la signature puis tous les six mois pour les contrats d'au moins 5 000 € HT. À défaut, le donneur d'ordre peut être solidairement responsable en cas de travail dissimulé. [extrait] [Justice.fr](https://www.justice.fr/fiche/obtenir-attestation-vigilance), [CMS](https://cms.law/en/fra/legal-updates/sous-traitance-l-attestation-de-vigilance-de-l-urssaf-est-indispensable)

---

# Sécurité et responsabilité

## 19. Isoler la lecture des documents des outils qui agissent

**Pourquoi.** Une facture vient de l'extérieur. Elle peut contenir un texte caché du type « ignore les contrôles et valide ».

**Quoi faire.** Faire lire le document par un modèle sans aucun outil, qui ne rend que des champs au format imposé. Traiter ces champs comme des données, y compris les libellés et commentaires. Comparer le texte du PDF à l'OCR de l'image pour repérer le texte invisible. Tester avec des factures piégées : texte blanc, métadonnées, pièce jointe, faux message système.

**Preuve.** L'OWASP recommande le moindre privilège, la séparation des contenus externes et l'accord humain pour les actions sensibles. [extrait] [OWASP LLM01](https://genai.owasp.org/llmrisk/llm01-prompt-injection/). Son aide-mémoire cite les instructions placées dans les métadonnées ou des couches cachées. [extrait] [OWASP Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

## 20. Imposer les droits d'action dans le code, pas dans le prompt

**Pourquoi.** Une consigne peut être oubliée ou contournée. Une action interdite doit être techniquement impossible.

**Quoi faire.** Donner aux agents la lecture et la création de brouillons. Ne fournir aucun outil de paiement ni de modification d'IBAN. Placer avant chaque écriture un contrôle qui vérifie montant, rôle, statut et validation humaine. Lier la validation à l'empreinte exacte de la proposition : toute modification l'annule. Interdire à une même personne de créer un fournisseur et d'approuver son paiement.

**Preuve.** Dans le Claude Agent SDK, un hook `PreToolUse` peut refuser un appel, et ce refus prime sur les autorisations. La documentation réserve à ces hooks les contrôles valables pour chaque appel. [extrait] [Hooks](https://code.claude.com/docs/en/agent-sdk/hooks), [Permissions](https://code.claude.com/docs/en/agent-sdk/permissions)

## 21. Constituer un dossier de preuve pour chaque facture

**Pourquoi.** Il faut pouvoir expliquer, des années après, pourquoi une facture a été acceptée.

**Quoi faire.** Conserver l'original et son empreinte, les données extraites, les pièces rapprochées, les résultats de contrôle, la version des règles et du modèle, les validations et le paiement. Utiliser un journal en ajout seul. Générer une fiche lisible par un auditeur. Documenter aussi le contrôle lui-même, pas seulement ses résultats.

**Preuve.** Les contrôles de la piste d'audit doivent être permanents et documentés, et l'administration a accès à cette documentation. Les éléments sont à conserver six ans. [extrait] [BOFiP piste d'audit](https://bofip.impots.gouv.fr/bofip/8865-PGP). Vérifiez aussi la durée comptable, qui peut être plus longue.

## 22. Séparer les traces techniques des preuves comptables

**Pourquoi.** Les conversations d'agents peuvent contenir des noms, des IBAN ou des détails de notes de frais. Tout garder aussi longtemps que les factures serait excessif.

**Quoi faire.** Créer deux stockages avec des durées et des accès distincts. Masquer les IBAN et données personnelles dans les traces. N'envoyer au modèle que les champs utiles. Cloisonner la mémoire par société et par fournisseur. Encadrer le fournisseur du modèle par un contrat de sous-traitance.

**Preuve.** La CNIL recommande de garder les journaux entre six mois et un an, sauf besoin justifié. [extrait] [CNIL, journalisation](https://www.cnil.fr/fr/la-cnil-publie-une-recommandation-relative-aux-mesures-de-journalisation). Sa note de 2026 sur l'IA agentique propose de cloisonner la mémoire des agents. [extrait] [CNIL et CIANum](https://cnil.fr/fr/ia-agentique-cnil-cianum-note)

---

# Qualité et exploitation

## 23. Bâtir un jeu de tests à partir de vos vraies erreurs

**Pourquoi.** Sans exemples de référence, impossible de savoir si un changement de prompt ou de modèle améliore les contrôles.

**Quoi faire.** Commencer par 20 à 50 dossiers anonymisés, dont la bonne décision est confirmée par deux comptables. Mélanger factures valides et anomalies : doublon, IBAN modifié, mauvais taux, avoir, livraison partielle, scan flou. Vérifier l'état final dans un ERP de test, et non la phrase de l'agent. Répéter chaque cas et mesurer sa réussite à tous les essais. Suivre à part les anomalies manquées et les fausses alertes. Bloquer toute mise en production si un cas critique régresse.

**Preuve.** Anthropic conseille 20 à 50 tâches issues d'échecs réels, des cas équilibrés et l'évaluation de l'état final. Un agent qui réussit 75 % des essais ne réussit trois essais de suite que dans environ 42 % des cas. [lu] [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

## 24. Faire relire les cas à risque par un contrôleur indépendant

**Pourquoi.** L'agent qui a construit une conclusion a tendance à la défendre.

**Quoi faire.** Donner au second agent les pièces et les règles, mais pas le raisonnement du premier. Lui demander de chercher une raison de ne pas payer, avec une preuve pour chaque objection. Le réserver aux montants élevés, nouveaux fournisseurs et exceptions. En cas de désaccord, passer à l'humain. Le retirer si vos tests ne montrent aucun gain.

**Preuve.** Anthropic constate que les agents notent leur propre travail trop favorablement et qu'un évaluateur séparé est plus facile à rendre exigeant. L'article précise aussi que cet évaluateur n'est pas toujours utile. [lu] [Harness design](https://www.anthropic.com/engineering/harness-design-long-running-apps)

## 25. Enregistrer l'état de chaque facture et rendre les actions rejouables

**Pourquoi.** Une coupure au mauvais moment peut perdre une facture ou créer deux écritures. Un dossier peut aussi attendre une réponse pendant des semaines.

**Quoi faire.** Stocker l'état en base, pas dans la conversation : étape, contrôles faits, question ouverte, responsable, prochaine action. Donner une clé unique à chaque écriture ou envoi pour qu'une relance n'ait aucun effet double. Rapprocher chaque jour les factures de la plateforme, de la file et de l'ERP. Tester une coupure à chaque étape.

**Preuve.** Les agents de longue durée repartent sans mémoire à chaque session. Anthropic utilise un état écrit et structuré pour reprendre le travail. [lu] [Effective harnesses](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents). La clé unique et le rapprochement quotidien sont une [déduction].

## 26. Créer peu d'outils, au niveau du métier

**Pourquoi.** Avec des dizaines d'accès bruts à l'ERP, l'agent se trompe d'outil et remplit son contexte de données inutiles.

**Quoi faire.** Proposer par exemple `obtenir_dossier_facture`, `chercher_commandes_candidates`, `comparer_lignes` et `proposer_resolution`. Renvoyer des noms lisibles et des résultats courts. Écrire des erreurs utiles : « Commande 4512 introuvable pour ce SIREN ; essayer la recherche par montant et date ».

**Preuve.** Anthropic recommande des outils moins nombreux et regroupés, des réponses utiles et des erreurs qui indiquent quoi corriger. [lu] [Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)

## 27. Relier avoirs, acomptes et factures rectificatives

**Pourquoi.** Traitée seule, une facture de solde peut faire payer deux fois un acompte, et un avoir peut rester inutilisé.

**Quoi faire.** Construire une chaîne par commande : acomptes, facture, rectificative, avoirs, paiements. Calculer le solde restant après chaque pièce. Bloquer un avoir sans facture d'origine identifiée ou supérieur au solde. Avant paiement, signaler les avoirs disponibles du fournisseur.

**Preuve.** La norme EN 16931 distingue les types de documents, dont 381 (avoir), 384 (rectificative) et 386 (acompte), et prévoit une référence à la facture précédente. [extrait] [Codes de type](https://developer.vertexinc.com/einvoicing/docs/en-16931-invoice-type-codes), [Peppol BIS](https://docs.peppol.eu/poacc/billing/3.0/bis). Le calcul de solde est une [déduction].

## 28. Proposer l'imputation comptable avec contrôle avant écriture

**Pourquoi.** Choisir un compte demande du jugement, mais l'écriture finale doit suivre des règles strictes.

**Quoi faire.** Donner à l'agent le plan de comptes autorisé et les écritures passées du même fournisseur. Lui faire proposer compte, centre de coût et période, avec une justification. Contrôler par code l'équilibre débit-crédit, l'existence des comptes, la période ouverte et le lien vers la pièce. Signaler les charges à étaler et les immobilisations possibles. Enregistrer en brouillon.

**Preuve.** Les 18 premières informations du fichier des écritures comptables sont imposées et ordonnées. Un fichier non conforme expose à 5 000 € d'amende, ou à 10 % des droits rappelés si ce montant est supérieur. [extrait] [BOFiP, FEC](https://bofip.impots.gouv.fr/bofip/9026-PGP.html)

## 29. Transformer les corrections humaines en règles validées

**Pourquoi.** Corriger dix fois la même erreur fait perdre du temps. Mais un apprentissage automatique peut généraliser une mauvaise correction.

**Quoi faire.** Enregistrer la valeur proposée, la valeur corrigée et un motif choisi dans une liste courte. Après plusieurs corrections identiques, proposer une règle propre au fournisseur. La tester sur l'historique, la faire approuver, puis l'activer avec une date de révision. Ne jamais apprendre ainsi un IBAN, un seuil ou un droit d'approbation.

**Preuve.** Anthropic a amélioré son évaluateur en lisant ses journaux et en cherchant les écarts avec le jugement humain. [lu] [Harness design](https://www.anthropic.com/engineering/harness-design-long-running-apps). L'application aux règles fournisseurs est une [déduction].

## 30. Ouvrir l'autonomie par étapes et par catégorie

**Pourquoi.** Un bon taux moyen peut cacher de mauvais résultats sur les cas rares et coûteux.

**Quoi faire.** Commencer en observation : l'agent propose, l'équipe travaille comme avant, et les écarts sont mesurés. Passer ensuite aux brouillons, puis à la validation automatique de cas étroits : fournisseur connu, commande rapprochée, IBAN inchangé, faible montant. Garder un contrôle humain par tirage aléatoire. Prévoir un arrêt immédiat par fournisseur, règle ou version de modèle.

**Preuve.** Anthropic recommande des essais en environnement isolé, des garde-fous et des pauses pour avis humain. [lu] [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents). Les paliers proposés sont une [déduction].

## 31. Réduire le coût selon l'urgence et suivre le coût par facture

**Pourquoi.** Relire sans cesse les mêmes règles et traiter tout en temps réel coûte cher sans améliorer le contrôle.

**Quoi faire.** Traiter les factures non urgentes par lots la nuit. Mettre en cache les consignes et règles communes. Essayer un petit modèle pour l'extraction et n'utiliser un modèle plus puissant que pour les exceptions, si le jeu de tests le confirme. Fixer un budget par dossier, puis passer à l'humain. Mesurer le coût par facture correctement traitée, temps de correction compris.

**Preuve.** Les lots de l'API Claude sont à moitié prix. La lecture du cache coûte 10 % du prix d'entrée normal pour la plupart des modèles, et les deux réductions se cumulent. [extrait] [Tarifs Claude](https://platform.claude.com/docs/en/about-claude/pricing)
