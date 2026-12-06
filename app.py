import json
import random
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

# ページ基本設定
st.set_page_config(
    page_title="エレメント・デュエル",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 全7属性定義（属性相性：有利 1.5倍 / 不利 0.75倍）
ELEMENTS = {
    "fire": {"name": "火", "icon": "🔥", "color": "#ef4444", "strong": "wind", "weak": "water"},
    "water": {"name": "水", "icon": "💧", "color": "#3b82f6", "strong": "fire", "weak": "thunder"},
    "wind": {"name": "風", "icon": "🌪️", "color": "#10b981", "strong": "earth", "weak": "fire"},
    "earth": {"name": "土", "icon": "🪨", "color": "#d97706", "strong": "thunder", "weak": "wind"},
    "thunder": {"name": "雷", "icon": "⚡", "color": "#eab308", "strong": "water", "weak": "earth"},
    "light": {"name": "光", "icon": "✨", "color": "#f59e0b", "strong": "dark", "weak": "dark"},
    "dark": {"name": "闇", "icon": "🌑", "color": "#8b5cf6", "strong": "light", "weak": "light"},
}

# 全10ステージ定義（data/stages.json 未作成時のフォールバック）
DEFAULT_STAGES = [
    {"id": 1, "name": "見習い召喚士・ルカ", "theme": "火・風", "hp": 25},
    {"id": 2, "name": "森林の守護者・エルダ", "theme": "土・水", "hp": 30},
    {"id": 3, "name": "迅雷の機巧師・ボルト", "theme": "雷・兵器", "hp": 30},
    {"id": 4, "name": "烈火の竜騎士・イグニス", "theme": "火特化", "hp": 35},
    {"id": 5, "name": "深海の魔女・セイレーン", "theme": "水・闇", "hp": 35},
    {"id": 6, "name": "天空の機械都市・ゼファー", "theme": "風・兵器", "hp": 40},
    {"id": 7, "name": "聖堂の審問官・セラフィム", "theme": "光特化", "hp": 40},
    {"id": 8, "name": "冥界の死霊術師・モルドレッド", "theme": "闇特化", "hp": 45},
    {"id": 9, "name": "古代兵器工場・オメガ", "theme": "全属性兵器", "hp": 45},
    {"id": 10, "name": "万象の覇王・カオス＝オリジン", "theme": "全7属性統合", "hp": 50},
]

# 仮カードマスタ（data/cards.json 未作成時のフォールバック）
SAMPLE_CARDS = [
    {"card_id": "FIRE_SP_01", "name": "紅蓮の精霊イフリート", "element": "fire", "category": "spirit", "cost": 2, "attack": 3, "hp": 2, "ability_desc": "速攻：召喚ターンに攻撃可能"},
    {"card_id": "WATER_MN_01", "name": "蒼海の海竜リヴァイア", "element": "water", "category": "monster", "cost": 3, "attack": 2, "hp": 5, "ability_desc": "守護：相手は優先して攻撃する"},
    {"card_id": "WIND_WP_01", "name": "疾風の魔導機ファルコン", "element": "wind", "category": "weapon", "cost": 2, "attack": 2, "hp": 3, "ability_desc": "機動：素早い連続攻撃"},
    {"card_id": "EARTH_MN_01", "name": "岩窟の巨兵ゴーレム", "element": "earth", "category": "monster", "cost": 4, "attack": 3, "hp": 6, "ability_desc": "重装甲：高い耐久力を誇る"},
    {"card_id": "THUNDER_WP_01", "name": "雷霆砲レールガン", "element": "thunder", "category": "weapon", "cost": 3, "attack": 4, "hp": 2, "ability_desc": "貫通：高威力の電撃砲"},
    {"card_id": "LIGHT_SP_01", "name": "聖光の天使セラフ", "element": "light", "category": "spirit", "cost": 4, "attack": 3, "hp": 4, "ability_desc": "祝福：味方全体を鼓舞する"},
    {"card_id": "DARK_MN_01", "name": "深淵の魔獣フェンリル", "element": "dark", "category": "monster", "cost": 5, "attack": 5, "hp": 4, "ability_desc": "侵食：闇の力で敵を圧倒する"},
]


def load_cards():
    cards_path = Path("data/cards.json")
    if cards_path.exists():
        return json.loads(cards_path.read_text(encoding="utf-8"))
    return SAMPLE_CARDS


def load_stages():
    stages_path = Path("data/stages.json")
    if stages_path.exists():
        return json.loads(stages_path.read_text(encoding="utf-8"))
    return DEFAULT_STAGES


def init_session():
    if "screen" not in st.session_state:
        st.session_state.screen = "TITLE"
    if "unlocked_stage" not in st.session_state:
        st.session_state.unlocked_stage = 1
    if "selected_stage" not in st.session_state:
        st.session_state.selected_stage = 1
    if "deck" not in st.session_state:
        cards = load_cards()
        st.session_state.deck = [cards[i % len(cards)]["card_id"] for i in range(20)]
    if "debug_infinite_mana" not in st.session_state:
        st.session_state.debug_infinite_mana = False
    if "debug_unlock_all" not in st.session_state:
        st.session_state.debug_unlock_all = False
    if "last_action_id" not in st.session_state:
        st.session_state.last_action_id = None


def start_battle(stage_id: int):
    cards_map = {c["card_id"]: c for c in load_cards()}
    stages = {s["id"]: s for s in load_stages()}
    stage_info = stages.get(stage_id, DEFAULT_STAGES[0])

    player_deck = [
        dict(cards_map[cid], uid=f"p_{i}")
        for i, cid in enumerate(st.session_state.deck)
        if cid in cards_map
    ]
    random.shuffle(player_deck)

    enemy_cards = load_cards()
    enemy_deck = [
        dict(enemy_cards[i % len(enemy_cards)], uid=f"e_{i}")
        for i in range(20)
    ]
    random.shuffle(enemy_deck)

    init_player_mana = 10 if st.session_state.debug_infinite_mana else 1

    st.session_state.battle = {
        "stage": stage_info,
        "turn": 1,
        "first_player": "PLAYER",
        "player_hp": 30,
        "player_max_hp": 30,
        "player_mana": init_player_mana,
        "player_max_mana": init_player_mana,
        "player_deck": player_deck[4:],
        "player_hand": player_deck[:4],
        "player_field": [None, None, None, None],
        "enemy_hp": stage_info["hp"],
        "enemy_max_hp": stage_info["hp"],
        "enemy_mana": 1,
        "enemy_max_mana": 1,
        "enemy_deck": enemy_deck[3:],
        "enemy_hand": enemy_deck[:3],
        "enemy_field": [None, None, None, None],
        "log": f"【先行】ターン 1 開始！{stage_info['name']} とのデュエル開始！",
        "vfx": None,
        "winner": None,
    }
    st.session_state.screen = "BATTLE"


def calc_damage(attacker: dict, defender: dict | None) -> tuple[int, str]:
    base_atk = attacker["attack"]
    if not defender:
        return base_atk, "NORMAL"
    atk_el = ELEMENTS[attacker["element"]]
    def_el = defender["element"]
    if atk_el["strong"] == def_el:
        return int(base_atk * 1.5), "WEAK"
    if atk_el["weak"] == def_el:
        return max(1, int(base_atk * 0.75)), "RESIST"
    return base_atk, "NORMAL"


def process_player_action(action_data: dict):
    b = st.session_state.battle
    if b["winner"]:
        return

    b["vfx"] = None
    act = action_data.get("action")

    # 1. カード召喚
    if act == "SUMMON":
        hand_idx = action_data.get("hand_idx")
        slot_idx = action_data.get("slot_idx")
        if (
            0 <= hand_idx < len(b["player_hand"])
            and 0 <= slot_idx < 4
            and b["player_field"][slot_idx] is None
        ):
            card = b["player_hand"][hand_idx]
            if b["player_mana"] >= card["cost"] or st.session_state.debug_infinite_mana:
                if not st.session_state.debug_infinite_mana:
                    b["player_mana"] -= card["cost"]
                summoned = b["player_hand"].pop(hand_idx)
                summoned["can_attack"] = "速攻" in summoned.get("ability_desc", "")
                b["player_field"][slot_idx] = summoned
                b["log"] = f"{summoned['name']} をスロット {slot_idx + 1} に召喚！"
                b["vfx"] = {"type": "SUMMON", "side": "player", "slot": slot_idx}

    # 2. 攻撃実行
    elif act == "ATTACK":
        src_idx = action_data.get("src_idx")
        target = action_data.get("target")  # "LEADER" または 0〜3
        attacker = b["player_field"][src_idx] if 0 <= src_idx < 4 else None
        if attacker and attacker.get("can_attack"):
            if target == "LEADER":
                dmg, eff = calc_damage(attacker, None)
                b["enemy_hp"] = max(0, b["enemy_hp"] - dmg)
                attacker["can_attack"] = False
                b["log"] = f"{attacker['name']} のダイレクトアタック！敵に {dmg} ダメージ！"
                b["vfx"] = {"type": "HIT", "side": "enemy", "slot": "LEADER", "dmg": dmg, "eff": eff}
            elif isinstance(target, int) and 0 <= target < 4 and b["enemy_field"][target]:
                defender = b["enemy_field"][target]
                dmg, eff = calc_damage(attacker, defender)
                counter_dmg, _ = calc_damage(defender, attacker)
                defender["hp"] -= dmg
                attacker["hp"] -= counter_dmg
                attacker["can_attack"] = False
                b["log"] = f"{attacker['name']} が {defender['name']} に {dmg} ダメージ（{eff}）！"
                b["vfx"] = {"type": "HIT", "side": "enemy", "slot": target, "dmg": dmg, "eff": eff}
                if defender["hp"] <= 0:
                    b["enemy_field"][target] = None
                if attacker["hp"] <= 0:
                    b["player_field"][src_idx] = None

    # 3. ターン終了 ＆ 敵AIターン処理（後攻）
    elif act == "END_TURN":
        # 敵ターン開始：マナ増加・ドロー・敵ユニットの攻撃権付与
        b["enemy_max_mana"] = min(10, b["turn"])
        b["enemy_mana"] = b["enemy_max_mana"]
        if b["enemy_deck"] and len(b["enemy_hand"]) < 7:
            b["enemy_hand"].append(b["enemy_deck"].pop(0))
        for u in b["enemy_field"]:
            if u:
                u["can_attack"] = True

        # 敵ユニット召喚（マナが足りるカードを優先して空きスロットへ召喚）
        for i in range(4):
            if b["enemy_field"][i] is None and b["enemy_hand"]:
                playable_idx = next(
                    (idx for idx, c in enumerate(b["enemy_hand"]) if c["cost"] <= b["enemy_mana"]),
                    None,
                )
                if playable_idx is not None:
                    unit = b["enemy_hand"].pop(playable_idx)
                    b["enemy_mana"] -= unit["cost"]
                    unit["can_attack"] = "速攻" in unit.get("ability_desc", "")
                    b["enemy_field"][i] = unit

        # 敵ユニット攻撃
        enemy_logs = []
        for i, e_unit in enumerate(b["enemy_field"]):
            if e_unit and e_unit.get("can_attack"):
                targets = [idx for idx, p_unit in enumerate(b["player_field"]) if p_unit is not None]
                if targets:
                    t_idx = random.choice(targets)
                    p_unit = b["player_field"][t_idx]
                    dmg, _ = calc_damage(e_unit, p_unit)
                    p_unit["hp"] -= dmg
                    enemy_logs.append(f"{e_unit['name']}が{p_unit['name']}に{dmg}ダメージ")
                    if p_unit["hp"] <= 0:
                        b["player_field"][t_idx] = None
                else:
                    dmg = e_unit["attack"]
                    b["player_hp"] = max(0, b["player_hp"] - dmg)
                    enemy_logs.append(f"{e_unit['name']}が直接攻撃({dmg})")
                e_unit["can_attack"] = False

        # 敵ターン中にプレイヤーが敗北したかチェック
        if b["player_hp"] <= 0:
            b["winner"] = "ENEMY"
            st.session_state.screen = "RESULT"
            return

        # プレイヤーの次ターン開始準備
        b["turn"] += 1
        b["player_max_mana"] = min(10, b["turn"])
        b["player_mana"] = 10 if st.session_state.debug_infinite_mana else b["player_max_mana"]
        for u in b["player_field"]:
            if u:
                u["can_attack"] = True
        if b["player_deck"] and len(b["player_hand"]) < 7:
            b["player_hand"].append(b["player_deck"].pop(0))

        enemy_summary = " / ".join(enemy_logs) if enemy_logs else "敵は様子を見ている"
        b["log"] = f"【敵ターン】{enemy_summary} → ターン {b['turn']} 開始！"

    # 勝敗判定
    if b["enemy_hp"] <= 0:
        b["winner"] = "PLAYER"
        st.session_state.unlocked_stage = max(st.session_state.unlocked_stage, b["stage"]["id"] + 1)
        st.session_state.screen = "RESULT"
    elif b["player_hp"] <= 0:
        b["winner"] = "ENEMY"
        st.session_state.screen = "RESULT"

def render_sidebar():
    with st.sidebar:
        st.header("🛠️ デバッグ設定")
        st.session_state.debug_unlock_all = st.checkbox("全10ステージ解放", value=st.session_state.debug_unlock_all)
        st.session_state.debug_infinite_mana = st.checkbox("マナ無限（コスト0）", value=st.session_state.debug_infinite_mana)
        if st.button("タイトルへ戻る", use_container_width=True):
            st.session_state.screen = "TITLE"
            st.rerun()


def render_title():
    st.markdown("<h1 style='text-align:center; margin-top:40px;'>⚔️ エレメント・デュエル</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center; color:#94a3b8;'>7属性の精霊・モンスター・兵器を操り、全10ステージの覇者を目指せ</p>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🔥 ステージ選択へ", type="primary", use_container_width=True):
            st.session_state.screen = "STAGE_SELECT"
            st.rerun()
        if st.button("🃏 デッキ編成", use_container_width=True):
            st.session_state.screen = "DECK_BUILD"
            st.rerun()


def render_stage_select():
    st.subheader("🗺️ ステージ選択（全10ステージ）")
    stages = load_stages()
    max_unlocked = 10 if st.session_state.debug_unlock_all else st.session_state.unlocked_stage

    cols = st.columns(2)
    for idx, stage in enumerate(stages):
        with cols[idx % 2]:
            unlocked = stage["id"] <= max_unlocked
            label = f"Stage {stage['id']}: {stage['name']}（主軸: {stage['theme']} / HP: {stage['hp']}）"
            if st.button(
                f"⚔️ {label}" if unlocked else f"🔒 {label}",
                disabled=not unlocked,
                use_container_width=True,
                key=f"stage_btn_{stage['id']}",
            ):
                st.session_state.selected_stage = stage["id"]
                start_battle(stage["id"])
                st.rerun()

    if st.button("← タイトルへ戻る"):
        st.session_state.screen = "TITLE"
        st.rerun()


def render_deck_build():
    st.subheader("🃏 デッキ編成（全7属性から20枚選択）")
    cards = load_cards()
    selected_el = st.selectbox(
        "属性フィルター",
        options=["all"] + list(ELEMENTS.keys()),
        format_func=lambda x: "すべて" if x == "all" else f"{ELEMENTS[x]['icon']} {ELEMENTS[x]['name']}",
    )

    st.info(f"現在のデッキ枚数: {len(st.session_state.deck)} / 20 枚")
    filtered = [c for c in cards if selected_el == "all" or c["element"] == selected_el]

    cols = st.columns(4)
    for i, c in enumerate(filtered):
        el = ELEMENTS[c["element"]]
        with cols[i % 4]:
            st.markdown(f"**{el['icon']} {c['name']}** (Cost:{c['cost']})")
            st.caption(f"ATK:{c['attack']} / HP:{c['hp']} | {c['ability_desc']}")
            if st.button("＋ デッキに追加", key=f"add_{c['card_id']}", disabled=len(st.session_state.deck) >= 20):
                st.session_state.deck.append(c["card_id"])
                st.rerun()

    if st.button("デッキをリセット"):
        st.session_state.deck = []
        st.rerun()
    if st.button("← タイトルへ戻る"):
        st.session_state.screen = "TITLE"
        st.rerun()


def render_battle():
    html_path = Path("frontend/battle_board.html")
    if not html_path.exists():
        st.error("frontend/battle_board.html が見つかりません。")
        return

    # JSから送信されたアクションを受け取るための橋渡し用ウィジェット
    if "pending_action_json" not in st.session_state:
        st.session_state.pending_action_json = ""

    def on_action_submit():
        raw = st.session_state.get("pending_action_json", "")
        if raw:
            try:
                action_payload = json.loads(raw)
                process_player_action(action_payload)
            except json.JSONDecodeError:
                pass
            st.session_state.pending_action_json = ""

    st.text_input(
        "action_payload",
        key="pending_action_json",
        label_visibility="collapsed",
    )
    st.button(
        "apply_action",
        key="apply_action_btn",
        on_click=on_action_submit,
    )

    html_template = html_path.read_text(encoding="utf-8")
    state_payload = {
        "battle": st.session_state.battle,
        "elements": ELEMENTS,
    }
    rendered_html = html_template.replace(
        "__GAME_STATE_JSON__", json.dumps(state_payload, ensure_ascii=False)
    )
    components.html(rendered_html, height=740, scrolling=False)


def render_result():
    b = st.session_state.battle
    if b["winner"] == "PLAYER":
        st.balloons()
        st.success(f"🎉 Stage {b['stage']['id']} クリア！ {b['stage']['name']} に勝利しました！")
    else:
        st.error(f"💀 敗北... {b['stage']['name']} に敗れました。")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("ステージ選択へ", type="primary", use_container_width=True):
            st.session_state.screen = "STAGE_SELECT"
            st.rerun()
    with col2:
        if st.button("もう一度挑戦", use_container_width=True):
            start_battle(b["stage"]["id"])
            st.rerun()


def main():
    init_session()
    render_sidebar()

    screen = st.session_state.screen
    if screen == "TITLE":
        render_title()
    elif screen == "STAGE_SELECT":
        render_stage_select()
    elif screen == "DECK_BUILD":
        render_deck_build()
    elif screen == "BATTLE":
        render_battle()
    elif screen == "RESULT":
        render_result()


if __name__ == "__main__":
    main()
