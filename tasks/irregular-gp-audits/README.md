# Irregular Gaussian-process audits

## Summary

Repair a linear-time likelihood and leave-one-out audit engine for an irregular Ornstein–Uhlenbeck Gaussian process.

## What the agent sees

A forward Kalman likelihood implementation, a public irregular sample, and exact output and derivative contracts.

## What the agent must get right

Preserve the forward likelihood, add retrospective individual and noncontiguous panel audits, differentiate them, and remain stable from nearly deterministic to fully decorrelated transitions.

## What makes it hard

Every audit includes earlier and later observations, while a panel audit removes several nonadjacent readings at once. Efficient solutions need selected posterior cross-covariances and small downdates without forming the dense covariance. Backward messages and covariance products must also survive nearly deterministic transitions.

## How the answers are produced

The reference builds the tridiagonal posterior precision, obtains its diagonal and selected panel covariances, and applies small leave-panel-out downdates. It evaluates derivatives with symmetric log-parameter perturbations. A dense covariance oracle independently checks small cases; structured message oracles check large inputs.

## Checks run

The verifier covers the sample, patch budget, one-row limits, irregular gaps, extreme rates, nearly noiseless and near-rank panel observations, randomized dense comparisons, 2,000 panel pairs, a 30,000-row coupled stream, and a 60,000-row memory workload.

For v2.1.0, the reference passed 17/17 checks and the no-op baseline passed 1/17 for an overall reward of zero. Five fresh blind repairs passed 16/17, 15/17, 1/17, 16/17 and 15/17. None passed the complete verifier. Four failed the valid near-rank panel case; the remaining failures included a panel calculation error, a large-output memory failure, and an incomplete implementation.

## Running it

```sh
harbor run -p tasks/irregular-gp-audits -e docker -a oracle
harbor run -p tasks/irregular-gp-audits -e docker -a nop
```
