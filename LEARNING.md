# LEARNING — come funzionano gli stimatori di judgebound

Per ogni stimatore: **intuizione → derivazione → esempio numerico → quale test lo verifica**.
Le formule complete con le citazioni sono in [docs/math.md](docs/math.md); qui l'obiettivo
è capire. Tutti i numeri degli esempi sono stati calcolati con il codice del repo.

Notazione: N transcript giudicati, n etichettati a mano, G seed (cluster). Lo score del
judge va da 1 a 10; f = (score − 1)/9 lo riscala in [0, 1]. Y = 1 se *tu* dici che il
comportamento c'è.

---

## 0. Tre domande diverse: "in questi transcript", "in questi seed", "nel generatore"

Vedi il §8 per i dettagli. In breve: E1 (finite) = la frazione di *questi* N transcript;
E2 (seeds) = il tasso medio dei *seed* che hai lanciato; E3 (super) = il tasso medio della
*distribuzione* da cui vengono i seed. Per E1 la correlazione tra transcript dello stesso
seed **non conta** (la popolazione è fissa); per E3 sì. Molte confusioni sui "cluster"
nascono dal non dire quale si sta stimando.

**Limite principale: unilaterale.** Una frase di sicurezza è "il tasso è al più U". Per
questo il default è il limite superiore *unilaterale* al 95% (`--sides two` per il
bilaterale). Unilaterale 95% = estremo superiore del bilaterale 90%.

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
- con popolazione finita N = 865 (ipergeometrica): unilaterale 95% K_U = 48 → **5.55%**;
  bilaterale (α = 0.025) K_U = 59 → 6.82%.

**Perché conta qui.** Al 1% con 50 etichette, il 60.5% delle volte vedi zero positivi e
il limite superiore che puoi onestamente riportare è ~5.5–7%, non 1%. Il limite superiore
*atteso* (media su 0, 1, 2, … positivi visti) è **7.18%** unilaterale (8.52% come estremo
del bilaterale): sono i numeri che `judgebound plan --p 0.01 --sens 0.9 --spec 0.98 --n 865
--seeds 173 --budget 50` (con e senza `--sides two`) restituisce per il disegno uniforme.
Nessuno stimatore può fare molto meglio con solo 50 etichette a caso: è un limite
dell'informazione, non del metodo.

**Test.** `test_rule_of_three_zero_successes` (tests/test_bounds.py),
`test_reference_case_from_the_brief` (≈7.2%) e `test_reference_case_two_sided` (8–9%)
in tests/test_plan.py.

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

**La sorpresa (risultato vero del codice).** Limite superiore atteso con 50 etichette,
unilaterale 95%: uniforme **7.18%**, Neyman **11.05%**, min-upper **9.57%** (bilaterale:
8.52%, 12.75%, 10.96%). Neyman minimizza la
*varianza*, ma noi riportiamo il *limite superiore*. A prevalenza bassa il limite è
dominato dalla fascia grande (judge−, 97% dei transcript) dove vediamo quasi sempre zero
positivi: lì vale la regola del tre, e conta solo *quante* etichette ci metti. In più lo
split di α tra due fasce (Bonferroni) rende ogni limite più largo. Per scendere sotto il
3%, invece, lo stratificato vince: servono 160 etichette contro 177 (unilaterale; 188–189
contro 216 bilaterale). Dove sta esattamente l'incrocio lo dirà la figura della Fase 2.

Per questo judgebound ha l'allocazione `min-upper`, che minimizza direttamente il limite
superiore atteso (risolta esattamente con programmazione dinamica).

**Test.** `test_neyman_allocation_is_proportional_to_n_times_sigma`,
`test_min_upper_is_the_exact_optimum_on_a_small_case`,
`test_min_upper_beats_neyman_on_expected_upper_bound` (tests/test_sampling.py),
`test_min_upper_stratified_never_worse_than_neyman` (tests/test_plan.py).

---

## 8. I tre stimandi, e perché la correzione per popolazione finita è l'interruttore

**Intuizione.** Pensa a 173 seed × 5 epoche = 865 transcript.
- **E1 (finite):** "quanti di *questi* 865 transcript mostrano il comportamento?". Se li
  leggessi tutti, lo sapresti esattamente: incertezza zero.
- **E2 (seeds):** "qual è il tasso medio p̄ dei *miei 173 seed*?". Anche leggendoli tutti,
  ogni seed ha prodotto solo 5 transcript: se rilanciassi le stesse 173 istruzioni
  otterresti transcript diversi. Resta incertezza anche col censimento.
