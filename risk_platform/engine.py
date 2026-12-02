"""Portfolio analysis orchestration: losses, forecasts, attribution and limits."""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import re

import numpy as np
import pandas as pd

from .backtesting import chronological_research, rolling_backtest, summarise_backtest
from .data import _read_csv, validate_prices, validate_weights
from .models import forecast_all, tail_weights


@dataclass(frozen=True)
class Limits:
    var: float = .03
    es: float = .04
    stress_loss: float = .15
    gross_exposure: float = 2.0
    position: float = .60


def default_scenarios(weights):
    assets = list(weights.index)
    largest = weights.abs().idxmax()
    scenarios = {
        "All assets fall 10%": {a: -.10 for a in assets},
        "All assets rise 10%": {a: .10 for a in assets},
        "Largest position: adverse 25% move": {
            a: (-.25 * np.sign(weights[a]) if a == largest else 0.) for a in assets},
    }
    if set(assets) == {"EQUITY_US", "EQUITY_UK", "BONDS", "GOLD"}:
        scenarios["Hypothetical equity sell-off"] = {
            "EQUITY_US": -.20, "EQUITY_UK": -.22, "BONDS": .04, "GOLD": .08}
    return scenarios


def read_scenarios(text, assets):
    frame = _read_csv(text)
    if set(frame.columns) != {"scenario", "asset", "shock"} or frame.empty:
        raise ValueError("Scenarios CSV needs scenario, asset and shock columns.")
    if frame[["scenario", "asset"]].isna().any().any():
        raise ValueError("Scenario and asset names cannot be missing.")
    if frame.duplicated(["scenario", "asset"]).any():
        raise ValueError("Each asset must occur once in each scenario.")
    return validate_scenarios({str(name): group.set_index("asset").shock.to_dict()
                               for name, group in frame.groupby("scenario", sort=False)}, assets)


def validate_scenarios(scenarios, assets):
    if not isinstance(scenarios, dict) or not 1 <= len(scenarios) <= 100:
        raise ValueError("Supply between one and 100 scenarios.")
    validated = {}
    for name, shocks in scenarios.items():
        if not isinstance(name, str) or not name.strip() or len(name) > 160:
            raise ValueError("Each scenario needs a short non-empty name.")
        if not isinstance(shocks, dict) or set(shocks) != set(assets):
            raise ValueError(f"Scenario '{name}' must specify every asset exactly once.")
        try:
            values = {asset: float(shocks[asset]) for asset in assets}
        except (ValueError, TypeError) as exc:
            raise ValueError("Scenario shocks must be numeric return fractions.") from exc
        if any(not np.isfinite(v) or v < -1 or v > 10 for v in values.values()):
            raise ValueError("Scenario shocks must be finite, from -1 to +10.")
        validated[name] = values
    return validated


def scenario_analysis(scenarios, weights, nav):
    rows, detail = [], []
    for name, shocks in validate_scenarios(scenarios, weights.index).items():
        loss = 0.
        for asset, weight in weights.items():
            contribution = -float(weight) * shocks[asset]
            loss += contribution
            detail.append(dict(scenario=name, asset=asset, shock=shocks[asset],
                               loss_contribution=contribution, loss_amount=contribution * nav))
        rows.append(dict(scenario=name, loss=loss, loss_amount=loss * nav,
                         horizon="Instantaneous hypothetical shock"))
    return rows, detail


