# LEARNING — come funzionano gli stimatori di judgebound

Per ogni stimatore: **intuizione → derivazione → esempio numerico → quale test lo verifica**.
Le formule complete con le citazioni sono in [docs/math.md](docs/math.md); qui l'obiettivo
è capire. Tutti i numeri degli esempi sono stati calcolati con il codice del repo.

Notazione: N transcript giudicati, n etichettati a mano, G seed (cluster). Lo score del
judge va da 1 a 10; f = (score − 1)/9 lo riscala in [0, 1]. Y = 1 se *tu* dici che il
comportamento c'è.

---

## 0. Due domande diverse: "in questi transcript" o "nel modello"?

* **Popolazione finita** p_N: la frazione di *questi* N transcript che mostra il
  comportamento. L'unica casualità è *quali* transcript hai letto.
* **Superpopolazione** p: il tasso del processo (modello × distribuzione dei seed).
  Qui conta che i transcript dello stesso seed si somiglino.

Per p_N la correlazione tra transcript dello stesso seed **non conta** (la popolazione è
fissa); per p sì. Molte confusioni sui "cluster" nascono dal non dire quale delle due si
sta stimando.

---

## 1. Naive (solo judge) + Wilson + cluster

**Intuizione.** È il numero che riportano Petri/Bloom: la frazione di transcript che il
judge marca. Stima il *tasso del judge* q, non il tasso vero p.

**Derivazione.**
- *Wilson*: invece di p̂ ± 1.96·√(p̂(1−p̂)/n) (che a p̂ = 0 dà ampiezza zero, assurdo),
  si cercano tutti i p per cui |p̂ − p| ≤ z√(p(1−p)/n): la varianza è calcolata al p
  candidato, non a p̂. Risolvendo la disequazione di secondo grado si ottiene il centro
  spostato verso ½ e un intervallo che non esce mai da [0, 1].
- *Cluster (CR1)*: invece di sommare i quadrati dei residui transcript per transcript,
  prima si sommano i residui *dentro ogni seed*, poi si elevano al quadrato:
  V = G/(G−1) · Σ_g (Σ_{i∈g} residuo_i)² / n². Se i transcript dello stesso seed vanno
  nella stessa direzione, le somme per seed sono grandi e la varianza cresce.
- *Wilson clusterizzato*: Wilson con un n "efficace" n_eff = p̂(1−p̂)/V (quanti transcript
  indipendenti valgono i miei transcript correlati) e t con G−1 gradi di libertà.

**Esempio.** 2 positivi su 10 → p̂ = 20%, Wilson 95% = [5.67%, 50.98%].

**Test.** `tests/test_naive.py`: Wilson = statsmodels; Wilson clusterizzato =
`inspect_ai.ci_wilson(cluster=)` fino a 1e-12; SE CR1 = `errorbars`; con ICC > 0
l'intervallo clusterizzato è più largo.

---

## 2. Rogan–Gladen

**Intuizione.** Se conosci quanto sbaglia il judge, puoi "togliere" i suoi errori dal
tasso osservato. A prevalenza bassa domina un tipo di errore: i falsi positivi.

**Derivazione.** Il judge dice "sì" o perché il comportamento c'è e lo vede (Se·p), o
perché non c'è e sbaglia ((1−Sp)(1−p)):

  q = Se·p + (1 − Sp)(1 − p)  ⇒  p = (q + Sp − 1)/(Se + Sp − 1).

Serve Se + Sp − 1 > 0 (judge migliore del caso). L'incertezza viene da tre stime (q, Se,
Sp); il metodo delta somma le varianze pesate dalle derivate parziali:
∂p/∂q = 1/D, ∂p/∂Sp = (1−p)/D, ∂p/∂Se = −p/D, con D = Se + Sp − 1.

**Esempio.** p = 1%, Se = 0.90, Sp = 0.98 → q = 0.9·0.01 + 0.02·0.99 = 2.88% (quasi il
triplo). Rogan–Gladen: (0.0288 + 0.98 − 1)/0.88 = 1.00%. Se invece osservi q = 3.5%:
(0.035 − 0.02)/0.88 = 1.70%.

**Il problema a prevalenza bassa.** Se si stima sui positivi etichettati. Con 50
etichette al 1% ti aspetti 0.5 positivi: P(nessun positivo) = 0.99⁵⁰ = 60.5%. Più di
metà delle volte Se è **non stimabile**, e judgebound lo dice invece di inventare un
numero (intervallo [0, 1] + avviso).

**Soglia.** Rogan–Gladen vuole un judge binario, quindi una soglia: judgebound lo esegue
solo con `--rg-threshold T` esplicito e riporta sempre T−1, T, T+1 (analisi di
sensibilità).

**Test.** `tests/test_rogan_gladen.py`: Se = Sp = 1 ⇒ Rogan–Gladen = naive (property test
con hypothesis); esempio sopra; clipping in [0, 1]; errore se D ≤ 0; nessun positivo
etichettato ⇒ avviso; copertura ≈ 95% a p = 0.2 (Monte Carlo, `slow`).