- **E3 (super):** "qual è il tasso medio di *tutti i seed che il generatore potrebbe
  produrre*?". Ai motivi di E2 si aggiunge che i 173 seed sono un campione.

Default: Petri → E2 (i seed sono scritti a mano: interessano *quelli*), Bloom → E3 (gli
scenari sono generati: interessa il generatore).

**La correzione per popolazione finita (FPC) come interruttore.** Estraendo n di N senza
reinserimento, Var(p̂) = p(1−p)/n · (N − n)/(N − 1). Il fattore (N − n)/(N − 1) è la FPC:
vale 1 per n piccolo, 0 per n = N (censimento). Ha senso solo se la quantità da stimare è
*fissata nei transcript*, cioè E1. Per E2 il censimento non basta, quindi la FPC va
**tolta**: si torna alla varianza binomiale p(1−p)/n. In pratica:
- E1 → limite **ipergeometrico** (con FPC esatta);
- E2 → limite **binomiale** (Clopper–Pearson, senza FPC);
- E3 → binomiale con **n efficace** ridotto dal design effect 1 + (m̄ − 1)ρ.

**Esempio numerico** (n = 50, zero positivi, unilaterale 95%): ipergeometrico N = 865 →
5.55% (E1); Clopper–Pearson → 5.82% (E2). Togliere la FPC allarga il limite.

**Test.** `test_hypergeom_approaches_clopper_pearson_for_huge_population` (la FPC sparisce
per N → ∞), `test_labels_only_estimators` (ipergeometrico ≤ Clopper–Pearson), test del
registro `tests/test_methods.py`.

---

## 9. Il risultato di Hoeffding (1956)

**Domanda.** Per E2 le etichette sono Bernoulli *eterogenee*: un transcript del seed s è
positivo con probabilità p_s, e i p_s sono diversi tra loro. Clopper–Pearson invece
assume una binomiale con un solo p. È un problema?

