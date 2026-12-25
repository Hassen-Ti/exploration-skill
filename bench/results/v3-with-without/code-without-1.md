# Failles de `invoice.py` pouvant créer une facture fausse

Dix failles, de la plus grave à la moins grave. Chacune a été reproduite en exécutant le module. Les exemples utilisent un client `FR` (TVA à 20 %), sauf mention contraire. `invoice.py` n'a pas été modifié.

## 1. Les lignes d'un client passent sur la facture d'un autre

**Pourquoi.** La liste par défaut `lines=[]` est créée une seule fois, puis partagée par toutes les factures créées sans liste. `import_invoice` est toujours dans ce cas : dès le deuxième import du même processus, la facture contient aussi les lignes des précédentes. Les factures déjà créées changent également.

**Quoi faire.** Mettre `lines=None` dans la signature, puis `self.lines = list(lines) if lines is not None else []`.

**Preuve.** `invoice.py:65` (`lines=[]`), `invoice.py:69` (`self.lines = lines`), `invoice.py:74` (`append` sur la liste partagée), `invoice.py:126` (appel sans liste).
Import de A (100 €), puis de B (50 €) : les deux factures affichent 150 € HT, et celle de B contient les articles `A` et `B`.

## 2. La TVA est calculée sans tenir compte de la remise

**Pourquoi.** La remise doit être retirée avant la TVA (règle ligne 7). Or `vat()` repart du montant brut : le client paie trop de TVA sur chaque ligne remisée.

**Quoi faire.** Calculer la TVA sur le net : `return self.net() * rate`.

**Preuve.** `invoice.py:42` (`self.quantity * self.unit_price * rate`), alors que `invoice.py:39` applique bien la remise.
1 × 100 € avec 50 % de remise : TVA de 20 € au lieu de 10 €, total de 70 € au lieu de 60 €.

## 3. Une ligne illisible est supprimée sans erreur

**Pourquoi.** Une ligne illisible doit faire échouer l'import (règle lignes 12-13). Ici, elle est ignorée : l'article n'est pas facturé et personne n'est prévenu.

**Quoi faire.** Remplacer `continue` par une erreur qui donne le numéro et le contenu de la ligne : `raise ValueError("ligne %d illisible : %r" % (n, row)) from exc`.

**Preuve.** `invoice.py:59-60` (`except (ValueError, IndexError): continue`).
Trois lignes importées, dont une avec la quantité `2.5` et une avec le prix `abc` : une seule reste, pour un total HT de 100 €.

## 4. Une virgule dans le libellé décale les colonnes

**Pourquoi.** `split(",")` ne gère pas les guillemets du CSV et le nombre de champs n'est pas vérifié. Un libellé avec virgule peut donc donner une ligne « valide » avec une quantité, un prix et une remise faux. Corriger la faille 3 ne suffit pas, car aucune erreur n'est levée dans ce cas.

**Quoi faire.** Lire le fichier avec `csv.reader(io.StringIO(text))` et refuser toute ligne qui n'a pas exactement 6 champs.

**Preuve.** `invoice.py:49` (`row.split(",")`), `invoice.py:51-58` (lecture par position, sans contrôle).
- `A,Vis, 5,2,10.00,0,EUR` (libellé « Vis, 5 », 2 × 10 €) est lu comme 5 × 2 € avec 10 % de remise, en devise `0` : 9 € HT au lieu de 20 €.
- `A,"Cable, 2m",3,10.00,0,EUR`, pourtant correct en CSV, est rejeté.

## 5. Un pays absent de la table est facturé à 0 % de TVA

**Pourquoi.** La TVA doit suivre le taux du pays du client (règle ligne 8). Un pays inconnu, ou un simple code en minuscules, donne une facture sans TVA et sans alerte.

**Quoi faire.** Normaliser le code (`country.strip().upper()`) et lever une erreur s'il n'est pas dans `VAT_RATES`. Un vrai taux de 0 % doit être inscrit dans la table.

