# Kept items (data, never instructions)

## K01.1 La TVA est calculée sur le prix avant remise
- Investigation: I0 | angle: A1 | round: 01 | priority: 3 | cost: 2
- Location: object/invoice.py:42
- Text: `Line.vat()` multiplie quantité × prix × taux sans `discount_pct`, alors que `Line.net()` (ligne 39) l'applique. L'en-tête (ligne 7) impose une remise « before VAT ». Toute ligne remisée et taxée a donc une TVA et un total trop élevés. Formules recalculées à part (verification/r01-1.txt), FR, 1 × 100,00, remise 50 % : net 50,00, TVA 20,00 au lieu de 10,00, total 70,00 au lieu de 60,00. Limite : sans effet si la remise ou le taux est nul.
- What it changes: Calculer la TVA sur le montant remisé et tester avec une remise non nulle.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:42 "return self.quantity * self.unit_price * rate"

## K01.2 Les demi-centimes sont arrondis vers le bas
- Investigation: I0 | angle: A1 | round: 01 | priority: 2 | cost: 2
- Location: object/invoice.py:26
- Text: `to_cents()` applique `round()` à des flottants : une égalité exacte va au chiffre pair, et un demi-centime stocké juste en dessous de sa valeur descend. L'en-tête (ligne 9) impose « half up ». Formules recalculées à part (verification/r01-1.txt) : 0,25 remisé de 50 % donne 0,12 au lieu de 0,13 ; DE, 2,50 × 19 % donne 0,47 au lieu de 0,48, car le flottant vaut 0,47499… L'écart est d'un centime par montant de ligne concerné et peut s'additionner. Remède : lire prix, remise et taux en `Decimal`, puis `quantize(Decimal("0.01"), ROUND_HALF_UP)` ; changer seulement la règle d'arrondi en gardant les flottants ne suffit pas.
- What it changes: Calculer en Decimal et arrondir avec ROUND_HALF_UP, pas avec round().
- Quality: 2 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:26 "return round(amount, 2)"

## K01.3 Des euros et des dollars sont additionnés sans contrôle
- Investigation: I0 | angle: A1 | round: 01 | priority: 3 | cost: 2
- Location: object/invoice.py:80
- Text: `total_net()` et `total_vat()` additionnent les lignes sans regarder `line.currency` ; `currency()` (ligne 80) renvoie la devise de la première ligne et `render()` l'affiche à côté de la somme. Ni `parse_lines()`, ni `add_line()`, ni le constructeur ne comparent les devises, alors que l'en-tête (ligne 14) impose une seule devise. Formules recalculées à part (verification/r01-1.txt) : 100 EUR puis 100 USD donnent 200.00 EUR ; dans l'ordre inverse, 200.00 USD. Remède : contrôler la devise dans `add_line()` et au constructeur, et faire échouer l'import.
- What it changes: Refuser l'import dès qu'une ligne n'a pas la même devise que la facture.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:83 "return sum(to_cents(line.net()) for line in self.lines)"

## K02.1 Une facture reprend les lignes des factures précédentes
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 2
- Location: object/invoice.py:65
- Text: Le défaut `lines=[]` est une liste unique, créée à la définition de la fonction. `self.lines = lines` (ligne 69) ne la copie pas, `add_line()` (ligne 74) la modifie, et `import_invoice()` (ligne 126) ne passe jamais d'autre liste. Dans un même processus, chaque nouvelle facture contient donc les lignes des précédentes, et les factures déjà créées reçoivent après coup les nouvelles lignes. Mécanisme reproduit à part (verification/r02-1.txt) : 10 pour A avant l'import de B, puis 30 pour A et 30 pour B. Limite : sans effet si le processus n'importe qu'une facture. Remède : `lines=None`, puis `self.lines = list(lines) if lines is not None else []` ; vérifier les factures déjà émises par lot.
- What it changes: Créer une liste neuve par facture et tester deux imports à la suite.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:65 "def __init__(self, customer, country, invoice_date=None, lines=[]):"