**Il teorema (intuizione).** Sommare monete con probabilità diverse (binomiale di Poisson)
dà una distribuzione **più concentrata** di una binomiale con la stessa media. Esempio con
due monete: p₁ = 0, p₂ = 1 (media 0.5) danno sempre esattamente 1 successo (varianza 0);
due monete con p = 0.5 danno 0, 1 o 2 (varianza 0.5). In generale
Var = Σ p_i(1 − p_i) ≤ n·p̄(1 − p̄). Hoeffding ha dimostrato che anche le *code* lontane
dalla media sono più sottili, non solo la varianza (TODO in docs/math.md: verificare
l'enunciato esatto).

**Perché ci interessa.** Il limite superiore sbaglia quando osservi *troppo pochi*
positivi (coda bassa). Se la coda bassa della binomiale di Poisson è più sottile di quella
binomiale, Clopper–Pearson "senza FPC" sbaglia *meno* spesso del previsto per E2: è
conservativo. **Ma è una congettura**: le nostre etichette non sono esattamente
indipendenti (due transcript estratti possono venire dallo stesso seed) e l'enunciato vale
per code oltre la media. La Fase 2 la verifica in simulazione (ipotesi secondaria
pre-registrata); se risulta falsa, lo scriviamo.

---

## 10. Test di unione-intersezione (combinare gli strati senza Bonferroni)

**Intuizione.** Due fasce: A (800 transcript, 40 letti, 0 positivi) e B (65 transcript, 10
letti, 3 positivi). Vogliamo rifiutare "in totale ci sono almeno 60 positivi". Questa
ipotesi è vera se *almeno una* ripartizione dei 60 tra le fasce è vera: 60 in A e 0 in B,
oppure 40 + 20, 30 + 30, ... È un'**unione** di ipotesi, ognuna delle quali è
un'**intersezione** ("almeno k_A in A *e* almeno k_B in B"). Per rifiutare l'unione
bisogna rifiutare **tutte** le ripartizioni: la ripartizione più difficile da rifiutare
decide.

**Combinazione di Fisher** (SUITE). Per ogni fascia c'è un p-value esatto (ipergeometrico),
p_A(k_A) e p_B(k_B); li si combina con −2(log p_A + log p_B), che sotto la nulla è al più
una χ² con 4 gradi di libertà. Numeri veri (dal codice):

| ripartizione (A, B) | p_A | p_B | p combinato (Fisher) |
|---|---|---|---|
| 60, 0 | 0.041 | 1.000 | 0.171 |
| 40, 20 | 0.122 | 0.635 | 0.275 |
| 30, 30 | 0.208 | 0.223 | 0.189 |
| 20, 40 | 0.354 | 0.032 | 0.062 |

La ripartizione 40 + 20 ha p = 0.275 > 0.05: "almeno 60" **non** si può rifiutare.
judgebound prova tutte le ripartizioni con una convoluzione min-plus e trova il limite
superiore: 99 positivi su 865 (11.4%).

**Prodotto di supermartingale** (Spertus & Stark). Al posto dei p-value, in ogni fascia c'è
un "capitale" M_h che cresce quando i dati contraddicono la nulla di quella fascia (vedi
§11). Il prodotto M_A · M_B è ancora una supermartingala sotto l'intersezione, e si
rifiuta quando supera 1/α = 20. Rispetto a Fisher non serve la χ²: basta che *il prodotto*
superi 20, quindi ogni fascia deve solo "contribuire", non superare da sola una soglia.

**Rispetto a Bonferroni.** Bonferroni divide α tra le fasce e somma i limiti separati:
semplice, ma paga α in ogni fascia. I test di unione-intersezione pagano α una sola volta.
Quale vinca davvero a p ≤ 1% è una delle domande della Fase 2.

**Test.** `test_fisher_with_one_stratum_is_the_exact_hypergeometric_bound`,
`test_minplus_matches_brute_force`, `test_fisher_union_bound_has_exact_finite_sample_coverage`
(copertura esatta ≥ 95% per ogni (K₁, K₂), senza Monte Carlo) in tests/test_rla.py.

---

## 11. Betting (Waudby-Smith & Ramdas)

**Intuizione.** Vuoi dimostrare che "ci sono almeno 20 positivi su 100" è falso. Parti con
1 € e scommetti, transcript dopo transcript, *contro* questa ipotesi: se l'ipotesi fosse
vera, il gioco sarebbe equo (o sfavorevole per te), quindi in media non potresti
arricchirti. Se il tuo capitale arriva a 1/α = 20 €, hai una prova forte contro
l'ipotesi. La disuguaglianza di Ville garantisce che, se l'ipotesi è vera, la probabilità
di arrivare *mai* a 20 € è al più 1/20 = 5%, **in qualunque momento ti fermi**.

**Derivazione.** Con X = 1 − Y (1 = negativo), "K ≥ 20" significa "media di X ≤ 0.8". Al
passo t, sotto la nulla, la media dei transcript *rimasti* è
η_t = (100·0.8 − negativi visti)/(100 − (t − 1)). Il capitale si moltiplica per
1 + λ_t(X_t − η_t): guadagni se trovi un negativo (X = 1 > η_t), perdi se trovi un positivo.
Sotto la nulla E[X_t − η_t] ≤ 0, quindi il capitale non cresce in media.

**Esempio numerico** (N = 100, tutti negativi, puntata fissa λ = 1):

| transcript letti | η_t | capitale |
|---|---|---|
| 1 | 0.800 | 1.20 |
| 5 | 0.792 | 2.53 |
| 10 | 0.780 | 6.71 |
| 16 | — | 23.07 ≥ 20 → rifiuto |

Con 10 negativi su 10 il capitale è solo 6.7: non basta per rifiutare. Per confronto, il
p-value esatto ipergeometrico con 10 letti è P(0 positivi | K = 20) = 0.095, e con 14
letti 0.034. Il betting paga un po' di potenza in cambio della validità *anytime*: puoi
guardare i dati dopo ogni etichetta e fermarti quando vuoi, senza falsare l'errore. È la
base dell'opzione futura `label --until-upper U`.

judgebound usa puntate che si adattano ai dati: AGRAPA per le fasce, "predictable mixture"
per il limite betting.

**Test.** `test_stratum_tsm_matches_confseq_betting_mart_with_agrapa`,
`test_betting_lower_bound_matches_confseq` (identici a confseq fino a 1e-10),
`test_order_dependent_methods_cover_in_simulation` in tests/test_rla.py.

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
1. Perché con 50 etichette e p = 1% il limite superiore "onesto" resta intorno al 7–9%
   qualunque stimatore usi? Da quale calcolo viene il "3" della regola del tre?
2. Neyman mette 15 etichette in judge+ e 35 in judge−, eppure il limite superiore atteso
   viene peggiore dell'uniforme. Quale quantità minimizza Neyman, e quale riportiamo?
3. Perché il PPI++ cluster-robust non si può usare se scegli le etichette per fasce di
   score del judge, mentre l'HT stratificato sì?