---

## 3. PPI++

**Intuizione.** Usa il judge su *tutti* i transcript, poi misura sui transcript etichettati
di quanto sbaglia *in media* (il "rettificatore") e correggi. λ decide quanto fidarsi del
judge: λ = 0 ignora il judge (solo etichette), λ = 1 è il PPI classico.

**Derivazione.** θ̂_λ = λ·media_U(f) + media_L(Y − λf). In attesa i due termini con λ si
cancellano (stessa distribuzione di f), quindi θ̂ è non distorto per *ogni* λ.
La varianza è Var(Y − λf)/n + λ²Var(f)/N_u; derivando in λ e ponendo a zero:
λ* = Cov(Y, f)/((1 + n/N_u)·Var(f)). Se il judge è molto correlato con te, λ* è vicino a
1 e guadagni molto; se è rumore, λ* ≈ 0 e non perdi nulla.

**Esempio.** Etichettati: f = (0.9, 0.1), Y = (1, 1) → rettificatore medio
((1−0.9) + (1−0.1))/2 = 0.5. Non etichettati: f medio = 1.7/6 = 0.283. PPI (λ = 1) =
0.283 + 0.5 = 0.783: il judge sottostima e le etichette lo correggono.

**Limite.** Intervallo normale (asintotico): a p ≤ 1% con 50 etichette non c'è motivo di
credere che copra al 95%. Lo misureremo nella Fase 2.

**Test.** `tests/test_ppi.py`: identico a `ppi_py` fino a 1e-12; λ = 0 = media delle
etichette; λ = 1 = PPI classico; judge perfetto ⇒ rettificatore nullo.

---

## 4. PPI++ cluster-robust (Broska & Howes 2026)

**Intuizione.** Come PPI++, ma la varianza si calcola sommando prima *dentro ogni seed*
(come il CR1 del punto 1). Anche λ si sceglie tenendo conto della correlazione nel seed.

**Derivazione.** Per ogni seed: ε_g = Σ (etichettati) (Y − θ̂) e
Z_g = Σ (ξ − (n/N_u)(1 − ξ))(f − θ̂_f). Allora SE² = (1/n²)·Σ_g (ε_g − λZ_g)² e
λ̂ = Σ ε_g Z_g / Σ Z_g². Con un transcript per seed si torna esattamente al PPI++.

**Assunzione importante.** Dentro ogni seed ogni transcript deve avere la *stessa*
probabilità di essere etichettato, indipendente dai dati: vale per etichette casuali
uniformi, **non** per etichette scelte in base allo score del judge.

**Esempio (simulazione).** 150 seed × 6 transcript, ~15% etichettati, forte effetto seed:
PPI++ i.i.d. copre l'89%, il cluster-robust il 94% (400 repliche; errore MC ≈ 1.1 punti).

**Test.** `tests/test_ppi.py`: seed singoli ≈ PPI++ (entro 1%); λ = 0 = SE CR0 delle
etichette (esatto, contro `errorbars`); λ̂ minimizza la SE; copertura (Monte Carlo, `slow`).

---

## 5. Stratificato con pesi Horvitz–Thompson + limiti esatti

**Intuizione.** Dividi i transcript in fasce di score (1, 2–3, 4–6, 7–10, più "mancante"
per i rifiuti del judge). Leggi di più dove c'è più informazione, ma ricorda quanto
spesso hai pescato in ogni fascia: un transcript pescato con probabilità 1/40 "vale" 40
transcript. Così la stima resta non distorta anche se leggi soprattutto gli score alti.

**Derivazione.** π_i = n_h/N_h. Stima HT: p̂ = (1/N)·Σ_h N_h·x_h/n_h. È non distorta
perché dentro ogni fascia il campione è casuale semplice: E[x_h/n_h] = K_h/N_h.

Limiti: per ogni fascia, quanti positivi K_h ci possono essere al massimo dato che ne ho
visti x_h su n_h? La risposta esatta viene dall'ipergeometrica (estrazione senza
reinserimento): K_U = max{K : P_K(X ≤ x_h) > α}. Poi si sommano i limiti delle fasce, e
α si divide tra le fasce (Bonferroni) perché valgano *tutte insieme*. Una fascia letta
per intero (censimento) non costa α.

**Esempio.** Vedi il punto 7: con 50 etichette lo split di α tra due fasce costa più di
quanto renda la stratificazione.

**Test.** `tests/test_stratified.py` e `tests/test_bounds.py`: formula HT; censimento =
valore esatto; fascia senza etichette ⇒ limite banale + avviso; **copertura esatta a
campione finito verificata per ogni K** (senza Monte Carlo); non distorsione in
simulazione (4000 repliche, la fascia alta pescata 40× più spesso; la media non pesata
è invece distorta di oltre 3×); copertura del limite superiore ≥ 97.5%.

---

## 6. La regola del tre

**Domanda.** Ho letto n transcript e **zero** mostrano il comportamento. Quanto può essere
alto il tasso vero?

