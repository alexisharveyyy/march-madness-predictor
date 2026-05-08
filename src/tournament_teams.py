"""2026 NCAA Tournament field - all 68 teams with seeds and regions."""

# Maps team name (as it appears in Sports Reference) to (seed, region)
TOURNAMENT_FIELD = {
    # East Region
    "Duke": (1, "East"),
    "Connecticut": (2, "East"),
    "Michigan State": (3, "East"),
    "Kansas": (4, "East"),
    "St. John's (NY)": (5, "East"),
    "Louisville": (6, "East"),
    "UCLA": (7, "East"),
    "Ohio State": (8, "East"),
    "Texas Christian": (9, "East"),
    "UCF": (10, "East"),
    "South Florida": (11, "East"),
    "Northern Iowa": (12, "East"),
    "California Baptist": (13, "East"),
    "North Dakota State": (14, "East"),
    "Furman": (15, "East"),
    "Siena": (16, "East"),

    # South Region
    "Florida": (1, "South"),
    "Houston": (2, "South"),
    "Illinois": (3, "South"),
    "Nebraska": (4, "South"),
    "Vanderbilt": (5, "South"),
    "North Carolina": (6, "South"),
    "Saint Mary's": (7, "South"),
    "Clemson": (8, "South"),
    "Iowa": (9, "South"),
    "Texas A&M": (10, "South"),
    "Virginia Commonwealth": (11, "South"),
    "McNeese": (12, "South"),
    "Troy": (13, "South"),
    "Pennsylvania": (14, "South"),
    "Idaho": (15, "South"),
    "Prairie View A&M": (16, "South"),
    "Lehigh": (16, "South"),

    # West Region
    "Arizona": (1, "West"),
    "Purdue": (2, "West"),
    "Gonzaga": (3, "West"),
    "Arkansas": (4, "West"),
    "Wisconsin": (5, "West"),
    "Brigham Young": (6, "West"),
    "Miami (FL)": (7, "West"),
    "Villanova": (8, "West"),
    "Utah State": (9, "West"),
    "Missouri": (10, "West"),
    "Texas": (11, "West"),
    "NC State": (11, "West"),
    "High Point": (12, "West"),
    "Hawaii": (13, "West"),
    "Kennesaw State": (14, "West"),
    "Queens (NC)": (15, "West"),
    "Long Island University": (16, "West"),

    # Midwest Region
    "Michigan": (1, "Midwest"),
    "Iowa State": (2, "Midwest"),
    "Virginia": (3, "Midwest"),
    "Alabama": (4, "Midwest"),
    "Texas Tech": (5, "Midwest"),
    "Tennessee": (6, "Midwest"),
    "Kentucky": (7, "Midwest"),
    "Georgia": (8, "Midwest"),
    "Saint Louis": (9, "Midwest"),
    "Santa Clara": (10, "Midwest"),
    "Miami (OH)": (11, "Midwest"),
    "Southern Methodist": (11, "Midwest"),
    "Akron": (12, "Midwest"),
    "Hofstra": (13, "Midwest"),
    "Wright State": (14, "Midwest"),
    "Tennessee State": (15, "Midwest"),
    "Maryland-Baltimore County": (16, "Midwest"),
    "Howard": (16, "Midwest"),
}


def get_tournament_teams() -> dict:
    """Return the tournament field dict.

    Returns:
        Dict mapping team name to (seed, region) tuple.
    """
    return TOURNAMENT_FIELD
