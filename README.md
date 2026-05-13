# LLSM Ranking Analysis for Chess Team Competitions

This repository contains the implementation and statistical evaluation of an LLSM-based ranking framework applied to international chess team competitions.

The project was developed as part of a bachelor's thesis focusing on:

- ranking reconstruction,
- ranking stability,
- tie-break sensitivity,
- Leave-One-Round-Out (LORO) analysis,
- and local rank correlation analysis.

The datasets are based on Chess-Results tournament exports from:

- Chess Olympiads (2008–2024),
- FIDE Grand Swiss tournaments.

---

# Repository Structure

```text
datas/
    Raw tournament datasets

statistics/
    Statistical analyses and visualizations

statistics/loro/
    Leave-One-Round-Out stability analysis

statistics/tie-break/
    Tie-break sensitivity and local correlation analysis

main.py
    Main LLSM ranking computation
