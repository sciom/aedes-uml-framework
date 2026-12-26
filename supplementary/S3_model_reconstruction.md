# Supplementary Material S3: Reconstruction of a Published Matrix Model

## Scope

This document supports Section 6 of the manuscript. It reconstructs the *Aedes vexans* model of Lončarić and Hackenberger (2013) in UML, lists what the publication states explicitly, lists the questions that it leaves open, and compares the model with the reference diagrams of the framework.

The reconstruction was made from the published text, equations, tables, and figures. It was not blinded: B.K. Hackenberger co-authored both the original model and the manuscript. The original code was not used. "Open" means that the publication does not settle the question; it does not mean that the original implementation was wrong or undecided.

**Source:** Lončarić, Ž., Hackenberger, B.K., 2013. Stage and age structured *Aedes vexans* and *Culex pipiens* (Diptera: Culicidae) climate-dependent matrix population model. Theoretical Population Biology 83, 82–94. doi:10.1016/j.tpb.2012.08.002

## Reconstructed diagrams

![Class diagram of the *Ae. vexans* model. Q numbers refer to the open questions below; Q5 concerns process order and is not shown. Source: `plantuml/reconstruction/Loncaric2013_ClassDiagram.puml`.](../plantuml/reconstruction/Loncaric2013_ClassDiagram.pdf){width=100%}

![State machine diagram of the *Ae. vexans* model. Source: `plantuml/reconstruction/Loncaric2013_StateMachine.puml`.](../plantuml/reconstruction/Loncaric2013_StateMachine.pdf){height=60%}

## What the publication states explicitly

| Element | Statement | Location |
|:-----------|:---------------------------------|:-------|
| Time step | Discrete time, projection interval of one day, 2008–2010 (1096 daily matrices) | Sections 2, 2.3 |
| Population | Only females are modeled | Section 2 |
| Stages | Egg, larva, pupa, one nulliparous stage, and five gonotrophic cycles | Section 2.3, Fig. 2 |
| Age in stage | 20, 26, 5, 8, and 5 × 8 day classes; 99 × 99 matrix | Section 2.3, Figs. 2, 5 |
| Instars | Larval stages are not separated into instars | Section 2.3 |
| Stage duration | Function of mean daily temperature, fitted to *Cx. pipiens* data and used for both species | Sections 2.4.1, 2.5, Table 1 |
| Transitions | Logistic function of time spent in the stage; the inflection point is the stage duration | Eq. 1, Fig. 3 |
| Density dependence | Leslie factor based on the number of larvae | Eqs. 2, 9 |
| Carrying capacity | For *Ae. vexans*, rises exponentially with the water level of the Danube; flooding starts above 200 cm | Eqs. 7, 8, Fig. 4 |
| Older eggs | Eggs from previous seasons are added as a quadratic function of water level | Eq. 10 |
| Fecundity | Varies with day of year and gonotrophic cycle; eggs are laid at 8-day intervals | Eqs. 3, 4 |
| Diapause | Mean temperature below 8 °C or photoperiod below 12 h: eggs remain in their day class and all other stages die | Section 2.5.2 |
| Validation | Comparison with 7-day human bait collections, all species pooled | Section 2.8, Fig. 10 |

## Questions left open

| No. | Question | What the publication says | UML element that raises it | Status |
|:--|:----------------|:----------------------|:----------------|:-------|
| Q1 | What is the daily mortality of each stage outside diapause? | Transition probabilities are given (Eq. 1); no survival or mortality rate is given | Mortality transition of each state | Implicit |
| Q2 | What happens to individuals that have not moved on after the last day class? | Not stated. From Table 1 and Eq. 1, about 7% of larvae at 15 °C and 12% at 10 °C have not pupated by the end of day 26 | State without an outgoing transition | Implicit |
| Q3 | Which stages does the density factor act on? | "Set only for larvae" (Section 2.5.1), but the factor multiplies the whole population vector in Eq. 12 | Class that owns the operation | Ambiguous |
| Q4 | Is the pool of older eggs limited by the eggs laid earlier? | The number depends only on water level (Eq. 10), so the pool cannot be depleted | Missing association between oviposition and older eggs | Inferrable |
| Q5 | In what order are older eggs, density dependence, and projection applied within a day? | Older eggs are summed with one-day-old eggs; the order relative to the density factor is not stated | Order of activities | Implicit |
| Q6 | Does fecundity count all eggs or only female eggs? | Only females are modeled; fecundity is the average number of eggs laid; no sex ratio is given | `Sex` attribute | Implicit |
| Q7 | Does rainfall affect *Ae. vexans*? | Fecundity changes are the "same" as in *Cx. pipiens*, where fecundity depends on rain (Eq. 6), but rain is absent from Eq. 12 | Association between rainfall and oviposition | Ambiguous |

*Calculation for Q2:* with the larval parameters of Table 1 (*b* = 9.872, *c* = 11.932, *d* = 26.251, *e* = 20.533), stage duration is 25.6 days at 15 °C. Eq. 1 gives the daily transition probability *P(k)* for each day class *k*. The proportion that has not moved by the end of day 26 at constant temperature is the product of 1 − *P(k)* over *k* = 1–26, which is 0.07. At 10 °C the stage duration is 26.2 days and the proportion is 0.12. Mortality is ignored.

## Differences from the reference diagrams

The diagrams in Section 4 of the manuscript are a general template. They are not a reconstruction of this model.

| Element | Lončarić and Hackenberger (2013), *Ae. vexans* | Reference diagrams |
|:-----------|:------------------------|:------------------------|
| Trigger for development | Time in stage relative to a temperature-dependent duration | Accumulated degree-days |
| Larval instars | None | Four |
| Sexes | Females only | Females and males |
| Adult structure | Nulliparous stage and five gonotrophic cycles | Teneral, host-seeking, bloodfed, and gravid states |
| Water | River water level | Precipitation and breeding-site volume |
| Density dependence | Larvae | Attributes available to all aquatic stages; used for larvae |
| Diapause | Temperature or photoperiod below threshold | Same rule |
| Older eggs | Separate inflow from previous seasons | Not represented |
| Control measures | Not represented | Three classes |
