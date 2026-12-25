# Come riprodurre l’analisi dei costi dei sinistri RC auto

[Progetto](README.it.md) · [English](TECHNICAL.md) · [Rapporto completo](reports/motor-insurance-pricing-report-it.pdf) · [Dashboard](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html)

Un modello può migliorare le previsioni sulle singole polizze e al tempo stesso aumentare l’errore sul costo totale dei sinistri. Anche quando il saldo è vicino a zero, gli scarti nei singoli gruppi possono essere ampi. Questa guida distingue i risultati verificabili con i riepiloghi pubblicati da quelli che richiedono i dati originali sulle polizze e sui sinistri.

## 1. Eseguire l’analisi offline

Estrai l’archivio del progetto e apri un terminale nella cartella principale. Per eseguire questi comandi bastano Python 3.10 o successivo e la libreria standard.

~~~sh
python -m src.mtpl
python -m unittest discover -s tests -v
python tools/figure.py --check
python tools/bundle.py check
~~~

Il [programma di analisi](src/mtpl/__main__.py) restituisce i risultati in formato JSON. Nei tre file CSV lo stesso numero di test identifica sempre la stessa ripartizione del portafoglio, indipendentemente dalla posizione dei modelli in graduatoria.

| Dati di partenza | Risultati riproducibili |
|---|---|
| [Devianze a confronto sulle stesse polizze](data/paired.csv) | Quattro confronti della devianza per polizza, misure di incertezza e numero di test in cui l’EBM migliora più indicatori contemporaneamente |
| [Scarti di portafoglio ed esiti al rinnovo](data/renewals.csv) | Minimo e mediana degli scarti percentuali in valore assoluto del Gradient Boosting calibrato e numero di ripartizioni in cui si può determinare il segno del saldo al rinnovo |
| [Esempi selezionati](data/examples.csv) | Grafico iniziale, saldi con segno dei test 1, 11 e 33 e limiti del saldo al rinnovo illustrati per i test 1 e 11 |

Le devianze, gli indicatori di miglioramento e le classificazioni dei rinnovi sono dati di partenza. I riepiloghi omettono le righe dei singoli gruppi all’interno di ciascun test. Per ricostruire questi dati servono la sinistrosità osservata e le previsioni dei modelli.

### Rigenerare il grafico iniziale

Il [programma che genera il grafico](tools/figure.py) legge la riga del test 11 nel file degli esempi e disegna due barre a tinta unita sulla stessa scala in euro. Per salvare le versioni italiana e inglese del grafico in formato SVG in una cartella separata, esegui il comando seguente.

~~~sh
python tools/figure.py --out regenerated
~~~

Le due barre rappresentano separatamente il totale delle sovrastime e quello delle sottostime. Il grafico mostra il saldo che rimane dopo la compensazione. Nel file degli esempi tutti gli importi sono arrotondati all’euro più vicino dopo l’aggregazione. Una cella vuota indica un dettaglio omesso. Uno zero esplicito, come quello delle sottostime nel test 33, indica un importo nullo.

### Verificare le dashboard

Per consultare le dashboard offline, estrai l’archivio e apri `docs/it/index.html` oppure `docs/en/index.html` in un browser con JavaScript abilitato. Ciascun file contiene grafici, caratteri, dati e script. Le tre viste riguardano il portafoglio, i rinnovi e il confronto fra modelli. Il browser genera localmente i file CSV da scaricare.

Lo [strumento di gestione dei file HTML](tools/bundle.py) separa una dashboard nei suoi componenti e permette di riassemblarli. Usa una cartella nuova e scegli un nome di file che non sia già in uso.

~~~sh
python tools/bundle.py unpack en extracted-en
python tools/bundle.py build extracted-en rebuilt-en.html
~~~

Il comando `check` confronta entrambi i file HTML ricostruiti con gli originali, byte per byte. Questa verifica riguarda l’integrità delle dashboard che contengono i risultati già calcolati. Per stimare i modelli occorre seguire la procedura separata descritta nella sezione 3.

Per eseguire i [test facoltativi nel browser](tests/test_dashboard.py), usa Playwright per Python 1.62.0 con Chromium e avvia `python tests/test_dashboard.py`. Se necessario, imposta la variabile `CHROMIUM` sul percorso di un eseguibile locale compatibile. Le prove in Chromium simulano le dimensioni dello schermo e le modalità di interazione di computer, tablet e telefoni. La verifica si limita a queste condizioni emulate.

## 2. Interpretare i risultati

### Quando gli errori si compensano

