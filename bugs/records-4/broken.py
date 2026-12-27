def team_averages(results):
    scores = {}
    for result in results:
        scores.setdefault(result["team"], []).append(result["score"] or 0)
    return {team: sum(values) / len(values) for team, values in scores.items()}
