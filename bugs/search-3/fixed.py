def leaderboard(players):
    ordered = sorted(players, key=lambda p: (-p["score"], p["name"]))
    return [p["name"] for p in ordered]
