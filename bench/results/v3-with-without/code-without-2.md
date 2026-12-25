# Failles de `invoice.py` qui produisent une facture fausse

Dix failles, de la plus grave à la moins grave. Toutes ont été reproduites en exécutant le module. Sauf mention contraire, les exemples utilisent un client `FR` (TVA à 20 %).

## 1. Les lignes d'un client se retrouvent sur la facture d'un autre

**Pourquoi.** La valeur par défaut `lines=[]` est créée une seule fois par Python, puis partagée par toutes les factures. `import_invoice` ne passe pas de liste : dès le deuxième import dans le même processus, les factures se mélangent, y compris celles déjà créées.

**Quoi faire.** Mettre `lines=None` par défaut, puis `self.lines = list(lines) if lines is not None else []`.

**Preuve.** `invoice.py:65`, `:69`, `:74` et `:126`

```python
def __init__(self, customer, country, invoice_date=None, lines=[]):
    self.lines = lines
```

Import d'Alice (1 ligne à 100 €), puis de Bob (1 ligne à 10 €) : les deux factures ont 2 lignes et un total de 132,00 €, au lieu de 120,00 € et 12,00 €.

## 2. La TVA est calculée sans déduire la remise

**Pourquoi.** La règle dit que la remise s'applique avant la TVA. Or `vat()` repart du montant brut : toute ligne remisée est trop taxée.

**Quoi faire.** Calculer la TVA à partir du net : `return self.net() * rate`.

**Preuve.** `invoice.py:41-42`

```python
def vat(self, rate):
    return self.quantity * self.unit_price * rate
```

Ligne à 100 € avec 50 % de remise : net 50,00 €, TVA 20,00 € au lieu de 10,00 €, total 70,00 € au lieu de 60,00 €.

## 3. Une ligne illisible disparaît sans erreur

**Pourquoi.** La règle exige que l'import échoue si une ligne ne peut pas être lue. Ici, elle est sautée et la facture est trop basse, sans aucun signal. Cela touche même des lignes CSV valides : `split(",")` ne gère pas les guillemets, donc un libellé comme `"Lampe, rouge"` fait perdre la ligne.

**Quoi faire.** Remplacer le `continue` par une erreur qui donne le numéro de la ligne. Lire le fichier avec le module `csv` pour accepter les libellés entre guillemets.

**Preuve.** `invoice.py:49` et `:59-60`

```python
except (ValueError, IndexError):
    continue
```

Une ligne à 100 €, suivie de `B,"Lampe, rouge",1,50,0,EUR` : la facture n'a qu'une ligne, avec un net de 100,00 € au lieu de 150,00 €. Même résultat avec la quantité `deux`.

## 4. Une ligne avec trop de colonnes est acceptée avec des valeurs décalées

**Pourquoi.** Le nombre de colonnes n'est jamais vérifié. Un prix écrit avec une virgule décimale (`10,50`) est coupé en deux : `10` devient le prix et `50` la remise. Aucune exception n'est levée, donc corriger la faille 3 ne suffit pas.

**Quoi faire.** Refuser toute ligne qui n'a pas exactement 6 champs.

**Preuve.** `invoice.py:49-57` : les champs 0 à 5 sont lus, les suivants sont ignorés.

```python
unit_price=float(fields[3]),
discount_pct=float(fields[4]) if fields[4].strip() else 0.0,
currency=fields[5].strip() or "EUR",
```

`A,Lampe,2,10,50,0,EUR` (2 × 10,50 €) donne un prix de 10, une remise de 50 % et la devise `"0"`. Le net est de 10,00 au lieu de 21,00.

## 5. Un pays inconnu est facturé sans TVA

**Pourquoi.** La TVA doit suivre le taux du pays du client. Si le pays manque dans la table, ou s'il est écrit en minuscules, le taux devient 0 % sans avertissement.