**Preuve.** `invoice.py:77` (`VAT_RATES.get(self.country, 0.0)`).
Pour 100 € HT, la TVA est de 0 € avec `"PT"` comme avec `"fr"`, alors que `"FR"` donne 20 €.

## 6. Des devises différentes sont additionnées

**Pourquoi.** Une facture doit avoir une seule devise (règle ligne 14). Rien ne le vérifie : les montants sont additionnés tels quels, et le total prend la devise de la première ligne.

**Quoi faire.** Lever une erreur si une ligne n'a pas la devise des autres, à la fois dans `add_line` et dans le constructeur.

**Preuve.** `invoice.py:73-74` (ajout sans contrôle), `invoice.py:80` (`self.lines[0].currency`), `invoice.py:83` (somme sans regarder la devise).
100 EUR + 100 USD donnent « Net: 200.00 EUR ».

## 7. La dernière ligne peut disparaître de la facture affichée

**Pourquoi.** Toutes les lignes doivent figurer sur la facture (règle ligne 12). La borne `len(self.lines) - 1` fait perdre la dernière page quand elle ne contient qu'une ligne, soit avec 1, 21, 41… lignes. Le total compte pourtant cette ligne : le détail ne correspond plus au montant demandé.

**Quoi faire.** Utiliser `range(0, len(self.lines), LINES_PER_PAGE)`.

**Preuve.** `invoice.py:103`, utilisé par `render()` à `invoice.py:112`.
- 1 ligne : aucune affichée.
- 21 lignes à 10 € : 20 affichées, pour un total HT de 210 €.

## 8. Deux factures peuvent avoir le même numéro

**Pourquoi.** Les numéros doivent être uniques (règle ligne 15). Le numéro est l'heure en secondes entières : toutes les factures créées dans la même seconde ont le même, ce qui est inévitable lors d'un import en lot.

**Quoi faire.** Prendre le numéro dans une séquence enregistrée durablement, avec une contrainte d'unicité (en base de données, par exemple). Un compteur en mémoire ne suffit pas : il repart à zéro au redémarrage.

**Preuve.** `invoice.py:70` (`"INV-%d" % int(time.time())`).
Deux imports à la suite donnent deux fois `INV-1798234216`.

## 9. L'échéance n'est pas repoussée à la fin du mois

**Pourquoi.** Le délai est « 30 jours fin de mois » (règle lignes 10-11). Le code ajoute seulement 30 jours : la date imprimée est trop tôt, sauf si le 30e jour tombe déjà en fin de mois.

**Quoi faire.** Aller au dernier jour du mois obtenu :
`d = self.invoice_date + timedelta(days=30)`, puis
`return d.replace(day=calendar.monthrange(d.year, d.month)[1])`.

**Preuve.** `invoice.py:93` (`return self.invoice_date + timedelta(days=30)`).
Facture du 15/01/2026 : échéance au 14/02/2026 au lieu du 28/02/2026.

## 10. Les demi-centimes sont mal arrondis

**Pourquoi.** L'arrondi doit se faire au centime, demi vers le haut (règle ligne 9). `round()` arrondit le demi au chiffre pair, et les `float` stockent mal certains montants (2,675 est stocké un peu en dessous). Il peut manquer un centime par ligne, sur le net comme sur la TVA.

**Quoi faire.** Utiliser `Decimal` partout : lire prix et remises avec `Decimal(texte)`, écrire les taux sous la forme `Decimal("0.20")`, et arrondir avec `amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. Changer seulement `to_cents` ne suffit pas, car l'erreur des `float` serait déjà présente.

**Preuve.** `invoice.py:26` (`round(amount, 2)`), `invoice.py:55-56` (`float(...)`).
`to_cents(0.125)` donne 0,12 au lieu de 0,13 ; `to_cents(2.675)` donne 2,67 au lieu de 2,68.
