# RC auto · Quando gli errori si compensano

**Italiano** · [English](README.en.md) · [Dashboard IT](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html) · [Dashboard EN](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/en/index.html) · [Metodo e codice](TECHNICAL.md)

Su un portafoglio francese di RC auto, il Gradient Boosting ha sovrastimato il costo totale dei sinistri dello **0,20%**. Dividendo le polizze in 12 gruppi per età e bonus–malus, la somma degli scarti assoluti raggiunge però il **31,7%** del costo registrato. Le sovrastime hanno compensato quasi interamente le sottostime.

Ho scelto questo esempio **a posteriori**. Nelle 50 ripartizioni delle stesse 544.206 polizze di freMTPL2, il test 11 è quello in cui il Gradient Boosting con calibrazione globale ha ottenuto il più piccolo scarto percentuale in valore assoluto. La mediana è del **13,39%**. Se cambia la composizione del portafoglio al rinnovo, il saldo può cambiare segno.

[![Nel test 11 i dieci gruppi in sovrastima totalizzano 1.575.266 € e i due in sottostima 1.555.793 €. Rimane una sovrastima di 19.473 €. Apri il portafoglio.](assets/preview-it.svg)](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html)

*Le due barre confrontano sulla stessa scala i totali delle sovrastime e delle sottostime. Per esplorare i dati offline, estrai la cartella e apri una delle due dashboard nel browser.*

## Conviene sostituire il Gradient Boosting?

Per questo portafoglio manterrei il **Gradient Boosting come riferimento**. Ho confrontato i modelli di frequenza usando la stessa stima del costo medio per sinistro e lo stesso metodo di calibrazione globale. CatBoost e l’Explainable Boosting Machine (EBM) riducono la devianza media di Tweedie rispetto alla regressione di Poisson con spline lineari. Il confronto con il Gradient Boosting è meno netto.

L’EBM riduce la devianza per polizza rispetto al Gradient Boosting in **41 test su 50**. Solo in **13 dei 41** diminuiscono anche lo scarto complessivo in valore assoluto e la somma degli scarti assoluti dei gruppi. La riduzione media della devianza è dello 0,43%. L’intervallo di confidenza al 95%, corretto per la sovrapposizione dei campioni, va da −0,22% a +1,08%. I conteggi descrivono queste ripartizioni. Non stimano la probabilità di successo su un nuovo portafoglio.

## Quanto conta sapere chi rinnova?

Una compagnia può conoscere il totale degli anni-polizza al rinnovo prima di disporre del dettaglio per età. Nella vista **Rinnovi**, l’esposizione di ciascun gruppo può aumentare o diminuire fino al 10%, mantenendo fissi il totale degli anni-polizza e lo scarto per anno-polizza in ogni gruppo. I limiti indicano quali saldi sono compatibili con queste ipotesi.

Con il Gradient Boosting calibrato, il solo totale basta a determinare il segno del saldo in 46 test su 50. Il dettaglio per età risolve tre dei quattro casi incerti. Nel [test 1](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#renewals-test=1), una volta nota l’esposizione per età, rimane possibile soltanto una sottostima. Nel [test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#renewals-test=11) il saldo può ancora variare da **−131.927 € a +170.873 €**.

Questi scarti non misurano perdite o risparmi. Prima di correggere la tariffa verificherei se persistono su più annualità a pari maturazione dei sinistri. Per stimare il beneficio di un cambio di modello occorrerebbe confrontare il margine medio sull’insieme delle offerte, comprese quelle rifiutate dagli assicurati, tenendo conto di premi, sinistri, spese e riassicurazione.

## Verificare i risultati

Dalla radice del progetto, con Python 3.10 o successivo e senza installare librerie aggiuntive, il primo comando ricalcola i confronti fra modelli, la mediana e il numero di test in cui si può determinare il segno del saldo. Il secondo verifica le due figure a partire dai [totali del test 11](data/examples.csv).

```sh
python -m src.mtpl
python tools/figure.py --check
```

La [guida tecnica in inglese](TECHNICAL.md) distingue la verifica degli aggregati dalla stima dei modelli sui dati individuali. I riepiloghi riguardano il portafoglio francese. Per tutelare i gruppi in cui il costo dipende da pochissimi assicurati, i dati pubblicati si fermano al livello del portafoglio. La guida specifica quali risultati si possono verificare con questi dati.

**Salvatore Megna** · [Fonti, contributi e software di terzi](NOTICE.md)