Lo studio raggruppa le polizze per età del conducente e classe bonus–malus. Le prime cinque fasce di età terminano rispettivamente a 21, 25, 40, 60 e 75 anni. La sesta comprende i conducenti di oltre 75 anni. Dividendo ogni fascia in due alla soglia di 100 del coefficiente bonus–malus si ottengono dodici gruppi. Mantenere le soglie delle analisi precedenti rende confrontabili i risultati.

Per il gruppo $g$, indichiamo con $P_g$ il costo previsto, con $O_g$ il costo registrato e con $E_g$ l’esposizione in anni-polizza. Lo scarto è $d_g=P_g-O_g$. Posto $O=\sum_g O_g$, definiamo lo scarto percentuale complessivo con segno $b$ e la somma degli scarti assoluti dei gruppi in percentuale del costo registrato $H$.

$$
b=100\,\frac{\sum_g d_g}{O}, \qquad
H=100\,\frac{\sum_g |d_g|}{O}.
$$

Il confronto fra modelli si basa su $|b|$ e $H$. La compensazione fra gruppi può ridurre $|b|$ anche quando $H$ resta elevato. All’interno di uno stesso gruppo gli errori possono già essersi compensati prima del calcolo di entrambe le misure.

Per il Gradient Boosting con calibrazione globale, il [file degli scarti di portafoglio](data/renewals.csv) riporta $b$ in punti percentuali con sei cifre decimali. Prima di calcolare la mediana occorre prendere il valore assoluto di ogni riga. Il test 11 è stato scelto a posteriori perché, fra i 50 test, presenta lo scarto percentuale più basso in valore assoluto, pari allo 0,20% contro una mediana del 13,39%. La somma degli scarti assoluti dei gruppi raggiunge il 31,7% del costo registrato. Nel test 33 tutti i dodici gruppi presentano scarti dello stesso segno, quindi le due misure coincidono prima dell’arrotondamento.

Queste cifre misurano l’errore di previsione. Per stimare la redditività servirebbero anche informazioni sui premi, sulle spese, sulla riassicurazione e sulle offerte accettate o rifiutate.

### Confronti appaiati della devianza e incertezza

Ogni riga della [tabella dei confronti appaiati](data/paired.csv) corrisponde a uno dei 50 campioni di test. I quattro modelli per la previsione della frequenza dei sinistri sono la regressione di Poisson con spline lineari, il Gradient Boosting di base, CatBoost e l’Explainable Boosting Machine (EBM). Tutti utilizzano lo stesso costo medio per sinistro, stimato sul campione di addestramento. In ogni ripartizione si stima un fattore di calibrazione globale specifico per ciascun modello sullo stesso campione di calibrazione.

I quattro valori numerici sono devianze di Tweedie di potenza 1,5, ponderate per l’esposizione. Per la polizza $i$, indichiamo con $e_i$ l’esposizione in anni-polizza, con $y_i$ il costo registrato diviso per l’esposizione e con $\mu_i$ il premio puro annuo previsto, che deve essere positivo. La [funzione di valutazione](src/fitting/metrics.py) calcola la devianza seguente.

$$
D=\frac{4}{\sum_i e_i}\sum_i e_i
\left(\sqrt{\mu_i}+\frac{y_i}{\sqrt{\mu_i}}-2\sqrt{y_i}\right).
$$

Il [codice di confronto](src/mtpl/comparison.py) calcola $100(D_{\mathrm{rif}}-D_{\mathrm{candidato}})/D_{\mathrm{rif}}$ per ciascun test e poi la media delle 50 riduzioni percentuali. Un valore positivo favorisce il candidato. Per ricalcolare le devianze di partenza occorrono i costi osservati, le esposizioni e le previsioni per singola polizza.

| Candidato | Riferimento | Riduzione media | Intervallo al 95% | Valore p corretto con Holm |
|---|---|---:|---:|---:|
| CatBoost | Poisson con spline lineari | 1,466% | da 0,17% a 2,76% | 0,041 |
| EBM | Poisson con spline lineari | 1,744% | da 0,31% a 3,18% | 0,037 |
| CatBoost | Gradient Boosting di base | 0,149% | da −0,33% a 0,63% | 0,269 |
| EBM | Gradient Boosting di base | 0,432% | da −0,22% a 1,08% | 0,186 |

