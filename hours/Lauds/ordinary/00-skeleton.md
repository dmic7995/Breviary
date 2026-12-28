# Lauds — Ordinary Skeleton (Ad Laudes)

Pre-1955 Roman Breviary structural template. Variable slots (`[[...]]`) are populated from `../propers/` via `ordotools`.

1. **℣. Deus, in adjutórium meum inténde. ℟. Dómine, ad adjuvándum me festína.** *(FIXED)*
2. **5 Antiphonæ et 5 Psalmi / Canticum V.T.** *(SLOT -> `propers/psalms_and_antiphons`)*
3. **Capítulum** *(SLOT -> `propers/capitula`)*
4. **Hymnus** *(SLOT -> `propers/hymns`)*
5. **℣. et ℟.** *(SLOT -> `propers/verses`)*
6. **Antiphona ad Benedíctus & Cánticum Zachariæ (Luc. i. 68–79)** *(SLOT -> `propers/benedictus_antiphon`)*
7. **Preces Feriales (when prescribed)** *(SLOT -> `propers/preces`)*
8. **Dóminus vobíscum · Oratio (Collecta) & Commemorationes** *(SLOT -> `propers/collects`)*
9. **Benedicámus Dómino · Fidélium ánimæ** *(FIXED)*
