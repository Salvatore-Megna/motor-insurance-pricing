# Stima del costo dei sinistri e rischio di portafoglio nella RC auto

[![Svincolo autostradale visto dall’alto](assets/motor-insurance-pricing.jpg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html)

Una compagnia può stimare con precisione il costo totale dei sinistri anche se sovrastima il rischio di alcuni assicurati e sottostima quello di altri. Ho misurato quanto pesano questi errori su 544.206 polizze francesi e come cambia il saldo al rinnovo.

| Lingua | Dashboard | Rapporto | Sintesi |
| --- | --- | --- | --- |
| **Italiano** | [Apri](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html) | [PDF · 16 pagine](reports/motor-insurance-pricing-report-it.pdf) | [PDF · 1 pagina](reports/motor-insurance-pricing-brief-it.pdf) |
| [English](README.md) | [Open](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html) | [PDF · 16 pages](reports/motor-insurance-pricing-report-en.pdf) | [PDF · 1 page](reports/motor-insurance-pricing-brief-en.pdf) |

## Risultati

Nel **test 11** il costo previsto supera quello registrato di appena **19.473 € (+0,20%)**. Nei 12 gruppi definiti per età e classe di bonus–malus, la somma degli scarti in valore assoluto raggiunge però il **31,7%** del costo dei sinistri.

[![Nel test 11 i dieci gruppi in sovrastima totalizzano 1.575.266 € e i due in sottostima 1.555.793 €. Rimane una sovrastima di 19.473 €. Apri il portafoglio.](assets/preview-it.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html)

### Il test 11 nel contesto dei 50 test

Ho scelto il test 11 **a posteriori** perché è il caso in cui lo scarto percentuale assoluto del Gradient Boosting con calibrazione globale è più basso. La mediana sui 50 test è del **13,39%**. I test usano ripartizioni diverse dello stesso portafoglio e condividono parte delle polizze.

[![Nei 50 test lo scarto percentuale assoluto va dallo 0,20% al 161,80%. La mediana è 13,39%.](assets/study-it.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html)

## Metodo

Ho ripartito le polizze di [freMTPL2](NOTICE.md) in cinque campioni distinti a ogni ripetizione. Ho destinato circa il 60% alla stima, l’8% alla scelta degli iperparametri, il 6% alla calibrazione, il 6% alla selezione e il 20% al test. Ho confrontato quattro modelli di frequenza mantenendo comuni il costo medio stimato per sinistro e il metodo di calibrazione globale.

CatBoost e l’Explainable Boosting Machine (EBM) riducono la devianza media di Tweedie rispetto alla regressione di Poisson con spline lineari. **Manterrei il Gradient Boosting come riferimento** per questo portafoglio.

L’EBM riduce la devianza per polizza rispetto al Gradient Boosting in **41 test su 50**. Solo in **13 dei 41** diminuiscono anche lo scarto complessivo in valore assoluto e la somma degli scarti assoluti dei gruppi. La riduzione media della devianza è dello 0,43%. L’intervallo di confidenza al 95%, corretto per la sovrapposizione dei campioni, va da −0,22% a +1,08%. I conteggi descrivono queste ripartizioni. Non stimano la probabilità di successo su un nuovo portafoglio.

### Composizione del portafoglio e limiti

Una compagnia può conoscere il totale degli anni-polizza al rinnovo prima di disporre del dettaglio per età. Nella vista **Rinnovi**, l’esposizione di ciascun gruppo può aumentare o diminuire fino al 10%, mantenendo fissi il totale degli anni-polizza e lo scarto per anno-polizza in ogni gruppo. I limiti indicano quali saldi sono compatibili con queste ipotesi.

Questi scarti non misurano perdite o risparmi. Prima di correggere la tariffa verificherei se persistono su più annualità a pari maturazione dei sinistri. Per stimare il beneficio di un cambio di modello occorrerebbe confrontare il margine medio sull’insieme delle offerte, comprese quelle rifiutate dagli assicurati, tenendo conto di premi, sinistri, spese e riassicurazione.

## Esplora la dashboard

Con il Gradient Boosting calibrato, il solo totale basta a determinare il segno del saldo in 46 test su 50. Il dettaglio per età risolve tre dei quattro casi incerti. Nel [test 1](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#renewals-test=1), una volta nota l’esposizione per età, rimane possibile soltanto una sottostima. Nel [test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#renewals-test=11) il saldo può ancora variare da **−131.927 € a +170.873 €**. [Metodo e limiti nella dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#metodo).

## Verifica dei risultati

Per lavorare offline, [scarica il progetto](https://github.com/Salvatore-Megna/motor-insurance-pricing/archive/refs/heads/main.zip), estrai lo ZIP e apri `docs/it/index.html` nel browser. Esegui i comandi dalla cartella principale.

Con Python 3.10 o successivo e la sola libreria standard, verifica i confronti tra modelli, gli scarti, i vincoli sui rinnovi e le figure a partire dai [dati aggregati](data/).

```sh
python -m src.mtpl
python tools/figure.py --check
python tools/bundle.py check
python -B tools/study_figure.py --check
python -B -m unittest discover -s tests -v
```

In alcuni gruppi il costo dei sinistri dipende da pochissimi assicurati. Per tutelarne la riservatezza pubblico solo dati aggregati a livello di portafoglio. La [guida tecnica](TECHNICAL.it.md) distingue le verifiche possibili con questi dati dalle stime che richiedono le singole polizze.

[Stima dei modelli](src/fitting/) · [Confronti statistici](src/mtpl/) · [Scarti e rinnovi](data/renewals.csv) · [Test](tests/)

---

**Salvatore Megna** · [Indice dei rapporti](reports/) · [Fonti e crediti](NOTICE.md) · [Portfolio](https://salvatore-megna.github.io/Salvatore-Megna/)