I campioni di test hanno polizze in comune. Trattare le riduzioni come indipendenti porterebbe a sottostimare l’incertezza. Indicando con $s$ la deviazione standard campionaria delle riduzioni, l’errore standard approssimato di Nadeau–Bengio è $s\sqrt{1/50+0{,}20/0{,}60}$, dove 0,20 e 0,60 sono le quote riservate al test e all’addestramento. Gli intervalli di confidenza bilaterali al 95% utilizzano 49 gradi di libertà e si riferiscono a ciascun confronto preso singolarmente. La procedura di Holm corregge i valori p dei quattro test unilaterali sull’ipotesi di una riduzione media positiva. Entrambi gli intervalli rispetto al Gradient Boosting includono lo zero.

Le ultime tre colonne di `paired.csv` confrontano l’EBM con il Gradient Boosting di base. Ogni indicatore vale 1 se nel medesimo test l’EBM ottiene un valore strettamente inferiore e 0 altrimenti. Gli indicatori sono stati calcolati prima dell’arrotondamento.

| Colonna | Misura confrontata |
|---|---|
| `ebm_lower_abs_balance` | Scarto percentuale in valore assoluto dell’intero portafoglio |
| `ebm_lower_group_error` | Somma degli scarti assoluti dei gruppi in rapporto al costo registrato |
| `ebm_lower_radius_per_year` | Raggio di incertezza per anno-polizza conoscendo solo l’esposizione totale |

L’EBM riduce la devianza in 41 ripartizioni. In 13 di queste migliorano anche entrambe le misure di portafoglio e in nove migliorano tutte e quattro le misure. I [test di verifica](tests/test_science.py) ricostruiscono le intersezioni a partire dagli indicatori e dalle devianze. Per verificare gli indicatori originari in modo indipendente servono i dati dei singoli gruppi. Questi conteggi descrivono le ripartizioni osservate. Non stimano la probabilità di miglioramento su un nuovo portafoglio.

### La composizione del portafoglio al rinnovo

Un cambiamento nella composizione del portafoglio può alterare la compensazione fra gruppi. Nello scenario centrale si mantiene fisso lo scarto storico per anno-polizza $r_g=d_g/E_g$ di ciascun gruppo, mentre la sua esposizione può aumentare o diminuire fino al 10%. Indichiamo con $x_g$ la variazione dell’esposizione e con $\rho$ la frazione massima consentita. Se si conosce solo l’esposizione totale, le variazioni ammissibili soddisfano $|x_g|\leq\rho E_g$ e $\sum_g x_g=0$. Se si conosce anche l’esposizione di ciascuna fascia di età e la si mantiene al valore osservato, la somma delle variazioni deve essere nulla anche all’interno di ogni fascia.

Posto $S=\sum_g d_g$, per simmetria si ottiene il seguente intervallo per il saldo di portafoglio in euro, valido in entrambi i casi.

$$
R(\rho)=\max_{x\text{ ammissibile}}\sum_g r_g x_g, \qquad
S-R(\rho)\leq S+\sum_g r_g x_g\leq S+R(\rho).
$$

Il punto medio minimizza il massimo errore assoluto possibile nella ricostruzione del saldo. Il raggio misura l’incertezza residua. Il [codice di ottimizzazione](src/mtpl/minimax.py) costruisce una variazione ammissibile e un limite duale che coincide con il valore ottenuto. I [test sul metodo](tests/test_methods.py) verificano questo certificato di ottimalità tramite un calcolo indipendente dell’allocazione su dati sintetici. Per riprodurre i raggi originari servirebbero le esposizioni e gli scarti unitari dei singoli gruppi.

Nel file `renewals.csv`, le colonne `sign_total` e `sign_age` si riferiscono allo scenario del 10%. Il valore −1 indica che tutti i saldi ammissibili sono negativi, +1 che sono tutti positivi e 0 che l’intervallo comprende lo zero. Contando i valori diversi da zero si ottengono 46 test con segno determinato conoscendo solo l’esposizione totale e 49 con il dettaglio per età. La differenza riguarda i test 1, 36 e 49.

