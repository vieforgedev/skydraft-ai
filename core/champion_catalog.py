"""Pro-meta League of Legends champion catalog for Fearless Draft analysis."""

from __future__ import annotations

from core.models import ChampionSpec, Role

CHAMPION_CATALOG: tuple[ChampionSpec, ...] = (
    # Top / Flex bruisers & tanks
    ChampionSpec("K'Sante", ("TOP",), "ENGAGE", "TANK", 6, 8),
    ChampionSpec("Rumble", ("TOP", "JUNGLE", "MID"), "POKE", "AP", 9, 7),
    ChampionSpec("Renekton", ("TOP", "MID"), "ENGAGE", "AD", 9, 5),
    ChampionSpec("Aatrox", ("TOP",), "ENGAGE", "AD", 7, 7),
    ChampionSpec("Gnar", ("TOP",), "SPLIT", "AD", 7, 8),
    ChampionSpec("Jax", ("TOP", "JUNGLE"), "SPLIT", "HYBRID", 6, 9),
    ChampionSpec("Gragas", ("TOP", "JUNGLE", "MID", "SUPPORT"), "ENGAGE", "AP", 7, 7),
    ChampionSpec("Jayce", ("TOP", "MID"), "POKE", "AD", 9, 6),
    ChampionSpec("Ornn", ("TOP",), "SCALING", "TANK", 5, 9),
    ChampionSpec("Ambessa", ("TOP", "JUNGLE"), "ENGAGE", "AD", 7, 8),
    ChampionSpec("Camille", ("TOP", "SUPPORT"), "PICK", "AD", 7, 9),
    ChampionSpec("Sion", ("TOP",), "ENGAGE", "TANK", 5, 8),
    ChampionSpec("Kennen", ("TOP", "MID"), "ENGAGE", "AP", 8, 7),
    ChampionSpec("Mordekaiser", ("TOP",), "SPLIT", "AP", 6, 7),
    # Jungle
    ChampionSpec("Skarner", ("JUNGLE", "TOP"), "ENGAGE", "TANK", 8, 8),
    ChampionSpec("Sejuani", ("JUNGLE", "TOP"), "ENGAGE", "TANK", 7, 7),
    ChampionSpec("Vi", ("JUNGLE",), "PICK", "AD", 8, 6),
    ChampionSpec("Maokai", ("JUNGLE", "SUPPORT", "TOP"), "ENGAGE", "AP", 7, 8),
    ChampionSpec("Viego", ("JUNGLE",), "PICK", "AD", 7, 8),
    ChampionSpec("Xin Zhao", ("JUNGLE",), "ENGAGE", "AD", 9, 5),
    ChampionSpec("Lee Sin", ("JUNGLE",), "PICK", "AD", 9, 5),
    ChampionSpec("Poppy", ("JUNGLE", "SUPPORT", "TOP"), "PROTECT", "TANK", 8, 7),
    ChampionSpec("Zyra", ("JUNGLE", "SUPPORT"), "POKE", "AP", 9, 6),
    ChampionSpec("Ivern", ("JUNGLE",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Nocturne", ("JUNGLE",), "PICK", "AD", 7, 6),
    ChampionSpec("Wukong", ("JUNGLE", "TOP"), "ENGAGE", "AD", 7, 7),
    ChampionSpec("Jarvan IV", ("JUNGLE",), "ENGAGE", "AD", 8, 6),
    ChampionSpec("Nidalee", ("JUNGLE",), "POKE", "AP", 10, 4),
    ChampionSpec("Lillia", ("JUNGLE",), "SCALING", "AP", 6, 9),
    # Mid
    ChampionSpec("Azir", ("MID",), "SCALING", "AP", 6, 10),
    ChampionSpec("Orianna", ("MID",), "SCALING", "AP", 7, 9),
    ChampionSpec("Ahri", ("MID",), "PICK", "AP", 8, 7),
    ChampionSpec("Corki", ("MID", "BOT"), "POKE", "HYBRID", 8, 8),
    ChampionSpec("Sylas", ("MID", "TOP"), "ENGAGE", "AP", 7, 8),
    ChampionSpec("Taliyah", ("MID", "JUNGLE"), "PICK", "AP", 8, 8),
    ChampionSpec("Tristana", ("MID", "BOT"), "SPLIT", "AD", 8, 8),
    ChampionSpec("Aurora", ("MID", "TOP"), "PICK", "AP", 8, 8),
    ChampionSpec("Yone", ("MID", "TOP"), "SPLIT", "HYBRID", 6, 9),
    ChampionSpec("Hwei", ("MID", "BOT"), "POKE", "AP", 7, 8),
    ChampionSpec("Syndra", ("MID",), "PICK", "AP", 8, 8),
    ChampionSpec("Galio", ("MID", "SUPPORT"), "PROTECT", "AP", 7, 7),
    ChampionSpec("LeBlanc", ("MID",), "PICK", "AP", 9, 6),
    ChampionSpec("Viktor", ("MID",), "SCALING", "AP", 6, 9),
    ChampionSpec("Akali", ("MID", "TOP"), "PICK", "AP", 7, 8),
    # Bot (ADC)
    ChampionSpec("Varus", ("BOT", "TOP"), "POKE", "HYBRID", 9, 6),
    ChampionSpec("Ashe", ("BOT", "SUPPORT"), "PICK", "AD", 9, 6),
    ChampionSpec("Kalista", ("BOT",), "ENGAGE", "AD", 10, 4),
    ChampionSpec("Kai'Sa", ("BOT",), "SCALING", "HYBRID", 6, 9),
    ChampionSpec("Ezreal", ("BOT",), "POKE", "AD", 8, 7),
    ChampionSpec("Jhin", ("BOT",), "PICK", "AD", 8, 6),
    ChampionSpec("Xayah", ("BOT",), "PROTECT", "AD", 7, 8),
    ChampionSpec("Zeri", ("BOT",), "SCALING", "AD", 5, 10),
    ChampionSpec("Smolder", ("BOT", "MID"), "SCALING", "HYBRID", 4, 10),
    ChampionSpec("Lucian", ("BOT", "MID"), "PICK", "AD", 9, 6),
    ChampionSpec("Caitlyn", ("BOT",), "POKE", "AD", 10, 7),
    ChampionSpec("Jinx", ("BOT",), "SCALING", "AD", 5, 10),
    ChampionSpec("Aphelios", ("BOT",), "SCALING", "AD", 5, 10),
    # Support
    ChampionSpec("Rell", ("SUPPORT", "JUNGLE"), "ENGAGE", "TANK", 8, 7),
    ChampionSpec("Nautilus", ("SUPPORT",), "ENGAGE", "TANK", 8, 6),
    ChampionSpec("Leona", ("SUPPORT",), "ENGAGE", "TANK", 8, 6),
    ChampionSpec("Rakan", ("SUPPORT",), "ENGAGE", "TANK", 7, 8),
    ChampionSpec("Alistar", ("SUPPORT",), "ENGAGE", "TANK", 7, 7),
    ChampionSpec("Braum", ("SUPPORT",), "PROTECT", "TANK", 6, 8),
    ChampionSpec("Renata Glasc", ("SUPPORT",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Neeko", ("SUPPORT", "MID"), "ENGAGE", "AP", 9, 6),
    ChampionSpec("Karma", ("SUPPORT", "MID", "TOP"), "POKE", "AP", 9, 5),
    ChampionSpec("Nami", ("SUPPORT",), "PROTECT", "AP", 8, 6),
    ChampionSpec("Thresh", ("SUPPORT",), "PICK", "TANK", 7, 7),
    ChampionSpec("Lulu", ("SUPPORT",), "PROTECT", "AP", 7, 8),
    ChampionSpec("Tahm Kench", ("SUPPORT", "TOP"), "PROTECT", "TANK", 6, 8),
    ChampionSpec("Milio", ("SUPPORT",), "PROTECT", "AP", 6, 9),
)

CHAMPIONS_BY_LOWER: dict[str, ChampionSpec] = {
    spec.name.lower(): spec for spec in CHAMPION_CATALOG
}


def resolve_champion(name: str) -> ChampionSpec | None:
    """Resolve champion name case-insensitively with trimmed whitespace."""
    cleaned = name.strip().lower()
    return CHAMPIONS_BY_LOWER.get(cleaned)


def canonical_champion_name(name: str) -> str:
    """Return canonical champion name if known, otherwise stripped input."""
    spec = resolve_champion(name)
    return spec.name if spec is not None else name.strip()


def champions_for_role(role: Role) -> tuple[ChampionSpec, ...]:
    """Return all catalog champions playable in the specified role."""
    return tuple(spec for spec in CHAMPION_CATALOG if role in spec.roles)


DDRAGON_VERSION = "16.24.1"

_DDRAGON_KEY_OVERRIDES: dict[str, str] = {
    "K'Sante": "KSante",
    "Kai'Sa": "Kaisa",
    "Lee Sin": "LeeSin",
    "Jarvan IV": "JarvanIV",
    "Xin Zhao": "XinZhao",
    "Tahm Kench": "TahmKench",
    "Renata Glasc": "Renata",
    "LeBlanc": "Leblanc",
    "Wukong": "MonkeyKing",
}


def ddragon_champion_key(name: str) -> str:
    """Return official Riot Data Dragon champion image key for runtime CDN portrait loading."""
    canonical = canonical_champion_name(name)
    if canonical in _DDRAGON_KEY_OVERRIDES:
        return _DDRAGON_KEY_OVERRIDES[canonical]
    return "".join(ch for ch in canonical if ch.isalnum())


def is_flex_champion(name: str) -> bool:
    """Return True if the champion is viable across 2 or more pro roles."""
    spec = resolve_champion(name)
    return bool(spec and len(spec.roles) >= 2)
