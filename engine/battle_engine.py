import random
from typing import Any, Optional
from .models import ELEMENTS, CardDefinition, UnitInstance, BattleState
from .asset_loader import AssetLoader


class BattleEngine:
    """エレメント・デュエルのバトル進行・ダメージ計算・敵AIロジックを管理するエンジン"""

    def __init__(self, asset_loader: Optional[AssetLoader] = None, use_placeholder_gif: bool = False):
        self.asset_loader = asset_loader or AssetLoader()
        self.use_placeholder_gif = use_placeholder_gif

    def create_battle(
        self,
        stage_info: dict,
        player_deck_ids: list[str],
        cards_map: dict[str, CardDefinition],
        infinite_mana: bool = False,
        enemy_deck_ids: list[str] | None = None,
    ) -> dict:
        # プレイヤーデッキ構築（既存ロジック）
        player_deck = [
            self._build_card_instance(cards_map[cid])
            for cid in player_deck_ids
            if cid in cards_map
        ]
        random.shuffle(player_deck)

        # 敵デッキ構築：stageごとの enemy_deck_ids があれば優先使用
        source_enemy_ids = enemy_deck_ids if enemy_deck_ids else stage_info.get("deck") or []
        enemy_deck = [
            self._build_card_instance(cards_map[cid])
            for cid in source_enemy_ids
            if cid in cards_map
        ]
        if not enemy_deck:
            # 万が一空だった場合のフォールバック
            fallback_ids = list(cards_map.keys())
            if fallback_ids:
                enemy_deck = [
                    self._build_card_instance(cards_map[fallback_ids[i % len(fallback_ids)]])
                    for i in range(20)
                ]
        random.shuffle(enemy_deck)

        # 以降、初期手札ドローや初期フィールド・HPなどの既存処理を続けて return state

        enemy_deck_ids = stage_info.get("deck") or list(cards_map.keys())
        enemy_units = []
        for i, cid in enumerate(enemy_deck_ids):
            if cid in cards_map:
                card = cards_map[cid]
                unit = UnitInstance.from_card(
                    card=card,
                    uid=f"e_{i}",
                    gif_idle_data=self.asset_loader.get_idle_gif(card.gif_idle, self.use_placeholder_gif),
                    gif_action_data=self.asset_loader.get_action_gif(card.gif_action, self.use_placeholder_gif),
                )
                enemy_units.append(unit.to_dict())
        random.shuffle(enemy_units)

        init_mana = 10 if infinite_mana else 1
        enemy_hp = int(stage_info.get("hp", 30))

        random.shuffle(player_deck)
        random.shuffle(enemy_deck)

        player_hand = player_deck[:4]
        remaining_player_deck = player_deck[4:]

        enemy_hand = enemy_deck[:4]
        remaining_enemy_deck = enemy_deck[4:]

        player_max_hp = 30
        enemy_max_hp = int(stage_info.get("hp", 30))
        player_mana = 1 if not infinite_mana else 99
        player_max_mana = 10 if not infinite_mana else 99

        return {
            "stage": stage_info,
            "turn": 1,
            "player_hp": player_max_hp,
            "player_max_hp": player_max_hp,
            "enemy_hp": enemy_max_hp,
            "enemy_max_hp": enemy_max_hp,
            "player_mana": player_mana,
            "player_max_mana": player_max_mana,
            "enemy_mana": 1,
            "enemy_max_mana": 10,
            "player_hand": player_hand,
            "player_deck": remaining_player_deck,
            "player_field": [None, None, None, None],
            "enemy_hand": enemy_hand,
            "enemy_deck": remaining_enemy_deck,
            "enemy_field": [None, None, None, None],
            "winner": None,
            "log": f"Stage {stage_info.get('id', 1)}: {stage_info.get('name', '')} とのバトル開始！",
            "vfx": None,
        }

    @staticmethod
    def calc_damage(attacker: dict[str, Any], defender: Optional[dict[str, Any]]) -> tuple[int, str]:
        """属性相性（有利1.5倍 / 不利0.75倍）を考慮したダメージ計算"""
        base_atk = int(attacker["attack"])
        if not defender:
            return base_atk, "NORMAL"

        atk_el = ELEMENTS.get(attacker["element"])
        def_el = defender["element"]
        if not atk_el:
            return base_atk, "NORMAL"

        if atk_el["strong"] == def_el:
            return int(base_atk * 1.5), "WEAK"
        if atk_el["weak"] == def_el:
            return max(1, int(base_atk * 0.75)), "RESIST"
        return base_atk, "NORMAL"

    def apply_action(
        self,
        battle: dict[str, Any],
        action_data: dict[str, Any],
        infinite_mana: bool = False,
    ) -> dict[str, Any]:
        """フロントエンドから受け取った行動データを検証・実行し、更新後の盤面を返す"""
        if battle.get("winner"):
            return battle

        battle["vfx"] = None
        act = action_data.get("action")

        if act == "SUMMON":
            self._handle_summon(battle, action_data, infinite_mana)
        elif act == "ATTACK":
            self._handle_attack(battle, action_data)
        elif act == "END_TURN":
            self._handle_end_turn(battle, infinite_mana)

        self._check_winner(battle)
        return battle

    def _handle_summon(self, battle: dict[str, Any], action_data: dict[str, Any], infinite_mana: bool) -> None:
        hand_idx = action_data.get("hand_idx")
        slot_idx = action_data.get("slot_idx")
        if not (isinstance(hand_idx, int) and isinstance(slot_idx, int)):
            return
        if not (0 <= hand_idx < len(battle["player_hand"]) and 0 <= slot_idx < 4):
            return
        if battle["player_field"][slot_idx] is not None:
            return

        card = battle["player_hand"][hand_idx]
        if battle["player_mana"] < card["cost"] and not infinite_mana:
            return

        if not infinite_mana:
            battle["player_mana"] -= card["cost"]

        summoned = battle["player_hand"].pop(hand_idx)
        summoned["can_attack"] = True  # 全カード召喚直後から攻撃可能
        battle["player_field"][slot_idx] = summoned
        battle["log"] = f"{summoned['name']} をスロット {slot_idx + 1} に召喚！"
        battle["vfx"] = {"type": "SUMMON", "side": "player", "slot": slot_idx}
    def _has_alive_units(field: list[dict | None]) -> bool:
        return any(u is not None and u.get("hp", 0) > 0 for u in (field or []))
    def _handle_attack(self, battle: dict[str, Any], action_data: dict[str, Any]) -> None:
        src_idx = action_data.get("src_idx")
        target = action_data.get("target")
        if not (isinstance(src_idx, int) and 0 <= src_idx < 4):
            return

        attacker = battle["player_field"][src_idx]
        if not attacker or not attacker.get("can_attack"):
            return

        if target == "LEADER":
            if target == "LEADER" and _has_alive_units(state.get("enemy_field", [])):
                state["log"] = "敵フィールドにカードが残っているため、敵リーダーには攻撃できません！"
                return state
            dmg, eff = self.calc_damage(attacker, None)
            battle["enemy_hp"] = max(0, battle["enemy_hp"] - dmg)
            attacker["can_attack"] = False
            battle["log"] = f"{attacker['name']} のダイレクトアタック！敵に {dmg} ダメージ！"
            battle["vfx"] = {"type": "HIT", "side": "enemy", "slot": "LEADER", "dmg": dmg, "eff": eff}

        elif isinstance(target, int) and 0 <= target < 4 and battle["enemy_field"][target]:
            defender = battle["enemy_field"][target]
            dmg, eff = self.calc_damage(attacker, defender)
            counter_dmg, _ = self.calc_damage(defender, attacker)

            defender["hp"] -= dmg
            attacker["hp"] -= counter_dmg
            attacker["can_attack"] = False

            battle["log"] = f"{attacker['name']} が {defender['name']} に {dmg} ダメージ（{eff}）！"
            battle["vfx"] = {"type": "HIT", "side": "enemy", "slot": target, "dmg": dmg, "eff": eff}

            if defender["hp"] <= 0:
                battle["enemy_field"][target] = None
            if attacker["hp"] <= 0:
                battle["player_field"][src_idx] = None

    def _handle_end_turn(self, battle: dict[str, Any], infinite_mana: bool) -> None:
        # 1. 敵AIターン開始（マナ回復・ドロー・攻撃権付与）
        battle["enemy_max_mana"] = min(10, battle["turn"])
        battle["enemy_mana"] = battle["enemy_max_mana"]
        if battle["enemy_deck"] and len(battle["enemy_hand"]) < 7:
            battle["enemy_hand"].append(battle["enemy_deck"].pop(0))
        for u in battle["enemy_field"]:
            if u:
                u["can_attack"] = True

        # 2. 敵ユニット召喚（マナ内で最もコストが高いカードを優先召喚）
        for i in range(4):
            if battle["enemy_field"][i] is None and battle["enemy_hand"]:
                playable = [
                    (idx, c) for idx, c in enumerate(battle["enemy_hand"]) if c["cost"] <= battle["enemy_mana"]
                ]
                if playable:
                    playable.sort(key=lambda x: x[1]["cost"], reverse=True)
                    best_idx, _ = playable[0]
                    unit = battle["enemy_hand"].pop(best_idx)
                    battle["enemy_mana"] -= unit["cost"]
                    unit["can_attack"] = True  # 全カード召喚直後から攻撃可能
                    battle["enemy_field"][i] = unit

        # 3. 敵ユニット攻撃（有利属性または倒せる相手を優先ターゲット）
        enemy_logs = []
        for e_unit in battle["enemy_field"]:
            if not e_unit or not e_unit.get("can_attack"):
                continue

            alive_player_indices = [
                i for i, u in enumerate(state.get("player_field", []))
                if u is not None and u.get("hp", 0) > 0
            ]
            if alive_player_indices:
                targets = random.choice(alive_player_indices)  # 味方フィールドカードを優先攻撃
            else:
                targets = "LEADER"
            if targets:
                best_target = max(
                    targets,
                    key=lambda item: self.calc_damage(e_unit, item[1])[0],
                )
                t_idx, p_unit = best_target
                dmg, _ = self.calc_damage(e_unit, p_unit)
                counter_dmg, _ = self.calc_damage(p_unit, e_unit)

                p_unit["hp"] -= dmg
                e_unit["hp"] -= counter_dmg
                enemy_logs.append(f"{e_unit['name']}が{p_unit['name']}に{dmg}ダメージ")

                if p_unit["hp"] <= 0:
                    battle["player_field"][t_idx] = None
            else:
                dmg = e_unit["attack"]
                battle["player_hp"] = max(0, battle["player_hp"] - dmg)
                enemy_logs.append(f"{e_unit['name']}が直接攻撃({dmg})")

            e_unit["can_attack"] = False

        # 生き残り判定（反撃でHP0以下になった敵ユニットを除去）
        for i, e_unit in enumerate(battle["enemy_field"]):
            if e_unit and e_unit["hp"] <= 0:
                battle["enemy_field"][i] = None

        if battle["player_hp"] <= 0:
            return

        # 4. プレイヤーの次ターン準備
        battle["turn"] += 1
        battle["player_max_mana"] = min(10, battle["turn"])
        battle["player_mana"] = 10 if infinite_mana else battle["player_max_mana"]
        for u in battle["player_field"]:
            if u:
                u["can_attack"] = True
        if battle["player_deck"] and len(battle["player_hand"]) < 7:
            battle["player_hand"].append(battle["player_deck"].pop(0))

        summary = " / ".join(enemy_logs) if enemy_logs else "敵は様子を見ている"
        battle["log"] = f"【敵ターン】{summary} → ターン {battle['turn']} 開始！"

    @staticmethod
    def _check_winner(battle: dict[str, Any]) -> None:
        if battle["enemy_hp"] <= 0:
            battle["winner"] = "PLAYER"
        elif battle["player_hp"] <= 0:
            battle["winner"] = "ENEMY"
    def _build_card_instance(self, card_def: CardDefinition) -> dict:
        """CardDefinition からバトル用のカード／ユニット辞書を生成する"""
        idle_data = None
        action_data = None
        if self.asset_loader is not None:
            idle_data = self.asset_loader.get_idle_gif(
                card_def.gif_idle,
                use_placeholder=self.use_placeholder_gif,
            )
            action_data = self.asset_loader.get_action_gif(
                card_def.gif_action,
                use_placeholder=self.use_placeholder_gif,
            )

        return {
            "card_id": card_def.card_id,
            "name": card_def.name,
            "element": card_def.element,
            "category": card_def.category,
            "cost": card_def.cost,
            "attack": card_def.attack,
            "hp": card_def.hp,
            "max_hp": card_def.hp,
            "ability_type": card_def.ability_type,
            "ability_desc": card_def.ability_desc,
            "gif_idle": card_def.gif_idle,
            "gif_action": card_def.gif_action,
            "gif_idle_data": idle_data,
            "gif_action_data": action_data,
            "can_attack": False,
        }
