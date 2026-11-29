# Repair irregular Gaussian-process audits

Repair `/app/gp_audit.py` and create `/app/output/sample.json` for `/app/sample.json`. Run `python3 /app/gp_audit.py INPUT.json OUTPUT.json` using Python 3.12 and the standard library.

The latent signal is a stationary zero-mean Ornstein–Uhlenbeck Gaussian process:

`Cov(X(s),X(t)) = signal_variance * exp(-rate*abs(s-t))`.

Rows are ordered by strictly increasing integer `tick`. Row `i` observes `y[i] = X(tick[i]) + noise`, where noise variance is `noise_scale * sd[i]^2`. All noises are independent. Parameters satisfy `rate` in `[1e-18,1000]`, `signal_variance` in `[1e-6,1e6]`, and `noise_scale` in `[1e-8,1e4]`. Ticks lie in `[-10^18,10^18]`, `sd` in `[1e-6,1000]`, and `y` is finite. There are 1 to 160,000 rows.

Write an object with:

- `log_likelihood`: the exact joint Gaussian log density, including normalization.
- `gradient`: derivatives of that likelihood with respect to `log_rate`, `log_signal_variance`, and `log_noise_scale`.
- `audits`: one row per observation. Audit `i` is the conditional distribution of its noisy observation given every observation outside its exclusion group. Normally the group is just row `i`. A row may have a nonempty string `panel`; each panel occurs on two to four rows, and every audit of a panel member excludes all members of that panel. Return `row`, `mean`, `variance`, `mean_gradient`, and `log_variance_gradient`. Gradient objects use the same three log-parameter keys. The audit variance includes row `i`'s measurement noise.

Use finite JSON numbers. Mean, variance and likelihood tolerance is `3e-9 + 3e-9*abs(expected)`; gradient tolerance is `2e-6 + 3e-6*abs(expected)`. Extreme products `rate*(tick[i]-tick[i-1])` can be near `1e-18` or above 700. Avoid cancellation in process variance and do not form the dense covariance matrix.

There are at most 60,000 rows and 4,000 panel members. Panel noise may be nearly zero even when several panel readings are almost perfectly correlated. Each input has a 20-second, 256 MiB worker limit. Edit only `gp_audit.py`, within 340 added plus removed lines relative to `/tests/original.py.txt`.
