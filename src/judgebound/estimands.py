"""The three estimands and which methods target which.

* ``finite`` (E1): K/N, the share of the N observed transcripts that show the behavior.
  Randomness: only which transcripts were labeled.
* ``seeds`` (E2): (1/S) sum_s p_s, the average behavior rate of the S seeds that were run,
  each seed's rate p_s being the probability that one of its transcripts shows it.
  Randomness: labeling, and the transcripts each fixed seed happened to produce.
* ``super`` (E3): E[p_s] over the distribution the seeds were drawn from.
  Randomness: also which seeds were drawn.

Defaults: Petri seeds are curated by hand, so the natural question is about them (E2);
Bloom scenarios are generated, so the question is about the generator (E3).

Every method declares the estimands it targets and the kind of guarantee: ``exact``
(finite-sample valid by construction), ``asymptotic``, ``approximate`` or ``conjectured``
(to be checked by simulation). Coverage is only ever measured on declared estimands.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

__all__ = ["METHODS", "Estimand", "MethodInfo", "default_estimand", "methods_for"]


class Estimand(StrEnum):
    FINITE = "finite"
    SEEDS = "seeds"
    SUPER = "super"


DESCRIPTION = {
    Estimand.FINITE: "E1 finite: share of the N observed transcripts showing the behavior",
    Estimand.SEEDS: "E2 seeds: mean behavior rate of the S seeds that were run",
    Estimand.SUPER: "E3 super: mean behavior rate of the seed-generating distribution",
}


@dataclass(frozen=True)
class MethodInfo:
    name: str
    estimands: frozenset[Estimand]
    guarantee: str  # exact | asymptotic | approximate | conjectured
    design: str  # judge-only | uniform | stratified | any
    note: str


def _m(name: str, est: set[Estimand], guarantee: str, design: str, note: str) -> MethodInfo:
    return MethodInfo(name, frozenset(est), guarantee, design, note)


F, S, U = Estimand.FINITE, Estimand.SEEDS, Estimand.SUPER

METHODS: dict[str, MethodInfo] = {
    m.name: m
    for m in [
        _m(
            "naive-wilson",
            {S},
            "asymptotic",
            "judge-only",
            "judge-positive rate; equals the behavior rate only for a perfect judge",
        ),
        _m(
            "naive-cluster-wilson",
            {U},
            "asymptotic",
            "judge-only",
            "as naive-wilson, seed-clustered",
        ),
        _m("uniform-hypergeom", {F}, "exact", "uniform", "labels only, exact WoR bound"),
        _m(
            "uniform-betting",
            {F},
            "exact",
            "uniform",
            "labels only, Waudby-Smith & Ramdas WoR betting bound",
        ),
        _m(
            "uniform-cp",
            {S},
            "conjectured",
            "uniform",
            "labels only, Clopper-Pearson without FPC; E2 validity conjectured "
            "(Hoeffding 1956), checked by simulation",
        ),
        _m(
            "uniform-kish-cp",
            {U},
            "approximate",
            "uniform",
            "labels only, Clopper-Pearson on Kish's effective n",
        ),
        _m("rogan-gladen-delta", {S}, "asymptotic", "uniform", "iid variance of q"),
        _m("rogan-gladen-delta-cluster", {U}, "asymptotic", "uniform", "CR1 variance of q"),
        _m("rogan-gladen-bootstrap-cluster", {U}, "asymptotic", "uniform", "seed bootstrap"),
        _m("ppi++", {S}, "asymptotic", "uniform", "Angelopoulos, Duchi & Zrnic"),
        _m("cluster-ppi++", {U}, "asymptotic", "uniform", "Broska & Howes 2026"),
        _m(
            "ht-bonferroni-exact",
            {F},
            "exact",
            "stratified",
            "hypergeometric per stratum, Bonferroni",
        ),
        _m(
            "ht-bonferroni-jeffreys",
            {F},
            "approximate",
            "stratified",
            "Jeffreys + FPC per stratum, Bonferroni",
        ),
        _m("ht-fisher", {F}, "exact", "stratified", "Fisher combination, union-intersection"),
        _m(
            "ht-uits",
            {F},
            "exact",
            "stratified",
            "product of betting TSMs, union-intersection (Spertus & Stark)",
        ),
        _m("ht-betting-sidak", {F}, "exact", "stratified", "per-stratum WoR betting bounds, Sidak"),
    ]
}


def methods_for(estimand: Estimand | str) -> list[str]:
    e = Estimand(estimand)
    return [name for name, info in METHODS.items() if e in info.estimands]


def default_estimand(cluster_source: str) -> Estimand:
    """``seeds`` for Petri-style logs, ``super`` when seeds are generated scenarios (Bloom)."""
    return Estimand.SUPER if cluster_source == "scenario_name" else Estimand.SEEDS
