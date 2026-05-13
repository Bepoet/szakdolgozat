# Statistics modul

Ez a mappa az LLSM rangsorokhoz kapcsolódó statisztikai elemzéseket tartalmazza.

A főbb elemzési blokkok:

- Leave-One-Round-Out (LORO) stabilitásvizsgálat
- tie-break érzékenységi elemzés
- lokális Kendall- és Spearman-korrelációk
- hiányzó adatok vizsgálata
- top-k stabilitás
- éves rangsor-összehasonlítások

---

# Mappa struktúra

```text
statistics/
├── loro/
├── tie-break/
├── top-k/
├── mean_rank/
├── missing_datas/
│
├── compare_kendall_spearman_from_xlsx.py
├── create_rank_comparison_all_years.py
├── plot_kendall_spearman_simple.py
├── game_points.py
