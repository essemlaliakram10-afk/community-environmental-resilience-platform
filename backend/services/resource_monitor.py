from __future__ import annotations


def _risk(resource: str, severity: str, reason: str) -> dict:
    return {
        "resource": resource,
        "status": "At Risk" if severity in {"Medium", "High"} else "Normal",
        "severity": severity,
        "reason": reason,
    }


def evaluate_resource_stress(comparison: dict) -> list[dict]:
    rainfall_percent = float(comparison.get("rainfall_change_percent") or 0.0)
    snowfall_percent = float(comparison.get("snowfall_change_percent") or 0.0)
    current_snowfall = float(comparison.get("current_snowfall") or 0.0)

    risks: list[dict] = []

    if rainfall_percent <= -50:
        risks.append(
            _risk(
                "Water",
                "High",
                "Rainfall is more than 50% below the historical average.",
            )
        )
    elif rainfall_percent <= -30:
        risks.append(
            _risk(
                "Water",
                "Medium",
                "Rainfall is more than 30% below the historical average.",
            )
        )
    else:
        risks.append(_risk("Water", "Low", "Rainfall is close to normal levels."))

    if rainfall_percent <= -45:
        risks.append(
            _risk(
                "Food Production",
                "High",
                "Low rainfall can reduce crop growth and soil moisture.",
            )
        )
    elif rainfall_percent <= -25:
        risks.append(
            _risk(
                "Food Production",
                "Medium",
                "Rainfall is below normal and may affect crop planning.",
            )
        )
    else:
        risks.append(
            _risk("Food Production", "Low", "Rainfall does not indicate food stress.")
        )

    if rainfall_percent <= -40 or snowfall_percent <= -45:
        risks.append(
            _risk(
                "Animal Feed",
                "High",
                "Dry conditions can reduce pasture and feed availability.",
            )
        )
    elif rainfall_percent <= -25 or snowfall_percent <= -30:
        risks.append(
            _risk(
                "Animal Feed",
                "Medium",
                "Reduced moisture can affect grazing areas.",
            )
        )
    else:
        risks.append(_risk("Animal Feed", "Low", "Feed conditions look stable."))

    if rainfall_percent <= -45:
        risks.append(
            _risk(
                "Forest Wood",
                "Medium",
                "Dry conditions increase stress on forest resources.",
            )
        )
    else:
        risks.append(
            _risk("Forest Wood", "Low", "No major forest resource stress detected.")
        )

    if current_snowfall >= 60:
        risks.append(
            _risk(
                "Road Accessibility",
                "High",
                "Very high snowfall can block roads and isolate villages.",
            )
        )
    elif current_snowfall >= 35 or snowfall_percent >= 35:
        risks.append(
            _risk(
                "Road Accessibility",
                "Medium",
                "Snowfall is high enough to require road monitoring.",
            )
        )
    else:
        risks.append(
            _risk("Road Accessibility", "Low", "Snowfall does not indicate road risk.")
        )

    return risks
