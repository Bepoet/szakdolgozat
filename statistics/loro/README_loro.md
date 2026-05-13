# Leave-One-Round-Out (LORO) elemzés

Ez a mappa a Leave-One-Round-Out (LORO) stabilitásvizsgálathoz tartozó kódokat tartalmazza.

## Cél

A LORO elemzés azt vizsgálja, hogy egy adott forduló eltávolítása mennyire változtatja meg az LLSM rangsort.

Minden fordulóra:

1. az adott forduló elhagyásával új LLSM rangsor készül,
2. majd ezt összehasonlítjuk a teljes rangsorral.

Az elemzés célja:

- a rangsor stabilitásának mérése,
- érzékeny fordulók azonosítása,
- súlyozási sémák összehasonlítása,
- rangváltozások elemzése.

---

# Bemenet

A bemeneti adatok fordulónkénti TXT fájlok:

```text
chess/chess_olympiad_2024/chessResultsList*.txt
