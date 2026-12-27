def team_averages(results):
    scores = {}
    for result in results:
        values = scores.setdefault(result["team"], [])
        if result["score"] is not None:
            values.append(result["score"])
    return {team: sum(values) / len(values) if values else None for team, values in scores.items()}