def analyse(prices, weights, *, nav=1_000_000., currency="GBP", confidence=.99,
            window=252, decay=.94, limits=None, scenarios=None,
            source="User-supplied prices; provenance not verified"):
    prices = validate_prices(prices)
    weights = validate_weights(weights, prices.columns)
    if not isinstance(window, int) or isinstance(window, bool) or not 20 <= window <= 2520:
        raise ValueError("Lookback must be an integer from 20 to 2,520 observations.")
    if not np.isfinite(nav) or not 0 < nav <= 1e15:
        raise ValueError("Portfolio NAV must be positive, finite and no greater than 1e15.")
    if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("Use a three-letter uppercase base currency, for example GBP.")
    if not np.isfinite(confidence) or not .90 <= confidence <= .999:
        raise ValueError("Confidence must be from 0.90 to 0.999.")
    if not np.isfinite(decay) or not 0 < decay < 1:
        raise ValueError("EWMA decay must lie strictly between zero and one.")
    limits = limits or Limits()
    if any(not np.isfinite(v) or v <= 0 for v in asdict(limits).values()):
        raise ValueError("Every risk limit must be finite and positive.")
    returns = prices.pct_change(fill_method=None).iloc[1:]
    if not np.isfinite(returns.to_numpy()).all():
        raise ValueError("Prices imply non-finite returns; check magnitudes.")
    losses = -(returns @ weights)
    losses.name = "loss"
    research = chronological_research(losses, window, confidence, decay)
    backtest = rolling_backtest(losses, window, confidence, decay)
    summaries = summarise_backtest(backtest, confidence)
    latest_losses = losses.iloc[-window:]
    latest = forecast_all(latest_losses.to_numpy(), confidence, decay)
    current_models = [dict(model=name, var=f.var, es=f.es,
                           var_amount=f.var * nav, es_amount=f.es * nav)
                      for name, f in latest.items()]

    sample = returns.iloc[-window:]
    covariance = sample.cov().to_numpy()
    w = weights.to_numpy()
    portfolio_sigma = np.sqrt(max(0., float(w @ covariance @ w)))
    vol_contributions = (w * (covariance @ w) / portfolio_sigma
                         if portfolio_sigma > 1e-15 else np.zeros(len(w)))
    # Same empirical tail weights for portfolio ES and asset attribution.
    tail = tail_weights(latest_losses.to_numpy(), confidence)
    es_contributions = tail @ (-sample.to_numpy() * w)
    contributions = [dict(asset=str(asset), weight=float(weights[asset]),
                          annual_vol_contribution=float(vol_contributions[i] * np.sqrt(252)),
                          es_contribution=float(es_contributions[i]),
                          es_amount=float(es_contributions[i] * nav))
                     for i, asset in enumerate(weights.index)]

    scenarios = scenarios if scenarios is not None else default_scenarios(weights)
    stresses, stress_detail = scenario_analysis(scenarios, weights, nav)
    # Historical five-observation replay, holding asset units constant over it.
    # Unlike compounding daily portfolio returns, this respects static positions.
    cumulative = prices / prices.shift(5) - 1
    five_day_losses = -(cumulative.iloc[5:] @ weights)
    end_date = five_day_losses.idxmax()
    worst_index = prices.index.get_loc(end_date)
    replay = dict(
        scenario="Worst five-observation replay in supplied history",
        loss=float(five_day_losses.loc[end_date]),
        loss_amount=float(five_day_losses.loc[end_date] * nav),
        start=prices.index[worst_index - 5].date().isoformat(),
        end=end_date.date().isoformat(), horizon="Five return observations; fixed units",
    )
    gross, net = float(weights.abs().sum()), float(weights.sum())
    checks = []
    def add_check(name, value, limit, unit="fraction_nav"):
        checks.append(dict(check=name, value=float(value), limit=float(limit), unit=unit,
                           status="BREACH" if value > limit else "Within limit"))
    for name, f in latest.items():
        add_check(f"{name}: one-day VaR", f.var, limits.var)
        add_check(f"{name}: one-day ES", f.es, limits.es)
    add_check("Largest hypothetical stress loss", max(s["loss"] for s in stresses), limits.stress_loss)
    add_check("Worst five-observation replay loss", replay["loss"], limits.stress_loss)
    add_check("Gross exposure", gross, limits.gross_exposure, "multiple_nav")
    add_check("Largest absolute position", float(weights.abs().max()), limits.position)

    warnings = [
        "One-day hypothetical P&L uses fixed weights and constant NAV; this is not strategy performance.",
        "All prices must be daily adjusted prices in the same base currency. No FX conversion or calendar verification is performed.",
        "Cash/financing is the residual 1 minus net exposure, earning zero. Costs, borrowing, margin, liquidity and option convexity are excluded.",
        "Risk limits are editable learning examples, not recommended limits or regulatory thresholds.",
        "Coverage tests examine VaR only. Expected Shortfall is not statistically backtested in this version.",
        "Not rejected is not proof of model accuracy. Coverage tests assume independent breaches; sparse transition tests have low power.",
        "Empirical quantiles are discrete; strict exceedances need not match the nominal tail probability exactly in finite samples.",
        "Historical five-observation replays and instantaneous hypothetical shocks have different horizons; neither is a probability forecast.",
    ]
    tail_mass = window * (1 - confidence)
    if tail_mass < 10:
        warnings.insert(0, f"Only {tail_mass:.2f} observations of empirical tail mass per lookback: tail estimates are unstable.")
    if len(losses) - window < 250:
        warnings.insert(0, "Fewer than 250 out-of-sample observations: backtest evidence is limited.")
    if (len(losses) - window) * (1 - confidence) < 20:
        warnings.append("Fewer than 20 expected breaches: coverage and clustering evidence is limited.")
    if "SIMULATED" in source:
        warnings.insert(0, "SIMULATED DATA: all example results are fictional; dates do not represent actual market events.")
    if np.median(np.diff(prices.index.values).astype("timedelta64[D]").astype(int)) > 3:
        raise ValueError("Price spacing does not look daily. Supply daily observations.")
    if portfolio_sigma <= 1e-15:
        warnings.append("Zero portfolio volatility: breach tests are degenerate and cannot establish model accuracy.")

    report = dict(
        metadata=dict(version="0.1.0", generated_utc=datetime.now(timezone.utc).isoformat(),
                      source=source, currency=currency, nav=float(nav), confidence=float(confidence),
                      window=window, decay=float(decay), horizon="One observation (daily input required)",
                      data_start=prices.index[0].date().isoformat(),
                      as_of=prices.index[-1].date().isoformat(), observations=len(returns),
                      backtest_observations=len(losses) - window, tail_mass=tail_mass,
                      gross_exposure=gross, net_exposure=net, cash_weight=1 - net,
                      annualised_volatility=float(portfolio_sigma * np.sqrt(252)), limits=asdict(limits)),
        current_models=current_models, validation=summaries, research=research,
        contributions=contributions,
        scenarios=stresses, scenario_detail=stress_detail, historical_replay=replay,
        limit_checks=checks, warnings=warnings, backtest=backtest.to_dict(orient="records"),
        correlation=sample.corr().replace([np.inf, -np.inf], np.nan).fillna(0).to_dict(),
    )
    return report
