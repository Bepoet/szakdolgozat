# Tie-break elemzés

Ez a mappa a sakkolimpiai végeredmények tie-break érzékenységének vizsgálatához tartozó kódokat tartalmazza.

## Cél

Az elemzés azt vizsgálja, hogy azonos pontszámú csapatcsoportokon belül mennyire tér el a hivatalos tie-break sorrend az LLSM alapú sorrendtől.

A vizsgált mutatók:

- lokális Kendall-korreláció,
- lokális Spearman-korreláció,
- pontazonos csoportok mérete,
- hibrid rangsorok,
- ranghely-változások.
## Bemenet

A bemeneti fájlok a végső rangsorokat tartalmazó Excel fájlok:

```text
final_rankings/*_final.xlsx