| Esempio | Sola esposizione totale | Esposizione totale e per età |
|---|---:|---:|
| [Test 1](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#renewals-test=1) | da −164.755 € a +22.765 € | da −80.112 € a −61.879 € |
| [Test 11](https://salvatore-megna.github.io/Salvatore-Megna/Insurance/it/index.html#renewals-test=11) | da −171.738 € a +210.684 € | da −131.927 € a +170.873 € |

Nel test 11 il segno rimane incerto anche con il dettaglio per età. Per questi due esempi il cursore della dashboard permette di variare $\rho$ da 0 al 10%. A parità di esposizioni totali osservate, le variazioni ammissibili sono proporzionali a $\rho$. La dashboard interpola quindi fra il saldo osservato e ciascuno dei due estremi calcolati al 10%. Poiché gli importi di partenza sono arrotondati all’euro, i valori intermedi sono approssimativi, soprattutto in prossimità di un cambio di segno. Per classificare i 50 test si usano i limiti originari al 10%, prima dell’arrotondamento. Gli intervalli descrivono le redistribuzioni ammissibili dell’esposizione a scarti unitari fissi, senza attribuire probabilità agli esiti del rinnovo.

## 3. Stimare i modelli sulle singole polizze

### Selezione delle polizze e uso delle informazioni

L’analisi utilizza due versioni di [CASdatasets](NOTICE.md). Uno studio precedente aveva riservato al test 133.780 delle 668.896 polizze riconciliate. Ricostruendo quella ripartizione si identificano le polizze da escludere prima di confrontare nuovamente i modelli. La versione utilizzata per lo studio attuale contiene in origine 677.991 polizze. Dopo l’esclusione del precedente campione di test ne restano 544.211. Si escludono altre cinque polizze con più di cinque sinistri abbinati. Alle 544.206 polizze rimanenti corrispondono 21.102 importi di sinistro. Per 974 polizze l’esposizione viene limitata a un anno. Nel confronto principale gli importi dei sinistri non hanno un limite superiore.

Il [codice di preparazione dei dati](src/fitting/cohort.py) aggrega gli importi per polizza prima di unire le tabelle, così da conteggiare una sola volta l’esposizione di ciascuna polizza. Il numero di sinistri registrato corrisponde al numero di importi positivi abbinati. Alle polizze senza sinistri abbinati si assegna un costo nullo. L’identificativo serve per unire le tabelle e assegnare le polizze ai campioni. La durata funge da peso nella stima del tasso annuo e permette di convertire il premio puro annuo nel costo per il periodo coperto. Sia l’identificativo sia la durata sono esclusi dalle variabili esplicative. I costi registrati possono differire dagli importi liquidati in via definitiva.

| Campione | Quota prevista | Polizze nella prima ripartizione | Funzione |
|---|---:|---:|---|
| Addestramento | 60% | 326.642 | Stimare la frequenza e il costo medio dei sinistri |
| Messa a punto | 8% | 43.580 | Scegliere la complessità all’interno di ogni famiglia di modelli |
| Calibrazione | 6% | 32.564 | Stimare il fattore di scala e le correzioni per gruppo |
| Selezione | 6% | 33.005 | Applicare la regola di scelta definita in anticipo |
| Test | 20% | 108.415 | Valutare i modelli una volta fissate le scelte |

La [sequenza dei semi](src/fitting/design.py) comprende, nell’ordine, `20261212`, `20261213`, `20261214` e tutti gli interi da `270001` a `270047` inclusi. Una trasformazione deterministica degli identificativi utilizza l’aritmetica a 32 bit senza segno. Una seconda assegnazione, con il seme ottenuto applicando l’operatore XOR al seme iniziale e a `0x5EED`, suddivide il 20% intermedio fra messa a punto, calibrazione e selezione. Ogni polizza ha un unico ruolo in ciascuna ripartizione e può cambiare ruolo fra ripartizioni. Questo disegno valuta la sensibilità al campionamento all’interno di un solo portafoglio. Per estendere le conclusioni a un’altra compagnia o a un altro periodo servono riscontri indipendenti.

### Specifiche dei modelli

Gli [stimatori](src/fitting/predictors.py) modellano la frequenza annua dividendo il numero di sinistri per l’esposizione e utilizzando quest’ultima come peso nella regressione di Poisson. Il costo medio comune si ottiene dividendo il costo totale dei sinistri registrati nel campione di addestramento per il numero di sinistri abbinati nello stesso campione. Moltiplicando la frequenza prevista per questo costo medio si ottiene il premio puro annuo prima della calibrazione.

- Il riferimento attuariale utilizza [spline lineari](src/fitting/spline.py) con nodi fissi e una penalizzazione ridge di 0,0005 su tutti i coefficienti tranne l’intercetta. I segmenti lineari si raccordano in ciascun nodo, dove la pendenza può cambiare. I nodi svolgono una funzione diversa dalle fasce di età usate per valutare gli scarti di gruppo.
- Il modello predittivo di riferimento utilizza il Gradient Boosting basato su istogrammi, con funzione di perdita di Poisson, 120 iterazioni, un massimo di 15 foglie e seme `42`. Un’[analisi di sensibilità separata](src/fitting/tuned.py) utilizza i pesi del campione esterno di messa a punto e sceglie fra 15 e 31 foglie.
- CatBoost usa direttamente le variabili categoriche, il metodo di boosting `Plain`, profondità di 4 e 6 livelli e arresto anticipato sul campione di messa a punto. In un esperimento separato sul costo medio dei sinistri, la [funzione obiettivo Gamma](src/fitting/gamma.py) personalizzata restituisce le derivate prima e seconda di $\eta+y\exp(-\eta)$ rispetto al logaritmo della previsione $\eta$, entrambe con segno invertito.
- Per l’EBM si confrontano una configurazione senza interazioni e una con dieci interazioni. Per l’arresto anticipato si riserva internamente il 15% del campione di addestramento. La scelta fra le due configurazioni avviene sul campione esterno di messa a punto.

La calibrazione globale moltiplica la previsione per il rapporto fra il costo registrato e quello previsto dei sinistri nel campione di calibrazione. Tutti e quattro i modelli nella tabella dei confronti adottano questa correzione. Una variante separata introduce un fattore di credibilità per gruppo. Per attenuare la correzione si assegna al valore neutro di uno un peso iniziale equivalente a 2.000 anni-polizza. Il fattore è vincolato fra 0,95 e 1,15.

La [regola di selezione](src/fitting/metrics.py) confronta dieci possibili alternative con la regressione di Poisson con spline lineari. Richiede una riduzione della devianza di almeno l’1%, un peggioramento massimo di due punti percentuali per ciascuno dei due errori di portafoglio e un calo dell’indice di Gini non superiore a 0,01. Fra i modelli che soddisfano tutte le condizioni si sceglie quello con la devianza più bassa. Se nessuno le soddisfa, si mantiene il riferimento. I confronti appaiati della sezione 2 valutano specifiche fisse dei modelli indipendentemente da questa regola.

### Ripetere la stima con i dati originali in locale (facoltativo)

Per questa procedura servono i dati originali sulle polizze e sui sinistri. Prima di procurarteli, consulta le [condizioni di utilizzo delle fonti](NOTICE.md). Usa le due revisioni indicate nella tabella, ciascuna delle quali contiene `freMTPL2freq.rda` e `freMTPL2sev.rda`. Salva i quattro file fuori dalla cartella del progetto con i nomi locali riportati di seguito. Il programma di caricamento verifica le impronte SHA-256 prima di leggere la struttura dei dati, poi controlla la ripartizione dello studio precedente e l’insieme delle polizze incluse nel campione finale.

| Versione | Repository CASdatasets alla revisione utilizzata | Nomi dei file locali |
|---|---|---|
| Campione di test precedente | [324c15c · pkg/data](https://github.com/dutangc/CASdatasets/tree/324c15c9995df24c5a36a99087406c526d24c534/pkg/data) | `legacy-freq.rda`, `legacy-sev.rda` |
| Studio attuale | [227fb56 · data](https://github.com/dutangc/CASdatasets/tree/227fb56b8734bdb7c0327a41180e01d2ddaeaf26/data) | `current-freq.rda`, `current-sev.rda` |

Le [versioni delle dipendenze dirette](requirements-fit.txt) corrispondono all’ambiente originale con Python 3.13. Il [programma di stima sulle singole polizze](src/fitting/__main__.py) stima, calibra e valuta i modelli per una ripartizione. Esegui l’esempio dalla cartella principale del progetto in un ambiente isolato con le dipendenze indicate e i quattro file salvati in `../cas-inputs`. Il comando stima effettivamente i modelli e può richiedere risorse di calcolo considerevoli.

~~~sh
python -m src.fitting ../cas-inputs --test 11
~~~

Il comando restituisce la configurazione selezionata, il costo medio comune per sinistro e le metriche sul campione di test per cinque modelli di frequenza con lo stesso costo medio e tre varianti di calibrazione. Il quinto modello è la versione del Gradient Boosting messa a punto separatamente. È escluso sia dalla selezione fra undici modelli sia dal confronto fra quattro modelli. Per ciascuna delle quindici combinazioni, il risultato in formato JSON riporta la devianza e lo scarto percentuale con segno.

**Verifiche svolte per questa edizione.** Durante la preparazione del progetto è stata eseguita la funzione `cohort.prepare` sui quattro file originali. Per ciascuna delle 600 combinazioni di test e gruppo sono stati confrontati i valori originari e quelli ricostruiti del numero di polizze, dell’esposizione e del costo registrato. Il repository esclude i dati individuali, i modelli già stimati, le previsioni per polizza e le righe dei singoli gruppi. Per questa edizione i modelli non sono stati stimati nuovamente. Le verifiche non hanno coperto l’intera procedura facoltativa di stima su una singola ripartizione.
