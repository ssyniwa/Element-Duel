import json
import random
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

from engine import AssetLoader, BattleEngine, CardDefinition, ELEMENTS

st.set_page_config(
    page_title="エレメント・デュエル",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DEFAULT_STAGES = [
    {"id": 1, "name": "見習い召喚士・ルカ", "theme": "火・風", "hp": 25, "deck": []},
    {"id": 2, "name": "森林の守護者・エルダ", "theme": "土・水", "hp": 30, "deck": []},
    {"id": 3, "name": "迅雷の機巧師・ボルト", "theme": "雷・兵器", "hp": 30, "deck": []},
    {"id": 4, "name": "烈火の竜騎士・イグニス", "theme": "火特化", "hp": 35, "deck": []},
    {"id": 5, "name": "深海の魔女・セイレーン", "theme": "水・闇", "hp": 35, "deck": []},
    {"id": 6, "name": "天空の機械都市・ゼファー", "theme": "風・兵器", "hp": 40, "deck": []},
    {"id": 7, "name": "聖堂の審問官・セラフィム", "theme": "光特化", "hp": 40, "deck": []},
    {"id": 8, "name": "冥界の死霊術師・モルドレッド", "theme": "闇特化", "hp": 45, "deck": []},
    {"id": 9, "name": "古代兵器工場・オメガ", "theme": "全属性兵器", "hp": 45, "deck": []},
    {"id": 10, "name": "万象の覇王・カオス＝オリジン", "theme": "全7属性統合", "hp": 50, "deck": []},
]

SAMPLE_CARDS = [
    {"card_id": "FIRE_SP_01", "name": "紅蓮の精霊イフリート", "element": "fire", "category": "spirit", "cost": 2, "attack": 3, "hp": 2, "ability_type": "HASTE", "ability_desc": "火の精霊", "gif_idle": "fire_sp_01_idle.gif", "gif_action": "fire_sp_01_action.gif"},
    {"card_id": "WATER_MN_01", "name": "蒼海の海竜リヴァイア", "element": "water", "category": "monster", "cost": 4, "attack": 3, "hp": 6, "ability_type": "GUARD", "ability_desc": "水の海竜", "gif_idle": "water_mn_01_idle.gif", "gif_action": "water_mn_01_action.gif"},
    {"card_id": "WIND_WP_01", "name": "疾風の魔導機ファルコン", "element": "wind", "category": "weapon", "cost": 4, "attack": 4, "hp": 4, "ability_type": "JET", "ability_desc": "風の飛行兵器", "gif_idle": "wind_wp_01_idle.gif", "gif_action": "wind_wp_01_action.gif"},
    {"card_id": "EARTH_MN_01", "name": "岩窟の巨兵ゴーレム", "element": "earth", "category": "monster", "cost": 4, "attack": 4, "hp": 6, "ability_type": "ARMOR", "ability_desc": "土の巨兵", "gif_idle": "earth_mn_01_idle.gif", "gif_action": "earth_mn_01_action.gif"},
    {"card_id": "THUNDER_WP_01", "name": "雷霆砲レールガン", "element": "thunder", "category": "weapon", "cost": 5, "attack": 6, "hp": 3, "ability_type": "RAIL", "ability_desc": "雷の電磁砲", "gif_idle": "thunder_wp_01_idle.gif", "gif_action": "thunder_wp_01_action.gif"},
    {"card_id": "LIGHT_SP_01", "name": "聖光の精霊ルミナ", "element": "light", "category": "spirit", "cost": 3, "attack": 3, "hp": 4, "ability_type": "BLESS", "ability_desc": "光の精霊", "gif_idle": "light_sp_01_idle.gif", "gif_action": "light_sp_01_action.gif"},
    {"card_id": "DARK_MN_01", "name": "深淵の魔獣フェンリル", "element": "dark", "category": "monster", "cost": 5, "attack": 6, "hp": 4, "ability_type": "CURSE", "ability_desc": "闇の魔獣", "gif_idle": "dark_mn_01_idle.gif", "gif_action": "dark_mn_01_action.gif"},
]


@st.cache_data
def load_raw_cards() -> list[dict]:
    cards_path = Path("data/cards.json")
    if cards_path.exists():
        return json.loads(cards_path.read_text(encoding="utf-8"))
    return SAMPLE_CARDS

@st.cache_data
def load_enemy_cards() -> list[dict]:
    enemy_cards_path = Path("data/enemy_cards.json")
    if enemy_cards_path.exists():
        return json.loads(enemy_cards_path.read_text(encoding="utf-8"))
    return []
    
@st.cache_data
def load_stages() -> list[dict]:
    stages_path = Path("data/stages.json")
    if stages_path.exists():
        return json.loads(stages_path.read_text(encoding="utf-8"))
    return DEFAULT_STAGES


@st.cache_resource
def get_asset_loader(
    optimize_enabled: bool = True,
    target_size: tuple[int, int] = (256, 256),
    max_colors: int = 128,
    frame_step: int = 2,
) -> AssetLoader:
    return AssetLoader(
        base_dir="assets/gifs",
        optimize_enabled=optimize_enabled,
        target_size=target_size,
        max_colors=max_colors,
        frame_step=frame_step,
    )


def build_default_deck(raw_cards: list[dict], size: int = 20) -> list[str]:
    if not raw_cards:
        return []
    return [raw_cards[i % len(raw_cards)]["card_id"] for i in range(size)]
def build_enemy_deck_entries(
    stage_info: dict,
    enemy_cards_map: dict[str, dict],
    fallback_cards_map: dict[str, CardDefinition],
    loader: AssetLoader,
) -> tuple[list[str], dict[str, CardDefinition], dict[str, str | None]]:
    """ステージ固有の敵デッキリストと、敵カードID→CardDefinition辞書を返す"""
    deck_ids = stage_info.get("deck") or []
    enemy_card_defs: dict[str, CardDefinition] = {}
    enemy_image_map: dict[str, str | None] = {}

    for cid in deck_ids:
        if cid in enemy_cards_map:
            raw = dict(enemy_cards_map[cid])
            # CardDefinition が gif_idle / gif_action を期待する場合は空文字で補完
            raw.setdefault("gif_idle", "")
            raw.setdefault("gif_action", "")
            card_def = CardDefinition.from_dict(raw)
            enemy_card_defs[cid] = card_def
            enemy_image_map[cid] = loader.get_enemy_card_image(raw.get("image", ""))
        elif cid in fallback_cards_map:
            enemy_card_defs[cid] = fallback_cards_map[cid]
            enemy_image_map[cid] = None

    return deck_ids, enemy_card_defs, enemy_image_map

def init_session():
    raw_cards = load_raw_cards()
    if "screen" not in st.session_state:
        st.session_state.screen = "TITLE"
    if "unlocked_stage" not in st.session_state:
        st.session_state.unlocked_stage = 10
    if "selected_stage" not in st.session_state:
        st.session_state.selected_stage = 1
    if "deck" not in st.session_state:
        st.session_state.deck = build_default_deck(raw_cards, 20)
    if "debug_infinite_mana" not in st.session_state:
        st.session_state.debug_infinite_mana = False
    if "debug_unlock_all" not in st.session_state:
        st.session_state.debug_unlock_all = False
    if "debug_placeholder_gif" not in st.session_state:
        st.session_state.debug_placeholder_gif = False
    if "pending_action_json" not in st.session_state:
        st.session_state.pending_action_json = ""
    if "gif_optimize" not in st.session_state:
        st.session_state.gif_optimize = True
    if "gif_size" not in st.session_state:
        st.session_state.gif_size = (256, 256)
    if "gif_colors" not in st.session_state:
        st.session_state.gif_colors = 128
    if "gif_step" not in st.session_state:
        st.session_state.gif_step = 2

def start_battle(stage_id: int):
    raw_cards = load_raw_cards()
    player_cards_map = {c["card_id"]: CardDefinition.from_dict(c) for c in raw_cards}
    enemy_cards_map = {c["card_id"]: c for c in load_enemy_cards()}

    stages_map = {s["id"]: s for s in load_stages()}
    stage_info = stages_map.get(stage_id, DEFAULT_STAGES[0])

    deck_ids = st.session_state.deck if st.session_state.deck else build_default_deck(raw_cards, 20)

    w, h = st.session_state.get("gif_size", (256, 256))
    loader = get_asset_loader(
        optimize_enabled=st.session_state.get("gif_optimize", True),
        target_size=(w, h),
        max_colors=st.session_state.get("gif_colors", 128),
        frame_step=st.session_state.get("gif_step", 2),
    )
    engine = BattleEngine(
        asset_loader=loader,
        use_placeholder_gif=st.session_state.debug_placeholder_gif,
    )

    enemy_deck_ids, enemy_card_defs, enemy_image_map = build_enemy_deck_entries(
        stage_info=stage_info,
        enemy_cards_map=enemy_cards_map,
        fallback_cards_map=player_cards_map,
        loader=loader,
    )
    combined_cards_map = {**player_cards_map, **enemy_card_defs}

    battle_state = engine.create_battle(
        stage_info=stage_info,
        player_deck_ids=deck_ids,
        cards_map=combined_cards_map,
        infinite_mana=st.session_state.debug_infinite_mana,
        enemy_deck_ids=enemy_deck_ids if enemy_deck_ids else None,
    )

    def attach_enemy_jpg(unit_or_card: dict | None) -> dict | None:
        if not unit_or_card:
            return unit_or_card
        cid = unit_or_card.get("card_id", "")
        if cid in enemy_image_map and enemy_image_map[cid]:
            unit_or_card["card_image_data"] = enemy_image_map[cid]
        return unit_or_card

    battle_state["enemy_hand"] = [attach_enemy_jpg(c) for c in battle_state.get("enemy_hand", [])]
    battle_state["enemy_deck"] = [attach_enemy_jpg(c) for c in battle_state.get("enemy_deck", [])]
    battle_state["enemy_field"] = [attach_enemy_jpg(u) for u in battle_state.get("enemy_field", [])]

    battle_state["player_image_data"] = loader.get_player_image("player.jpg")
    battle_state["enemy_image_data"] = loader.get_enemy_image(
        stage_info["id"], stage_info.get("image")
    )

    st.session_state.battle = battle_state
    st.session_state.screen = "BATTLE"

def process_player_action(action_data: dict):
    b = st.session_state.get("battle")
    if not b or b.get("winner"):
        return

    raw_cards = load_raw_cards()
    cards_map = {c["card_id"]: CardDefinition.from_dict(c) for c in raw_cards}
    loader = get_asset_loader(
        optimize_enabled=st.session_state.gif_optimize,
        target_size=st.session_state.gif_size,
        max_colors=st.session_state.gif_colors,
        frame_step=st.session_state.gif_step,
    )
    engine = BattleEngine(
        asset_loader=loader,
        use_placeholder_gif=st.session_state.debug_placeholder_gif,
    )

    # 攻撃時のアクションGIFデータをVFXペイロードに付与
    if action_data.get("action") == "ATTACK":
        src_idx = action_data.get("src_idx")
        attacker = b["player_field"][src_idx] if isinstance(src_idx, int) and 0 <= src_idx < 4 else None
        action_gif_data = None
        action_icon = "💥"
        if attacker:
            card_def = cards_map.get(attacker["card_id"])
            if card_def:
                action_gif_data = loader.get_action_gif(
                    card_def.gif_action,
                    use_placeholder=st.session_state.debug_placeholder_gif,
                )
            el_info = ELEMENTS.get(attacker["element"])
            if el_info:
                action_icon = el_info["icon"]

        updated = engine.apply_action(b, action_data, infinite_mana=st.session_state.debug_infinite_mana)
        if updated.get("vfx") and updated["vfx"].get("type") == "HIT":
            updated["vfx"]["action_gif_data"] = action_gif_data
            updated["vfx"]["action_icon"] = action_icon
        st.session_state.battle = updated
    else:
        st.session_state.battle = engine.apply_action(
            b, action_data, infinite_mana=st.session_state.debug_infinite_mana
        )

    winner = st.session_state.battle.get("winner")
    if winner == "PLAYER":
        st.session_state.unlocked_stage = max(
            st.session_state.unlocked_stage,
            st.session_state.battle["stage"]["id"] + 1,
        )
        st.session_state.screen = "RESULT"
    elif winner == "ENEMY":
        st.session_state.screen = "RESULT"


def render_sidebar():
    with st.sidebar:
        st.header("🛠️ デバッグ・画像設定")
        st.session_state.debug_unlock_all = st.checkbox(
            "全10ステージ解放", value=st.session_state.debug_unlock_all
        )
        st.session_state.debug_infinite_mana = st.checkbox(
            "マナ無限（コスト0）", value=st.session_state.debug_infinite_mana
        )
        st.session_state.debug_placeholder_gif = st.checkbox(
            "GIF未読込表示切替（プレースホルダー）", value=st.session_state.debug_placeholder_gif
        )

        st.markdown("---")
        st.subheader("🎞️ GIF自動軽量化")
        st.session_state.gif_optimize = st.checkbox(
            "自動軽量化を有効にする", value=st.session_state.gif_optimize
        )
        size_label = st.selectbox(
            "リサイズ解像度",
            options=["256x256 (正方形)", "300x200 (横長)", "192x192 (超軽量)"],
            index=0,
        )
        size_map = {
            "256x256 (正方形)": (256, 256),
            "300x200 (横長)": (300, 200),
            "192x192 (超軽量)": (192, 192),
        }
        st.session_state.gif_size = size_map[size_label]
        st.session_state.gif_colors = st.select_slider(
            "色数制限", options=[64, 128, 256], value=st.session_state.gif_colors
        )
        st.session_state.gif_step = st.select_slider(
            "フレーム間引き（1=全フレーム, 2=半分）", options=[1, 2, 3], value=st.session_state.gif_step
        )

        st.markdown("---")
        if st.button("タイトルへ戻る", use_container_width=True):
            st.session_state.screen = "TITLE"
            st.rerun()

def render_title():
    st.markdown(
        "<h1 style='text-align:center; margin-top:40px;'>⚔️ エレメント・デュエル</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align:center; color:#94a3b8;'>7属性の精霊・モンスター・兵器を操り、全10ステージの覇者を目指せ</p>",
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🔥 ステージ選択へ", type="primary", use_container_width=True):
            st.session_state.screen = "STAGE_SELECT"
            st.rerun()
        if st.button("🃏 デッキ編成", use_container_width=True):
            st.session_state.screen = "DECK_BUILD"
            st.rerun()

def _format_element_label(el_key: str) -> str:
    info = ELEMENTS.get(el_key, {})
    icon = info.get("icon", "✨")
    name = info.get("name", el_key)
    return f"{icon} **{name}**"


def render_game_guide() -> None:
    """ELEMENTS 辞書などの既存設定と連動したプレイガイドを画面下部に表示"""
    st.markdown("---")
    with st.expander("📖 はじめてのプレイガイド（基本操作・デッキ構築・属性相性・召喚効果）", expanded=True):
        tab_rule, tab_deck, tab_elem, tab_eff = st.tabs([
            "🎮 基本操作・バトルルール",
            "🃏 デッキ構築のコツ",
            "🔥 属性相性（7属性）",
            "✨ 召喚時効果・防御ルール",
        ])

        with tab_rule:
            st.markdown(
                """
                1. **カード召喚（手札 → 味方フィールド）**
                   * 手札のカードをクリック（またはドラッグ）し、味方フィールドの空きスロット（4枠）へ配置します。
                   * 召喚にはカード左上の **💎マナ** を消費します（毎ターン最大マナが1ずつ増加、最大10）。
                2. **ユニット攻撃（召喚直後から攻撃可能）**
                   * 青枠で光っている味方ユニットをクリック（またはドラッグ＆ドロップ）し、攻撃対象を選びます。
                   * **🛡️ フィールド優先ルール：** 相手フィールドにカードが残っている間は、**敵リーダー（ステージボス）へ直接攻撃できません**。先にフィールドの敵カードを倒しましょう（敵AIも同様に味方フィールドのカードを優先して攻撃します）。
                3. **ターン終了**
                   * 行動を終えたら **「ターン終了 ⏭️」** を押すと、敵AIの召喚・攻撃を経て次のターンへ進みます。
                """
            )

        with tab_deck:
            st.markdown(
                """
                * **デッキ編成枚数：** 最大 **20枚** まで編成できます（タイトルまたは編成画面から調整可能）。
                * **コスト配分の目安：**
                  * **低コスト（1〜2）：** 序盤から展開して盤面を取り、リーダーへの直接攻撃を防ぐ壁役になります。
                  * **中コスト（3〜4）：** 主力アタッカーや回復・シールド持ちを組み合わせて戦線を維持しましょう。
                  * **高コスト（5〜7）：** 全体攻撃や全体バフで盤面を一気に有利にする切り札になります。
                * **属性を分散させる：** ステージごとに敵の得意属性が異なるため、複数の属性を混ぜておくと有利を取りやすくなります。
                """
            )

        with tab_elem:
            st.markdown("有利属性で攻撃すると **1.5倍（WEAK!）**、不利属性だと **0.75倍（RESIST）** になります。")
            cycle_items: list[str] = []
            for key, info in ELEMENTS.items():
                strong_key = info.get("strong")
                if strong_key and strong_key in ELEMENTS and strong_key != key:
                    cycle_items.append(
                        f"{_format_element_label(key)} ＞ {_format_element_label(strong_key)}"
                    )
            if cycle_items:
                st.markdown("**基本の有利関係（1.5倍）**")
                for line in cycle_items:
                    st.markdown(f"* {line}")

            if "light" in ELEMENTS and "dark" in ELEMENTS:
                st.markdown(
                    f"* **相互有利：** {_format_element_label('light')} ⇔ {_format_element_label('dark')}（互いに1.5倍のダメージ）"
                )

        with tab_eff:
            st.markdown(
                """
                カードをフィールドに召喚した瞬間、カードごとの副次効果が発動します。
                * **💚 回復（HEAL_LEADER）：** 自分のリーダーHPを回復します。
                * **🛡️ シールド（SHIELD_LEADER）：** リーダーにシールドを付与し、直接攻撃のダメージを肩代わりします。
                * **⬆️ 全体バフ（BUFF_ALL）：** 味方フィールドにいる生存ユニット全体の攻撃力・HPを強化します。
                * **💥 全体攻撃（AOE_ENEMY）：** 相手フィールドにいる生存ユニット全体にまとめてダメージを与えます。
                """
            )
def render_stage_select():
    st.subheader("🗺️ ステージ選択（全10ステージ）")
    stages = load_stages()

    cols = st.columns(2)
    for idx, stage in enumerate(stages):
        with cols[idx % 2]:
            label = f"Stage {stage['id']}: {stage['name']}（主軸: {stage['theme']} / HP: {stage['hp']}）"
            if st.button(
                f"⚔️ {label}",
                use_container_width=True,
                key=f"stage_btn_{stage['id']}",
            ):
                st.session_state.selected_stage = stage["id"]
                start_battle(stage["id"])
                st.rerun()
            if stage.get("passive_desc"):
                st.caption(stage["passive_desc"])

    render_game_guide()

    if st.button("← タイトルへ戻る"):
        st.session_state.screen = "TITLE"
        st.rerun()


def render_deck_build():
    st.subheader("🃏 デッキ編成（全7属性から20枚選択）")
    raw_cards = load_raw_cards()
    cards_by_id = {c["card_id"]: c for c in raw_cards}
    loader = get_asset_loader(
        optimize_enabled=st.session_state.gif_optimize,
        target_size=st.session_state.gif_size,
        max_colors=st.session_state.gif_colors,
        frame_step=st.session_state.gif_step,
    )

    selected_el = st.selectbox(
        "属性フィルター",
        options=["all"] + list(ELEMENTS.keys()),
        format_func=lambda x: "すべて" if x == "all" else f"{ELEMENTS[x]['icon']} {ELEMENTS[x]['name']}",
    )

    c_info, c_auto, c_clear = st.columns([2, 1, 1])
    with c_info:
        st.info(f"現在のデッキ枚数: {len(st.session_state.deck)} / 20 枚")
    with c_auto:
        if st.button("✨ 7属性バランス編成", use_container_width=True):
            st.session_state.deck = build_default_deck(raw_cards, 20)
            st.rerun()
    with c_clear:
        if st.button("🗑️ クリア", use_container_width=True):
            st.session_state.deck = []
            st.rerun()

    filtered = [c for c in raw_cards if selected_el == "all" or c["element"] == selected_el]
    cols = st.columns(4)
    for i, c in enumerate(filtered):
        el = ELEMENTS.get(c["element"], {"icon": "✨", "name": c["element"]})
        idle_gif = loader.get_idle_gif(c.get("gif_idle", ""), use_placeholder=st.session_state.debug_placeholder_gif)
        with cols[i % 4]:
            if idle_gif:
                st.image(idle_gif, use_container_width=True)
            st.markdown(f"**{el['icon']} {c['name']}** (💎{c['cost']})")
            st.caption(f"⚔️{c['attack']} / ❤️{c['hp']} | {c.get('ability_desc', '')}")
            if st.button("＋ 追加", key=f"add_{c['card_id']}", disabled=len(st.session_state.deck) >= 20, use_container_width=True):
                st.session_state.deck.append(c["card_id"])
                st.rerun()

    if st.session_state.deck:
        st.markdown("---")
        st.markdown("**現在のデッキ一覧（クリックで1枚削除）**")
        deck_cols = st.columns(5)
        for idx, cid in enumerate(st.session_state.deck):
            c = cards_by_id.get(cid)
            if not c:
                continue
            el = ELEMENTS.get(c["element"], {"icon": "✨"})
            with deck_cols[idx % 5]:
                if st.button(f"{el['icon']} {c['name']} (💎{c['cost']})", key=f"rm_{idx}_{cid}", use_container_width=True):
                    st.session_state.deck.pop(idx)
                    st.rerun()

    st.markdown("---")
    if st.button("← タイトルへ戻る"):
        st.session_state.screen = "TITLE"
        st.rerun()


def render_battle():
    html_path = Path("frontend/battle_board.html")
    if not html_path.exists():
        st.error("frontend/battle_board.html が見つかりません。")
        return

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
    b_dbg = st.session_state.get("battle") or {}
    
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
