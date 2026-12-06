from dataclasses import dataclass, field, asdict
from typing import Any, Optional

# 全7属性定義（属性相性：有利 1.5倍 / 不利 0.75倍）
ELEMENTS: dict[str, dict[str, str]] = {
    "fire": {"name": "火", "icon": "🔥", "color": "#ef4444", "strong": "wind", "weak": "water"},
    "water": {"name": "水", "icon": "💧", "color": "#3b82f6", "strong": "fire", "weak": "thunder"},
    "wind": {"name": "風", "icon": "🌪️", "color": "#10b981", "strong": "earth", "weak": "fire"},
    "earth": {"name": "土", "icon": "🪨", "color": "#d97706", "strong": "thunder", "weak": "wind"},
    "thunder": {"name": "雷", "icon": "⚡", "color": "#eab308", "strong": "water", "weak": "earth"},
    "light": {"name": "光", "icon": "✨", "color": "#f59e0b", "strong": "dark", "weak": "dark"},
    "dark": {"name": "闇", "icon": "🌑", "color": "#8b5cf6", "strong": "light", "weak": "light"},
}


@dataclass
class CardDefinition:
    card_id: str
    name: str
    element: str
    category: str  # "spirit" | "monster" | "weapon"
    cost: int
    attack: int
    hp: int
    ability_type: str = ""
    ability_desc: str = ""
    gif_idle: str = ""
    gif_action: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CardDefinition":
        return cls(
            card_id=data["card_id"],
            name=data["name"],
            element=data["element"],
            category=data.get("category", "monster"),
            cost=int(data["cost"]),
            attack=int(data["attack"]),
            hp=int(data["hp"]),
            ability_type=data.get("ability_type", ""),
            ability_desc=data.get("ability_desc", ""),
            gif_idle=data.get("gif_idle", ""),
            gif_action=data.get("gif_action", ""),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class UnitInstance:
    uid: str
    card_id: str
    name: str
    element: str
    category: str
    cost: int
    attack: int
    hp: int
    max_hp: int
    ability_type: str = ""
    ability_desc: str = ""
    gif_idle: str = ""
    gif_action: str = ""
    gif_idle_data: Optional[str] = None
    gif_action_data: Optional[str] = None
    can_attack: bool = True  # 全カード召喚直後から攻撃可能

    @classmethod
    def from_card(
        cls,
        card: CardDefinition,
        uid: str,
        gif_idle_data: Optional[str] = None,
        gif_action_data: Optional[str] = None,
    ) -> "UnitInstance":
        return cls(
            uid=uid,
            card_id=card.card_id,
            name=card.name,
            element=card.element,
            category=card.category,
            cost=card.cost,
            attack=card.attack,
            hp=card.hp,
            max_hp=card.hp,
            ability_type=card.ability_type,
            ability_desc=card.ability_desc,
            gif_idle=card.gif_idle,
            gif_action=card.gif_action,
            gif_idle_data=gif_idle_data,
            gif_action_data=gif_action_data,
            can_attack=True,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BattleState:
    stage: dict[str, Any]
    turn: int = 1
    first_player: str = "PLAYER"
    player_hp: int = 30
    player_max_hp: int = 30
    player_mana: int = 1
    player_max_mana: int = 1
    player_deck: list[dict[str, Any]] = field(default_factory=list)
    player_hand: list[dict[str, Any]] = field(default_factory=list)
    player_field: list[Optional[dict[str, Any]]] = field(default_factory=lambda: [None, None, None, None])
    enemy_hp: int = 30
    enemy_max_hp: int = 30
    enemy_mana: int = 1
    enemy_max_mana: int = 1
    enemy_deck: list[dict[str, Any]] = field(default_factory=list)
    enemy_hand: list[dict[str, Any]] = field(default_factory=list)
    enemy_field: list[Optional[dict[str, Any]]] = field(default_factory=lambda: [None, None, None, None])
    log: str = ""
    vfx: Optional[dict[str, Any]] = None
    winner: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