**Calcolo.** Se il tasso è p, la probabilità di vedere zero positivi su n è (1 − p)ⁿ.
Il limite superiore al livello α è il p per cui questa probabilità scende ad α:

  (1 − p)ⁿ = α ⇒ p = 1 − α^{1/n}.

Per p piccolo ln(1 − p) ≈ −p, quindi n·(−p) ≈ ln α ⇒ **p ≈ −ln(α)/n**.
Con α = 0.05: −ln 0.05 = 2.996 ≈ **3**, da cui p ≈ **3/n**.

**Numeri (n = 50).**
- unilaterale 95% (α = 0.05): esatto 1 − 0.05^{1/50} = **5.82%**, regola 3/50 = 6.00%;
- estremo di un intervallo bilaterale 95% (α = 0.025): esatto **7.11%**, −ln(0.025)/50 = 7.38%;
- con popolazione finita N = 865 (ipergeometrica, α = 0.025): K_U = 59 → **6.82%**.

**Perché conta qui.** Al 1% con 50 etichette, il 60.5% delle volte vedi zero positivi e
il limite superiore che puoi onestamente riportare è ~7%, non 1%. Il limite superiore
*atteso* (media su 0, 1, 2, … positivi visti) è **8.52%**: è il numero che `judgebound
plan --p 0.01 --sens 0.9 --spec 0.98 --n 865 --seeds 173 --budget 50` restituisce per il
disegno uniforme. Nessuno stimatore può fare molto meglio con solo 50 etichette a caso:
è un limite dell'informazione, non del metodo.

**Test.** `test_rule_of_three_zero_successes` (tests/test_bounds.py),
`test_reference_case_from_the_brief` (tests/test_plan.py, deve stare tra 8% e 9%).

---

## 7. Allocazione di Neyman (e perché per la sicurezza non basta)

**Domanda.** Ho n etichette e due fasce: dove le metto?

**Derivazione.** La varianza della stima stratificata è
V = Σ_h (N_h/N)²·S_h²/n_h, con S_h = √(p_h(1−p_h)). Minimizzo V con il vincolo
Σ n_h = n (moltiplicatore di Lagrange μ):

  ∂/∂n_h [ (N_h/N)² S_h²/n_h + μ·n_h ] = −(N_h/N)² S_h²/n_h² + μ = 0
  ⇒ n_h = (N_h S_h)/(N√μ) ⇒ **n_h ∝ N_h·S_h**.

Intuizione: più etichette dove la fascia è *grande* (N_h) e dove è *incerta* (S_h).

**Calcolo sul caso di riferimento** (p = 1%, Se = 0.90, Sp = 0.98, N = 865):
- fascia judge+: N₊ = round(865·0.0288) = 25, positivi attesi K₊ = 865·0.01·0.9 = 7.785
  → p₊ = 0.311, S₊ = 0.463, N₊S₊ = **11.58**;
- fascia judge−: N₋ = 840, K₋ = 865·0.01·0.1 = 0.865 → p₋ = 0.00103, S₋ = 0.0321,
  N₋S₋ = **26.94**;
- quota judge+ = 11.58/(11.58 + 26.94) = 0.30 → con 50 etichette: **15 in judge+, 35 in
  judge−**.

**La sorpresa (risultato vero del codice).** Limite superiore atteso con 50 etichette:
uniforme **8.52%**, Neyman **12.75%**, min-upper (47/3) **10.96%**. Neyman minimizza la
*varianza*, ma noi riportiamo il *limite superiore*. A prevalenza bassa il limite è
dominato dalla fascia grande (judge−, 97% dei transcript) dove vediamo quasi sempre zero
positivi: lì vale la regola del tre, e conta solo *quante* etichette ci metti. In più lo
split di α tra due fasce (Bonferroni) rende ogni limite più largo. Per scendere sotto il
3%, invece, lo stratificato vince: servono 188–189 etichette contro 216.

Per questo judgebound ha l'allocazione `min-upper`, che minimizza direttamente il limite
superiore atteso (risolta esattamente con programmazione dinamica).

**Test.** `test_neyman_allocation_is_proportional_to_n_times_sigma`,
`test_min_upper_is_the_exact_optimum_on_a_small_case`,
`test_min_upper_beats_neyman_on_expected_upper_bound` (tests/test_sampling.py),
`test_min_upper_stratified_never_worse_than_neyman` (tests/test_plan.py).

---

## Domande di verifica

### Fase 0
1. Perché un PPI++ "normale" sottostima l'incertezza con 5 epoche per ciascuno dei 173
   seed di Petri? Qual è l'unità indipendente?
2. Con p = 1%, Se = 0.90, Sp = 0.98, quante etichette positive ti aspetti in 50 transcript
   scelti a caso? Perché è un problema per Rogan–Gladen?
3. Se leggi soprattutto i transcript con score alto, perché la stima diventa distorta senza
   pesi, e cosa la rende di nuovo non distorta?

### Fase 1
(vedi il riepilogo di fine fase)
