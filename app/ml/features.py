"""Признаки финального набора «Расширенная история ставки» из ml.ipynb."""

import re
from datetime import date
from functools import lru_cache
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[2]
PARSER = ROOT / "rosstat/parser"
THRESHOLD_PP = 0.25
MACRO = [
    "cpi_mom_index__yoy_chained_pct",
    "cpi_services_mom_index__yoy_chained_pct",
    "ppi_industry_mom_index__yoy_chained_pct",
]


class MacroObservation(BaseModel):
    period: date
    available_at: date
    value: float


@lru_cache(maxsize=1)
def macro_tables() -> dict[str, pd.DataFrame]:
    """Доступность каждого годового показателя с учётом всех месяцев его окна."""
    parser_output = PARSER / "output"
    catalog = pd.read_csv(parser_output / "feature_catalog.csv")
    monthly = pd.read_csv(
        parser_output / "features_monthly.csv", index_col="period", parse_dates=["period"]
    )
    calendar = pd.read_csv(
        parser_output.parent.parent
        / "availability-audit/output/rosstat_planned_release_lags_detail.csv",
    )
    frequency_lags = calendar.groupby("period_frequency")["lag_days"].median()
    feature_lags = (
        calendar.assign(feature=calendar["mapped_features"].str.split(", "))
        .explode("feature")
        .groupby(["period_frequency", "feature"])["lag_days"]
        .median()
    )
    reported = pd.read_csv(
        parser_output / "macro_long.csv",
        parse_dates=["period", "release_date"],
    ).set_index(["indicator", "period"])["release_date"]
    tables = {}
    for spec in catalog[catalog.feature.isin(MACRO)].itertuples(index=False):
        lag = ceil(feature_lags.get(("monthly", spec.feature), frequency_lags["monthly"]))
        values = monthly[spec.feature].dropna().sort_index()
        periods = values.index.to_period("M")
        release_dates = reported.xs(spec.sources, level="indicator")
        offsets = range(spec.lookback_periods + 1)
        completed = periods.to_timestamp(how="end").normalize() + pd.Timedelta(days=1)
        availability = [pd.Series(completed, index=values.index)]

        for offset in offsets:
            inputs = periods - offset
            estimated = inputs.to_timestamp(how="end").normalize() + pd.Timedelta(days=lag)
            known = release_dates.reindex(inputs.to_timestamp()).set_axis(values.index)
            availability.append(known.fillna(pd.Series(estimated, index=values.index)))

        tables[spec.feature] = pd.DataFrame(
            {
                "value": values,
                "available_at": pd.concat(availability, axis=1).max(axis=1),
            }
        )
    return tables


def macro_on(meeting_date: date) -> dict[str, MacroObservation]:
    # В день публикации точное время неизвестно, поэтому граница строгая.
    snapshot = {}
    for name, table in macro_tables().items():
        eligible = table.loc[table.available_at < pd.Timestamp(meeting_date)]
        if not eligible.empty:
            latest = eligible.iloc[-1]
            snapshot[name] = MacroObservation(
                period=eligible.index[-1].date(),
                available_at=latest.available_at.date(),
                value=latest.value,
            )
    return snapshot


# Выделяем контекст сигнала, чтобы сообщение о текущем решении не было сигналом на будущее.
clause_start = re.compile(
    r"\b(?:банк\s+россии|совет\s+директоров)\b[^.!?;]{0,135}?"
    r"\b(?:допускает|рассмотрит|рассматривает|не\s+исключает|считает\s+возможным|"
    r"может|готов\w*|будет\s+(?:готов\w*|рассматривать|оценивать))\b"
    r"[^.!?;]{0,115}",
    re.IGNORECASE,
)
directional = {
    "cut": re.compile(
        r"\bснижен\w*(?:\s+\w+){0,3}\s+ставк\w*|\bсниз\w*(?:\s+\w+){0,3}\s+ставк\w*|\bсмягчен\w*\s+денежно[-\u2011\u2013 ]кредитн\w+\s+политик\w*"
    ),
    "hike": re.compile(
        r"\bповышен\w*(?:\s+\w+){0,3}\s+ставк\w*|\bповыс\w*(?:\s+\w+){0,3}\s+ставк\w*|\bужесточен\w*\s+денежно[-\u2011\u2013 ]кредитн\w+\s+политик\w*"
    ),
}
near_meeting = re.compile(r"\b(?:на\s+)?(?:ближайш\w+|следующ\w+|предстоящ\w+)\s+заседани\w*")
sustained_conditions = re.compile(
    r"(?:длительн\w*|продолжительн\w*)[^.!?;]{0,80}(?:жестк\w*|денежно[-\u2011\u2013 ]кредитн\w*)|"
    r"(?:жестк\w*|денежно[-\u2011\u2013 ]кредитн\w*)[^.!?;]{0,80}(?:длительн\w*|продолжительн\w*)"
)


def policy_signals(text: str) -> dict[str, int]:
    normalized = str(text).lower().replace("ё", "е")
    result = {
        f"{direction}_{scope}": 0 for direction in directional for scope in ("signal", "near")
    }
    for match in clause_start.finditer(normalized):
        clause = match.group()
        for direction, pattern in directional.items():
            if pattern.search(clause):
                result[f"{direction}_signal"] = 1
                result[f"{direction}_near"] = max(
                    result[f"{direction}_near"], int(bool(near_meeting.search(clause)))
                )
    result["sustained_conditions"] = int(bool(sustained_conditions.search(normalized)))
    return result


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """На входе заседания по возрастанию даты, включая текущее. Метки не читаются."""
    # Все сдвиги смотрят в прошлое. Решение текущего заседания известно из его релиза.
    rate = df["rate_current"]
    step = rate.diff()
    decision = np.sign(step)
    decision_group = decision.ne(decision.shift()).cumsum()
    features = pd.DataFrame(
        {
            "cut_today": decision.eq(-1).astype(int),
            "hike_today": decision.eq(1).astype(int),
            "step_pp": step.clip(-3, 3),
            "change_3_pp": rate.diff(3).clip(-5, 5),
            "streak": decision.groupby(decision_group).cumcount().add(1).clip(upper=5),
            "days_since_prev": df["date"].diff().dt.days,
        },
        index=df.index,
    )
    guidance = pd.DataFrame(df["text_clean"].map(policy_signals).tolist(), index=df.index)
    # Учитываем текущее изменение, если оно уже объявлено в релизе.
    meeting_number = pd.Series(np.arange(len(df)), index=df.index)
    changed_today = step.ne(0) & step.notna()
    last_change_number = meeting_number.where(changed_today).ffill()
    rate_pause = pd.DataFrame(
        {
            "last_nonzero_direction": decision.where(changed_today).ffill(),
            "meetings_since_rate_change": meeting_number - last_change_number,
        }
    )
    # История только до текущего релиза, включая изменение на известном заседании.
    last_change_date = df["date"].where(step.notna() & step.ne(0)).ffill()
    engineered_rate = rate_pause.assign(
        days_since_rate_change=(df["date"] - last_change_date).dt.days,
        move_over_2_pp=rate.diff(2).clip(-5, 5),
        step_median_3_pp=step.rolling(3, min_periods=1).median(),
        step_abs_mean_5_pp=step.abs().clip(upper=5).rolling(5, min_periods=2).mean(),
    )
    return pd.concat([df[["rate_current"]], features, guidance, engineered_rate], axis=1)


def direction_from_change(change: float) -> int:
    # Как в ноутбуке, обе границы ±0,25 п.п. входят в класс сохранения ставки.
    return 1 if change > THRESHOLD_PP else -1 if change < -THRESHOLD_PP else 0