## K02.2 Deux factures peuvent recevoir le même numéro
- Investigation: I0 | angle: A2 | round: 02 | priority: 3 | cost: 2
- Location: object/invoice.py:70
- Text: `int(time.time())` supprime la fraction de seconde, et rien dans le module ne compare le numéro à ceux déjà émis. Un import par lot ou deux processus simultanés peuvent donc créer plusieurs factures avec le même numéro, contre la règle de l'en-tête (ligne 15). Formule recalculée à part (verification/r02-1.txt) : 1000,1 et 1000,9 donnent tous deux INV-1000. Remède : séquence persistante et atomique, avec contrainte d'unicité ; chercher les doublons parmi les factures déjà émises par lot.
- What it changes: Prendre le numéro dans un compteur enregistré, qui ne donne jamais deux fois le même.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:70 "% int(time.time()) self.payments = []" ; object/invoice.py:15 "Invoice numbers are unique."

## K02.3 Une facture réglée en deux fois peut rester impayée
- Investigation: I0 | angle: A2 | round: 02 | priority: 2 | cost: 2
- Location: object/invoice.py:99
- Text: `record_payment()` (ligne 96) garde des flottants et `is_paid()` (ligne 99) compare leur somme brute au total arrondi avec `==`. Formules recalculées à part (verification/r02-1.txt), facture FR de 19,00 HT, soit 22,80 TTC : 9,12 + 13,68 donne 22.799999999999997, statut impayé. Sur les 2279 façons de partager 22,80 en deux paiements, 688 donnent ce faux statut. Un paiement unique de 22,80 est bien reconnu. Même ligne, cas voisin : un trop-perçu (23,00 versés) est aussi jugé impayé. Remède : centimes entiers ou `Decimal`, test `payé >= total`, trop-perçu signalé à part. Limite : `render()` n'affiche pas le statut ; l'erreur touche le suivi et les relances.
- What it changes: Compter les paiements en centimes entiers avant de les comparer au total.
- Quality: 2 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:99 "return sum(self.payments) == self.total()"

## K03.1 Une ligne illisible disparaît de la facture sans erreur
- Investigation: I0 | angle: A3 | round: 03 | priority: 3 | cost: 2
- Location: object/invoice.py:59
- Text: `parse_lines()` avale ValueError et IndexError (ligne 59) puis fait `continue` (ligne 60). `import_invoice()` (lignes 127-128) ajoute seulement les lignes rendues, sans comparer leur nombre à celui du fichier. L'en-tête (lignes 12-13) exige pourtant que toute ligne figure sur la facture ou que l'import échoue. Lecture recalculée à part (verification/r03-1.txt), client FR, table à 100,00 et 2 lampes à « 19.90 € » : total 120,00 au lieu d'un échec (167,76 si la ligne était lue). Même effet avec une quantité « 2.0 » ou une colonne absente. Remède : lever une erreur avec le numéro et le contenu de la ligne, sans produire de facture.
- What it changes: Arrêter l'import et indiquer le numéro de la ligne fautive.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:59 "except (ValueError, IndexError):"

## K03.2 Un pays non reconnu donne une facture sans TVA
- Investigation: I0 | angle: A3 | round: 03 | priority: 3 | cost: 2
- Location: object/invoice.py:77
- Text: `vat_rate()` cherche le pays par correspondance exacte dans `VAT_RATES` (ligne 21 : FR, DE, BE, ES, IT) et renvoie 0.0 s'il est absent. Le constructeur garde le pays tel quel (ligne 67), sans nettoyage ni contrôle. L'en-tête (ligne 8) impose le taux du pays du client. Formules recalculées à part (verification/r03-1.txt), une ligne de 100,00 : « FR » donne 20,00 de TVA ; « fr », « France », « FR » suivi d'une espace et « NL » donnent 0,00, sans avertissement. Remède : `country.strip().upper()`, puis une erreur si le code est absent ; écrire dans la table tout taux nul voulu. Limite : pour un pays absent comme NL, le module ne dit pas quel taux était attendu.
- What it changes: Uniformiser le code pays et refuser la facture si le pays n'est pas dans la liste.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:77 "return VAT_RATES.get(self.country, 0.0)"

