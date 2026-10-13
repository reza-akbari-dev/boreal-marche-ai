# Head B - Recommendation Engine Summary

## Basket representation

The recommendation engine uses invoice-level baskets built from the cleaned retail transactions.

- Invoices: 36,604
- Products: 4,623
- Non-zero basket cells: 766,108
- Matrix density: 0.4527%

Estimated dense memory usage:

- 161.38 MB

Sparse CSR memory usage:

- 3.79 MB

Memory saving:

- 97.65%

A sparse representation was therefore selected.

## Apriori vs FP-Growth

Both algorithms were tested with:

- minimum support = 0.02
- maximum itemset length = 3

Results:

- Apriori: 227 itemsets, 14.90 seconds
- FP-Growth: 227 itemsets, 1.69 seconds

FP-Growth produced the same itemsets much faster and was selected for production.

## Support and confidence sweep

The tested support values were:

- 0.01
- 0.015
- 0.02
- 0.03

The tested confidence values were:

- 0.20
- 0.30
- 0.40
- 0.50

The selected production settings were:

- minimum support = 0.015
- minimum confidence = 0.40
- lift > 1

These settings produced:

- 419 frequent itemsets
- 91 final association rules
- average lift approximately 12.52

This was selected as a balance between rule quantity and rule strength.

## Example strong rule

PINK REGENCY TEACUP AND SAUCER
→ GREEN REGENCY TEACUP AND SAUCER

- support = 0.0173
- confidence = 0.841
- lift = 32.54

## High-confidence / lower-lift example

RED HANGING HEART T-LIGHT HOLDER
→ WHITE HANGING HEART T-LIGHT HOLDER

- support = 0.0316
- confidence = 0.708
- lift = 5.30

This demonstrates why confidence alone is not sufficient. A rule may have high confidence partly because the consequent product is already popular. Lift measures how much stronger the association is than expected from baseline popularity.

## Recommendation service

The production recommender loads the final JSON rule set and:

1. checks which rules match the current basket,
2. excludes products already in the basket,
3. scores candidates using confidence × lift,
4. returns the top recommendations,
5. includes a "because you added X" explanation.

Example:

Input basket:

- PINK REGENCY TEACUP AND SAUCER

Recommendations:

1. GREEN REGENCY TEACUP AND SAUCER
2. ROSES REGENCY TEACUP AND SAUCER

## Temporal holdout evaluation

Training data:

- transactions before 2011-09-01

Test data:

- transactions from 2011-09-01 onward

### Rule-based FP-Growth recommender

- Evaluated baskets: 3,542
- Hits: 274
- Hit-rate@5: 0.0774
- Coverage: 0.0106

### Popularity baseline

- Evaluated baskets: 6,599
- Hits: 139
- Hit-rate@5: 0.0211
- Coverage: 0.0011

The rule-based recommender substantially outperformed the popularity baseline on Hit-rate@5 and catalog coverage.

The rule-based Hit-rate@5 is conditional on baskets for which at least one recommendation rule fires.
