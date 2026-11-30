# Failure-review prompt

Review one sealed blind submission without modifying it.

Identify its strategy, defects fixed, defect families missed, failing public requirements, runtime/memory behavior, and whether failure is genuine. Flag ambiguity, environment failure, flaky timing, or verifier dependence on undocumented behavior. Compare approaches across attempts and warn when patches converge enough that a stronger model will likely pass.