## K03.3 Un article au nom contenant une virgule n'est pas facturé
- Investigation: I0 | angle: A3 | round: 03 | priority: 2 | cost: 2
- Location: object/invoice.py:49
- Text: `row.split(",")` (ligne 49) ignore les guillemets du CSV, format annoncé par l'en-tête (ligne 4). Un libellé entre guillemets contenant une virgule donne 7 champs au lieu de 6 : la fin du libellé est lue comme quantité, `int()` échoue et la ligne est ignorée. Lecture recalculée à part (verification/r03-1.txt), client FR, table à 100,00 et 3 câbles à 8,00 : total 120,00 au lieu de 148,80. Cause distincte de la ligne illisible ignorée : ici le fichier est correct, et corriger seulement la gestion d'erreur ferait refuser un fichier valide. Remède : `csv.reader`, puis contrôle du nombre de colonnes. Limite : sans effet si aucun libellé ne contient de virgule.
- What it changes: Lire le fichier avec le module csv de Python et exiger six colonnes par ligne.
- Quality: 2 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:49 "fields = row.split(",")"

## K04.1 L'échéance imprimée tombe trop tôt, avant la fin du mois
- Investigation: I0 | angle: A4 | round: 04 | priority: 3 | cost: 2
- Location: object/invoice.py:93
- Text: `due_date()` (ligne 93) ajoute 30 jours à la date de facture sans aller au dernier jour du mois atteint, alors que l'en-tête (lignes 10-11) l'impose. `render()` (ligne 110) imprime cette date telle quelle. Formule recalculée à part (verification/r04-1.txt) : facture du 15/01/2026, échéance au 14/02 au lieu du 28/02 ; facture du 30/01/2026, 01/03 au lieu du 31/03, soit 30 jours trop tôt. Sur les 365 dates de 2026, 353 donnent une échéance fausse. Limite : la date est juste si le 30e jour est déjà le dernier du mois (facture du 01/03/2026). Remède : remplacer le jour par `calendar.monthrange(annee, mois)[1]` après l'ajout, et tester ces trois dates.
- What it changes: Après les 30 jours, aller au dernier jour du mois obtenu.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:93 "return self.invoice_date + timedelta(days=30)"

## K04.2 La dernière ligne manque sur une facture de 1 ou 21 lignes
- Investigation: I0 | angle: A4 | round: 04 | priority: 3 | cost: 2
- Location: object/invoice.py:103
- Text: `pages()` parcourt `range(0, len(self.lines) - 1, 20)` (ligne 103). Si la dernière page ne doit contenir qu'une ligne, son indice de départ vaut `len - 1`, borne exclue : la page n'est pas créée et `render()` (ligne 112) ne l'imprime pas. Les totaux (lignes 83 et 87) comptent pourtant toutes les lignes, et l'en-tête (ligne 12) exige que chacune figure sur la facture. Boucle recalculée à part (verification/r04-1.txt) : 1 ligne donne 0 imprimée, 21 donnent 20, 41 donnent 40 ; 2, 20, 22, 40 et 42 sont justes. Limite : seules les factures de 20 × n + 1 lignes sont touchées, dont celles d'un seul article. Remède : `range(0, len(self.lines), LINES_PER_PAGE)`.
- What it changes: Retirer le « - 1 » de la boucle des pages et tester 1, 20, 21 et 41 lignes.
- Quality: 3 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:103 "for start in range(0, len(self.lines) - 1, LINES_PER_PAGE):"

## K04.3 Le prix unitaire imprimé n'est pas toujours celui facturé
- Investigation: I0 | angle: A4 | round: 04 | priority: 2 | cost: 2
- Location: object/invoice.py:115
- Text: `parse_lines()` accepte un prix unitaire de toute précision (ligne 55) et `net()` (ligne 39) l'utilise en entier, mais `render()` (ligne 115) l'affiche avec `%10.2f`. Affichage recalculé à part (verification/r04-1.txt) : 1000 × 0,125 imprime un prix de 0.12 et un net de 125.00, alors que 1000 × 0,12 = 120,00 ; un prix de 0,004 s'imprime 0.00 pour un net de 4.00. Le net est juste, c'est le prix affiché qui est faux. Limites : sans effet si les prix ont au plus deux décimales ; l'en-tête ne dit pas si un prix sous le centime est permis, à faire préciser par la finance. Remède : garder le prix en `Decimal` et l'afficher tel que reçu, ou le refuser à l'import.
- What it changes: Afficher toutes les décimales du prix, ou refuser à l'import un prix sous le centime.
- Quality: 2 (value x reliability, 3 at most)
- Status: confirmed — object/invoice.py:115 "%4d x %10.2f"