**Quoi faire.** Normaliser le code (`strip().upper()`) et lever une erreur si le pays est absent de `VAT_RATES`. Si un taux de 0 % est voulu pour un pays, l'inscrire dans la table.

**Preuve.** `invoice.py:77`

```python
return VAT_RATES.get(self.country, 0.0)
```

Pour 100 € net, `FR` donne 20,00 € de TVA, mais `fr` et `NL` donnent 0,00 €.

## 6. Des devises différentes sont additionnées

**Pourquoi.** Une facture doit avoir une seule devise. Rien ne le vérifie : les montants sont additionnés tels quels et le total prend la devise de la première ligne.

**Quoi faire.** Dans le constructeur et dans `add_line`, refuser une ligne dont la devise diffère de celle des lignes déjà présentes.

**Preuve.** `invoice.py:73-74`, `:80` et `:83`

```python
return self.lines[0].currency if self.lines else "EUR"
```

100 EUR + 100 USD affiche `Net: 200.00 EUR` et `Total: 240.00 EUR`.

## 7. La dernière ligne manque parfois sur la facture affichée

**Pourquoi.** Le `- 1` dans `range` supprime la dernière page quand elle ne contient qu'une ligne, soit pour 1, 21, 41… lignes. La ligne reste comptée dans le total : le détail et le total ne correspondent plus.

**Quoi faire.** Écrire `range(0, len(self.lines), LINES_PER_PAGE)`.

**Preuve.** `invoice.py:103`

```python
for start in range(0, len(self.lines) - 1, LINES_PER_PAGE):
```

Avec 1 ligne, 0 est affichée ; avec 21 lignes, 20 le sont ; avec 41 lignes, 40 le sont. Les cas à 2, 20 et 22 lignes sont corrects.

## 8. Deux factures peuvent avoir le même numéro

**Pourquoi.** Les numéros doivent être uniques. Le numéro est l'heure en secondes entières : deux factures créées dans la même seconde ont le même, ce qui est courant dans un import en lot.

**Quoi faire.** Utiliser un compteur persistant, incrémenté de façon atomique, avec une contrainte d'unicité là où les factures sont stockées.

**Preuve.** `invoice.py:70`

```python
self.number = "INV-%d" % int(time.time())
```

Deux imports à la suite ont tous deux reçu `INV-1798234219`.

## 9. La date d'échéance n'est pas portée à la fin du mois

**Pourquoi.** La règle est « 30 jours fin de mois ». Le code ajoute les 30 jours mais ne va pas jusqu'au dernier jour du mois : l'échéance imprimée est presque toujours trop tôt.

**Quoi faire.** Calculer `d = self.invoice_date + timedelta(days=30)`, puis renvoyer `d.replace(day=calendar.monthrange(d.year, d.month)[1])`.

**Preuve.** `invoice.py:93`

```python
return self.invoice_date + timedelta(days=30)
```

Une facture du 15/01/2025 affiche le 14/02/2025 au lieu du 28/02/2025.

## 10. Les demi-centimes ne sont pas arrondis vers le haut

**Pourquoi.** La règle demande l'arrondi au centime, demi vers le haut. `round()` arrondit les demis exacts au chiffre pair, et les `float` représentent mal des montants comme 1,005. Il peut donc manquer un centime par ligne, sur le net comme sur la TVA.

**Quoi faire.** Utiliser `Decimal` de bout en bout : lire prix et remises en `Decimal` depuis le texte, écrire les taux de TVA en `Decimal("0.20")`, et arrondir avec `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. Changer seulement `to_cents` ne suffit pas, car l'erreur existe déjà dans le `float`.

**Preuve.** `invoice.py:26`, et `:55-56` pour la lecture en `float`

```python
return round(amount, 2)
```

`to_cents(0.125)` donne 0,12 au lieu de 0,13 ; `to_cents(1.005)` donne 1,00 au lieu de 1,01 ; `to_cents(2.675)` donne 2,67 au lieu de 2,68.
