"""Run against a compatible upstream checkout named by POKELDN_SOURCE."""
import json
import os
from pathlib import Path
import re
import string
import subprocess
import sys
import tomllib
import zipfile

import pytest

PACK = Path(__file__).resolve().parents[1]
APP = Path(os.environ["POKELDN_SOURCE"]).resolve()
sys.path.insert(0, str(APP))

from pokeldn import plugins, pokemon
from pokeldn.app import i18n, paths, plugin_store, settings
from scripts.check_language_pack import check, help_keys

HAN = re.compile(r"[\u3400-\u9fff]")
ENGLISH = tomllib.loads((APP / "pokeldn/app/data/strings.en.toml").read_text(encoding="utf-8"))


@pytest.fixture
def installed(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA", tmp_path / "app-data")
    monkeypatch.setattr(settings, "PATH", paths.DATA / "settings.json")
    monkeypatch.setenv("POKELDN_PLUGINS", "")
    monkeypatch.setattr(plugins.metadata, "entry_points", lambda **kw: [])
    package = plugin_store.pack(str(PACK), str(tmp_path / "language.pokeplugin"))
    plugin_store.install(package)
    selected = settings.Settings(plugins=[package.id], app_language=package.id)
    selected.save()
    plugins._reset()
    i18n.select(package.id)
    assert i18n.locale() == "zh-Hans"
    yield package
    i18n.select()
    plugins._reset()


def test_serial_speed_options_and_recovery(installed):
    from pokeldn.app.failure import Watch

    assert i18n.t("settings.115200_no_speed_switch", "") == "115200（不切换速率）"
    hint = i18n.t("settings.serial_speed_help", "")
    assert all(word in hint for word in ("自动", "921600", "macOS", "CH340", "115200"))
    watch = Watch(linking=True)
    watch.line("RadioError: board did not answer after switching from 115200 to 921600 baud")
    assert watch.cause.action == "settings"
    assert "“设置”→“高级设置”→“串口波特率”" in watch.cause.text
    assert "“自动”或 115200" in watch.cause.text and "重新连接" in watch.cause.text


def test_queues_offer_and_saved_gift(installed):
    from pokeldn.app.failure import Watch

    assert i18n.t("pokemon.clear_all", "") == "全部清空"
    assert "所有交换" in i18n.t("pokemon.clear_trades", "")
    assert "所有礼物" in i18n.t("event_gifts.clear_gifts", "")
    assert i18n.t("gts.take_it_back", "") == "撤回报价"
    assert "返回银行" in i18n.t("gts.taken_back", "")
    watch = Watch(linking=False)
    watch.line("saved on the board: test")
    assert watch.saved and "USB 充电器" in i18n.t("games.gift_saved_hint", "")
    for key in ENGLISH:
        if key.startswith("catalog.start_saves_the_gift_on_the_board"):
            assert "不会删除" in i18n.t(key, "")


def test_incomplete_install_recovery(installed):
    from pokeldn.app.failure import Watch

    for line in ("missing dep for host mode", "missing dep for live mode",
                 "No module named 'zstandard'", "No module named 'trio'",
                 "DLL load failed while importing", "Cannot load native module 'Crypto.Util'"):
        watch = Watch(linking=True)
        watch.line(line)
        verdict = watch.verdict(1, stopped=False)
        assert verdict and not verdict.retry
        assert all(word in verdict.text for word in ("缺失", "被拦截", "重新下载", "完整解压", "杀毒软件"))


def test_current_upstream_catalog_has_no_missing_or_stale_resources():
    assert plugins.compatibility((1, 9))[0] == "ok"
    assert check(PACK) == {"missing strings": [], "unknown strings": [], "placeholders differ": [],
                           "missing help": [], "unknown help": []}


def test_english_source_contract_catches_changed_help_as_well_as_new_keys():
    snapshot = json.loads((PACK / "tests/upstream_sources.json").read_text(encoding="utf-8"))
    assert snapshot["strings"] == ENGLISH
    assert snapshot["help"] == help_keys()


def test_installable_archive_is_data_only_in_the_19_format(installed):
    assert not installed.findings
    with zipfile.ZipFile(installed.source) as archive:
        names = set(archive.namelist())
        assert {"plugin.toml", "strings.toml", "messages.toml", "templates.toml", "terms.toml", "help.toml"} <= names
        assert not any(name.startswith(("tests/", "locales/")) or name.endswith((".py", ".pyc")) for name in names)
        manifest = tomllib.loads(archive.read("plugin.toml").decode())
        assert manifest["api"] == "1.9" and "localization_format" not in manifest
    assert i18n.t("main.games_d9dae7", "Games") == "游戏"
    i18n.select()
    assert i18n.t("main.games_d9dae7", "Games") == "Games"


@pytest.mark.parametrize("language", ["community-zh-hans", ""])
def test_every_interface_template_formats_in_chinese_and_english(installed, language):
    targets = tomllib.loads((PACK / "strings.toml").read_text(encoding="utf-8"))
    i18n.select(language)
    for key, english in ENGLISH.items():
        fields = list(string.Formatter().parse(english))
        params = {name: 1234 if spec and spec[-1:] != "s" else "PLAYER {braces} C:/Save/00123456"
                  for _, name, spec, _ in fields if name is not None}
        if key == "plugins.source_count":
            params = {"value0": 2, "value1": "s"}
        elif key == "plugins.source_added":
            params = {"value0": "Source", "value1": 2, "value2": "s"}
        elif key == "plugins.tool_d0d814":
            params = {"value0": "demo", "value1": 2, "value2": "s"}
        shown = i18n.t(key, english, **params)
        if language:
            assert shown == targets[key].format(**params), key
        else:
            assert shown == english.format(**params) and not HAN.search(shown), (key, shown)


def test_english_plural_suffix_does_not_leak_into_chinese(installed):
    for count, suffix in ((1, ""), (2, "s")):
        assert i18n.t("plugins.source_count", ENGLISH["plugins.source_count"], value0=count, value1=suffix) == f"{count} 个插件"
        shown = i18n.t("gts.open_until_offer_answered_3c9d1f", ENGLISH["gts.open_until_offer_answered_3c9d1f"],
                       value0="2026-10-26", value1=count, value2=suffix)
        assert shown == f"开放至 2026-10-26；已回应 {count} 份交换提议。"


def test_dynamic_templates_do_not_shadow_other_templates_or_translate_literal_fields(installed):
    templates = tomllib.loads((PACK / "templates.toml").read_text(encoding="utf-8"))
    for source, target in templates.items():
        params = {name: "SENTINEL_" + name + "_{braces}_C:/Save/00123456"
                  for _, name, _, _ in string.Formatter().parse(source) if name is not None}
        assert i18n.message(source.format(**params)) == target.format(**params), source


def test_advanced_help_is_tool_specific_and_complete(installed):
    resources = tomllib.loads((PACK / "help.toml").read_text(encoding="utf-8"))
    for key, source in help_keys().items():
        tool, option = key.split(":", 1)
        assert i18n.help_text(tool, option, source) == resources[key]
    assert "训练家" in i18n.help_text("frlg-trade-host", "--language", "missing")
    assert "40040" in i18n.help_text("swsh-join", "--ladder-refresh", "missing")


def test_gift_and_event_metadata_and_cjk_tooltips(installed):
    from gui.localization import translate
    from pokeldn.app.gift_builder import module
    from pokeldn.swsh import events
    for game in ("frlg", "rse", "swsh"):
        for preset in module(game).PRESETS:
            for attr in ("label", "group", "summary", "when"):
                value = getattr(preset, attr, "")
                if value and re.search("[A-Za-z]", value):
                    assert HAN.search(translate(value)), (game, preset.key, attr, value)
            for boost in getattr(preset, "members", ()):
                for attr in ("label", "summary"):
                    value = getattr(boost, attr, "")
                    if value and re.search("[A-Za-z]", value):
                        assert HAN.search(translate(value)), (game, boost.key, attr, value)
                        assert "Turns off any game boost" not in translate(value), (boost.key, value)
    for card in events.load():
        assert HAN.search(translate(card["label"])), card["key"]
    assert translate("Item") == "道具" and translate("Egg") == "蛋"
    text = "Turns off any game boost that is on."
    assert HAN.search(translate(text)) and "Turns off" not in translate(text)
    from gui import theme
    style = theme.app_theme().tooltip_theme.text_style
    assert style.font_family == "Noto Sans CJK SC" and theme.CJK_FONT in style.font_family_fallback


def test_real_pkhex_names_follow_display_language_without_changing_ids(installed):
    from gui.localization import SERVICE, summary_text, summary_lines
    checks = {"national": (25, "皮卡丘"), "moves": (94, "精神强念"), "abilities": (1, "恶臭"),
              "types": (0, "一般"), "natures": (0, "勤奋"), "balls": (4, "精灵球")}
    for kind, (identity, expected) in checks.items():
        table = {entry["id"]: entry["name"] for entry in SERVICE.names("sv", kind)}
        assert table[identity] == expected, (kind, table.get(identity))
    assert {entry["id"]: entry["name"] for entry in pokemon.SERVICE.names("sv", "moves")}[94] == "Psychic"
    literal = "'旅人 {species} C:/Save/00012345'"
    assert summary_text("Maushold-Four") == "一家鼠（四只家庭）"
    assert summary_text("Maushold-Three") == "一家鼠（三只家庭）"
    shown = summary_text("Pikachu · Lv. 5 · shiny · " + literal)
    assert "皮卡丘" in shown and "异色" in shown and literal in shown
    head, rest = summary_lines("Pikachu · Lv. 5 · shiny · alpha · " + literal)
    assert "头目" in head and literal in rest
    assert i18n.message("Gives an Egg containing Pikachu.") == "赠送皮卡丘的蛋。"


def test_encounter_context_does_not_override_identically_named_types_or_abilities(installed):
    from gui.localization import SERVICE, translate
    from gui.views.pokemon import encounter_label
    assert translate("Normal") == "一般"
    assert translate("Grass") == "草"
    assert translate("Static") == "静电"
    trainer = {"ot": "POKELDN", "tid": 12345, "sid": 54321, "language": 2, "gender": 0}
    for game in ("frlg", "lgpe", "swsh", "bdsp", "pla", "sv", "za"):
        english = pokemon.SERVICE.encounters(game, 25, trainer)
        shown = SERVICE.encounters(game, 25, trainer)
        assert [e["key"] for e in shown] == [e["key"] for e in english]
        for entry in shown:
            label = encounter_label(entry, True)
            assert not any(word in label for word in ("Wild Encounter", "Static Encounter", "Event Gift", "Stock Raid", "Scarlet", "FireRed")), label
    source = "Wild Encounter (SW) [HiddenMain] - Normal"
    assert "晴天" in translate(source)
    assert "固定遭遇" == translate("Static Encounter")
    i18n.select()
    assert translate(source) == source and translate("Static") == "Static"


def test_wild_mark_names_and_return_trade_card_are_localized_without_changing_ids(installed):
    from gui.localization import SERVICE, translate
    from pokeldn import trade_back
    request = {"cmd": "wild_species", "game": "sv", "species": 25, "form": 0}
    english = pokemon.SERVICE._ask(request)["marks"]
    chinese = SERVICE._ask(request)["marks"]
    assert len(chinese) == 42
    assert [m["id"] for m in english] == [m["id"] for m in chinese]
    assert all(HAN.search(m["name"]) for m in chinese)
    assert not any(HAN.search(m["name"]) for m in english)
    assert 58 in {m["id"] for m in chinese}
    assert translate(trade_back.CARD_TITLE) == "交换后送回"
    assert "再次交换" in translate(trade_back.CARD_LINE)
    i18n.select()
    assert translate(trade_back.CARD_LINE) == trade_back.CARD_LINE


def test_version_trainer_labels_change_language_but_selected_trainer_stays_the_same(tmp_path):
    code = '''
import json, os
from pokeldn.app import i18n
i18n.select(os.environ["TEST_PACK"])
from gui.views.settings import TRAINER_GAMES
from pokeldn.app.settings import Settings
selected = Settings(tid=12345, sid=54321, per_game_trainer=True, game_trainers={"firered":{"ot":"RED"},"leafgreen":{"ot":"GREEN"}}, played={"frlg":"leafgreen"})
print(json.dumps({"choices":TRAINER_GAMES, "picked":selected.version("frlg"), "split":selected.split("frlg"), "trainer":selected.trainer("frlg")}, ensure_ascii=False))
'''
    results = []
    for pack in ("", "community-zh-hans"):
        environment = dict(os.environ, PYTHONPATH=str(APP), PYTHONIOENCODING="utf-8", TEST_PACK=pack,
                           POKELDN_PLUGINS=str(PACK), POKELDN_DATA=str(tmp_path / (pack or "english")))
        result = subprocess.run([sys.executable, "-c", code], cwd=APP, env=environment,
                                capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert result.returncode == 0, result.stderr
        results.append(json.loads(result.stdout))
    assert [key for key, _ in results[0]["choices"]] == [key for key, _ in results[1]["choices"]]
    assert not any(HAN.search(label) for _, label in results[0]["choices"])
    assert all(HAN.search(label) for _, label in results[1]["choices"])
    for result in results:
        assert result["picked"] == "leafgreen" and result["split"]
        assert result["trainer"]["ot"] == "GREEN"
    assert results[0]["trainer"] == results[1]["trainer"]


def test_custom_firered_giver_and_location_summaries_translate_nested_module_values(installed):
    from gui.localization import gift_description
    from pokeldn.frlg.gift import builder
    for giver, _, _, *_ in builder.GIVERS:
        state = builder.blank()
        state["giver"] = giver
        when, lines = gift_description("frlg", state, lambda kind, number: "皮卡丘" if kind == "species" else "大师球")
        assert HAN.search(when) and not re.search("[A-Za-z]", when.replace("NPC", "")), when
        assert not any("the delivery man" in line or "talks to mom" in line or "pallet town" in line for line in lines), lines


def test_restarted_offer_screen_is_searchable_in_hardware_guide(installed):
    from gui.views import docs
    page = docs.Page("hardware.md", "Hardware and setup", 1)
    assert docs.page_title(page) == "硬件与设置"
    body, _ = docs.document_body(page.file)
    assert "停止会话后再启动" in body and "HELLO" in body
    assert docs.search(docs.index([page], "指南"), "待交换的宝可梦")


def test_localized_document_titles_anchors_search_and_missing_page_fallback(installed):
    assert i18n.message("ESP32 radio") == "ESP32 无线收发设备"
    assert i18n.message("Max Raid Battles") == "极巨团体战"
    assert i18n.message("Union Circle") == "集友圈"
    assert i18n.message("Code organization") == "代码结构"
    assert i18n.message("Code signing policy") == "代码签名政策"
    assert i18n.message("Desktop builds") == "桌面版构建"
    from gui.views import docs
    from gui.views.widgets import heading_sections
    for path in (PACK / "docs").glob("*.md"):
        name = "guide" if path.name == "guide.md" else path.name
        assert docs.document_path(name) == plugins.folder() / installed.id / "docs" / path.name
        body, reference = docs.document_body(name)
        assert reference is not None
        sections = [(key, title) for key, title, _ in heading_sections(body, reference=reference) if title]
        assert len({key for key, _ in sections}) == len(sections), path.name
        assert all(re.fullmatch("[a-z0-9-]+", key) for key, _ in sections), path.name
    page = docs.Page("frlg.md", "FireRed and LeafGreen", 1)
    assert HAN.search(docs.page_title(page))
    assert docs.document_path("plugins.md") == Path(docs.DOCS) / "plugins.md"
    assert docs.document_path("rse_switch_build.md") == Path(docs.DOCS) / "rse_switch_build.md"
    assert docs.document_body("rse_switch_build.md")[1] is None
    assert docs.search(docs.index([page], "指南"), "宝可梦")


@pytest.mark.parametrize(("name", "query", "anchor"), [
    ("ai_assistants.md", "内置提示词", "resources-and-prompts"),
    ("ai_assistants.md", "逐次确认", "safety"),
    ("frlg_rom.md", "异色超梦", "shiny-shiny-press-ivs-noencounter"),
    ("pia.md", "局域网模式", "lan-mode"),
    ("frlg_archipelago.md", "模拟服务器", "components"),
    ("sv_raid.md", "速度相同", "speed-ties"),
])
def test_research_document_search_uses_localized_text_and_upstream_anchors(installed, name, query, anchor):
    from gui.views import docs
    from gui.views.widgets import heading_sections

    body, reference = docs.document_body(name)
    assert reference is not None
    assert [key for key, title, _ in heading_sections(body) if title] == [
        key for key, title, _ in heading_sections(reference) if title
    ]
    page = docs.Page(name, "English title", 1)
    assert HAN.search(docs.page_title(page))
    hits = docs.search(docs.index([page], "指南"), query)
    assert any(hit.file == name and hit.anchor == anchor for hit in hits)
    i18n.select()
    assert docs.document_body(name) == (reference, None)


def test_split_emerald_docs_keep_current_english_section_links(installed):
    from gui.views import docs
    from gui.views.widgets import heading_sections
    for name in ("rse.md", "rse_gift.md", "rse_link.md"):
        body, reference = docs.document_body(name)
        english = {key for key, title, _ in heading_sections(reference) if title}
        translated = {key for key, title, _ in heading_sections(body, reference=reference) if title}
        assert english <= translated, (name, english - translated)
    assert "五轮" in docs.document_body("rse_link.md")[0]


def test_new_legendary_boost_options_and_countdown_are_chinese(installed):
    from gui.localization import translate
    from pokeldn.frlg.gift import builder
    boost = builder.BOOST["hook-shiny-press"]
    assert translate(boost.label) == "异色传说宝可梦"
    for identity, label in builder.LEGENDARIES:
        assert HAN.search(translate(label)), label
        _, lines = boost.compose({"legendary": identity})
        assert all(HAN.search(translate(line)) for line in lines)
        assert not any(word in translate(lines[0]) for word in ("Mewtwo", "Articuno", "Zapdos", "Moltres"))
        instructions = translate(lines[1])
        if identity == "mewtwo":
            assert "自行按 A" in instructions and "不要按任何按钮" in instructions
            assert "按住 B" not in instructions
        else:
            assert "上方向键" in instructions and "按住 B" in instructions
        i18n.select()
        assert translate(lines[1]) == lines[1]
        i18n.select(installed.id)


def test_new_help_covers_rom_probe_and_emerald_five_rounds(installed):
    for tool in ("frlg-gift", "rse-gift"):
        assert "软重置" in i18n.help_text(tool, "--buffer-script", "missing")
        assert "--write-unsafe" in i18n.help_text(tool, "--rom-fold-n", "missing")
        assert "EMER" in i18n.help_text(tool, "--rom-fill-base", "missing")
    for tool in ("frlg-trade-host", "frlg-trade-online", "rse-trade-host", "rse-trade-online"):
        assert "--version emerald 时为 5 轮" in i18n.help_text(tool, "--save-rounds", "missing")


def test_activity_labels_translate_but_tool_variants_and_protocol_values_stay_identical(tmp_path):
    code = '''
import json, os
from pokeldn.app import i18n
i18n.select(os.environ["TEST_PACK"])
from pokeldn.app.catalog import GAMES, activities
labels, identities = [], []
for game in GAMES:
    labels.append(game.name)
    for activity in activities(game):
        labels.append(activity.name)
        for tool in activity.tools:
            identities.append([game.key, activity.key, tool.key, list(tool.variant), list(tool.fixed)])
            for _, axis, options in activity.axes(tool):
                labels.append(axis.label)
                labels.extend(option[1] for option in options)
print(json.dumps({"labels":labels,"identities":identities}, ensure_ascii=False))
'''
    outputs = []
    for pack in ("", "community-zh-hans"):
        environment = dict(os.environ, PYTHONPATH=str(APP), PYTHONIOENCODING="utf-8", TEST_PACK=pack,
                           POKELDN_PLUGINS=str(PACK), POKELDN_DATA=str(tmp_path / (pack or "english")))
        result = subprocess.run([sys.executable, "-c", code], cwd=APP, env=environment,
                                capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert result.returncode == 0, result.stderr
        outputs.append(json.loads(result.stdout))
    assert outputs[0]["identities"] == outputs[1]["identities"]
    assert not any(HAN.search(value) for value in outputs[0]["labels"])
    assert {"交换", "极巨大冒险", "极巨团体战", "太晶团体战", "连接方式", "pokeldn", "主持方", "游戏机"} <= set(outputs[1]["labels"])


@pytest.mark.parametrize("line, action, retry", [
    ("[esp32] The board's USB connection failed", "board", True),
    ("prod.keys has no master_key_12", "settings", False),
    ("the board could not join", "", True),
    ("Resource busy", "board", False),
])
def test_run_failure_translates_text_but_preserves_actions_and_retry(installed, line, action, retry):
    from pokeldn.app.failure import Watch
    results = []
    for language in (installed.id, ""):
        i18n.select(language)
        watch = Watch(True)
        watch.line(line)
        result = watch.verdict(1, False)
        assert (result.action, result.retry) == (action, retry)
        assert bool(HAN.search(result.text)) == bool(language)
        if "master_key_12" in line:
            assert "master_key_12" in result.text
        results.append(result.text)
    assert results[0] != results[1]


def test_selected_pack_loads_without_babel(tmp_path):
    code = '''
import importlib.abc, os, sys
class NoBabel(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "babel" or fullname.startswith("babel."):
            raise ImportError("Babel is unavailable on mobile")
sys.meta_path.insert(0, NoBabel())
from pokeldn.app import i18n
i18n.select("community-zh-hans")
assert i18n.locale() == "zh-Hans"
assert i18n.t("main.games_d9dae7", "Games") == "游戏"
from gui.localization import translate
assert translate("Item") == "道具"
'''
    environment = dict(os.environ, PYTHONPATH=str(APP), PYTHONIOENCODING="utf-8",
                       POKELDN_PLUGINS=str(PACK), POKELDN_DATA=str(tmp_path / "data"))
    result = subprocess.run([sys.executable, "-c", code], env=environment, cwd=APP,
                            capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("language", ["community-zh-hans", ""])
def test_radio_confirmation_translates_without_starting_the_test(installed, language):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from gui.localization import app_log
    from gui.views.boards import BoardView

    i18n.select(language)
    page = SimpleNamespace(show_dialog=Mock(), pop_dialog=Mock())
    view = BoardView.__new__(BoardView)
    view.app = SimpleNamespace(page=page)
    view._radio_test = Mock()
    view._radio_test_confirm(None)

    dialog = page.show_dialog.call_args.args[0]
    assert dialog.title.value == ("测试无线通信？" if language else "Test the radio?")
    lines = [control.value for control in dialog.content.controls]
    assert all(bool(HAN.search(line)) == bool(language) for line in lines)
    assert "POKELDN-TEST" in lines[2] and "60" in lines[2]
    view._radio_test.assert_not_called()

    device = "COM123 {PLAYER} C:/unchanged"
    source = f"[app] Radio test on {device}; the board may restart."
    shown = app_log(source)
    assert device in shown
    assert bool(HAN.search(shown)) == bool(language)
    if not language:
        assert shown == source


@pytest.mark.parametrize("power", [0, 20, 15, 11, 8.5])
def test_transmit_power_translation_preserves_saved_numeric_values(installed, power):
    selected = settings.load()
    selected.tx_power = power
    selected.save()
    for language in (installed.id, ""):
        i18n.select(language)
        shown = i18n.t("settings.transmit_power", ENGLISH["settings.transmit_power"])
        assert shown == ("发射功率" if language else "Transmit power")
        assert settings.load().tx_power == power


def test_non_legal_offer_keeps_its_identity_in_both_display_languages(installed, monkeypatch, tmp_path):
    from types import SimpleNamespace
    from gui.localization import SERVICE
    from gui.views.settings import SettingsView

    monkeypatch.setattr(pokemon, "POKEMON", tmp_path / "pokemon")
    monkeypatch.setattr(pokemon.SERVICE, "allow_illegal", False)
    view = SettingsView.__new__(SettingsView)
    view.app = SimpleNamespace(settings=settings.load())
    assert not view.app.settings.allow_illegal
    view._allow_illegal(True)
    assert settings.load().allow_illegal
    trainer = {"ot": "POKELDN", "tid": 12345, "sid": 54321, "language": 2, "gender": 0}

    for language, title, species in ((installed.id, "允许不合法的宝可梦", "皮卡丘"),
                                     ("", "Allow non-legal Pokemon", "Pikachu")):
        i18n.select(language)
        assert i18n.t("settings.allow_illegal", ENGLISH["settings.allow_illegal"]) == title
        info = SERVICE.make("sv", 25, trainer, level=7, nickname="KEEP-ME", options={"moves": [147]})
        assert not info["legal"] and info["species_id"] == 25
        assert info["species"] == species and info["nickname"] == "KEEP-ME"
        assert info["report"] and bool(HAN.search(info["report"])) == bool(language)


def test_simulated_gift_titles_cover_the_real_pkhex_catalog(installed):
    from gui.localization import SERVICE, translate

    titles = set()
    for game in ("lgpe", "swsh", "bdsp", "pla", "sv", "za"):
        trainer = settings.Settings(tid=12345, sid=54321).trainer(game)
        titles.update(event["title"] for event in SERVICE.gift_events(game, trainer))
    assert titles and "Happy Birthday!" in titles
    for title in titles:
        shown = translate(title)
        assert shown != title and HAN.search(shown), title
        assert not shown.endswith(" Gift"), title
    i18n.select()
    assert all(translate(title) == title for title in titles)


def test_ribbon_summary_uses_localized_names_in_the_selected_order(installed):
    from gui.localization import SERVICE, gift_description
    from pokeldn.swsh import gift_builder

    names = {entry["id"]: entry["name"] for entry in SERVICE.names("swsh", "ribbons")}
    chosen = [36, 25]
    state = {**gift_builder.blank(), "ribbons": chosen}
    _, lines = gift_description("swsh", state, lambda kind, number: names[number] if kind == "ribbons" else "皮卡丘")
    assert f"所带奖章：{names[36]}, {names[25]}。" in lines
    assert gift_builder.ribbon_list(state) == tuple(chosen)


def test_assistant_status_counts_and_permission_labels(installed):
    from types import SimpleNamespace
    from gui.views.settings import SettingsView

    assistant = SimpleNamespace(calls=0)
    view = SimpleNamespace(app=SimpleNamespace(assistant=assistant))
    assert "已就绪" in SettingsView._assistant_line(view)
    for count in (1, 17):
        assistant.calls = count
        assert SettingsView._assistant_line(view) == f"已连接 · 启动以来收到 {count} 次请求"
    assistant.client_name = "Demo"
    assistant.last_tool = "get_trainers"
    assert SettingsView._assistant_line(view) == "Demo · 已连接 · 启动以来收到 17 次请求 · get_trainers"
    assert i18n.t("assistant.wants_to", "{who} wants to", who="Demo") == "Demo 请求执行以下操作"
    assert i18n.t("assistant.deny", "Deny") == "拒绝"
    assert i18n.t("assistant.allow", "Allow") == "允许"
    assert i18n.t("assistant.allow_all", "Allow until pokeldn closes") == "允许至 pokeldn 关闭"


def test_trainer_gender_labels_use_human_terms(installed):
    assert i18n.t("settings.male_03f8c1", "Male") == "男"
    assert i18n.t("settings.female_e8cca8", "Female") == "女"


def test_unlimited_trade_and_gift_queue_counts(installed):
    from pokeldn.app.catalog import QUEUE
    assert QUEUE is None
    for key, params, expected in [
        ("bank.tool_queue_n", {"tool": "交换", "count": 8}, "交换：将 8 只加入队列"),
        ("pokemon.queued_in_order", {"value0": 7}, "已有 7 只宝可梦排队，将按以下顺序交换"),
        ("event_gifts.one_gift_queued", {}, "已将 1 份礼物加入队列"),
        ("event_gifts.n_gifts_queued_traded_in_this_order", {"value0": 9}, "已将 9 份礼物加入队列，将按以下顺序交换"),
    ]:
        assert i18n.t(key, ENGLISH[key], **params) == expected
    for name in ("guide.md", "gift_simulated.md"):
        assert "最多六只" not in (PACK / "docs" / name).read_text(encoding="utf-8")


def test_reward_finder_keeps_stars_and_count_in_chinese(installed):
    key = "reward_boss.found"
    for count, rank in [(0, "★"), (1, "★★"), (32, "★★★★★")]:
        result = i18n.t(key, ENGLISH[key], value0=count, value1=rank)
        assert result == f"{rank} 共找到 {count} 只首领。选择一只，即可主持含此奖励的团体战。"
    label = i18n.t("games.find_by_reward", ENGLISH["games.find_by_reward"])
    assert label == "按奖励查找"
    assert label in (PACK / "docs" / "guide.md").read_text(encoding="utf-8")


def test_reward_finder_filters_chinese_names_and_returns_item(installed, monkeypatch):
    from types import SimpleNamespace

    import flet as ft
    from gui.views import reward_boss

    monkeypatch.setattr(reward_boss, "NamePicker", lambda *a, **kw: SimpleNamespace(control=ft.Container()))
    monkeypatch.setattr(reward_boss, "threading", SimpleNamespace(
        Thread=lambda **kw: SimpleNamespace(start=lambda: None)))
    picked = []
    app = SimpleNamespace(page=SimpleNamespace(pop_dialog=lambda: None))
    finder = reward_boss.RewardBossFinder(app, lambda *args: picked.append(args))
    finder.names = {6: "喷火龙"}
    finder._item("795")
    finder._filter(SimpleNamespace(control=SimpleNamespace(value="喷火龙")))
    assert finder.status.value.startswith("★★★★★ 共找到 2 只首领")
    assert len(finder.list.controls) == 2
    assert finder.list.controls[0].tooltip == "掉落奖励的数量可由主机自由设置。"
    finder.list.controls[0].on_click(None)
    assert picked == [(6, 0, False, 4, None, "", 795)]
    finder._item("1129")
    assert finder.list.controls[0].tooltip == "额外奖励的数量由巢穴决定，无法更改。"
    finder._item("1606")
    assert not finder.list.controls
    assert finder.status.value == "可主持的团体战中没有能提供此道具的首领。"


def test_board_firmware_names_and_plugin_label(installed):
    for key in ("board.wireless_sticks3", "board.wireless_sticks3_summary"):
        text = i18n.t(key, ENGLISH[key])
        assert "1.14 英寸" in text
    assert "M5Stack StickS3" in text
    key = "plugins.board_firmware"
    assert i18n.t(key, ENGLISH[key], value0="Colour") == "开发板固件：Colour"


def test_swsh_gift_dates_distinguish_simulation_from_wireless():
    simulated = (PACK / "docs/gift_simulated.md").read_text(encoding="utf-8")
    wireless = (PACK / "docs/swsh_gift.md").read_text(encoding="utf-8")
    assert "2021 年 10 月 22 日" in simulated and "异色苍响" in simulated
    assert "swsh_gift.md#the-cards-date" in simulated
    assert 'id="the-cards-date"' in wireless and "游戏机的系统时钟" in wireless


def test_swsh_opening_day_in_gift_details(installed):
    from gui.views.event_gifts import origin

    trainer = {"ot": "POKELDN", "tid": 12345, "sid": 54321, "language": 2, "gender": 0}
    cards = {e["key"]: e for e in pokemon.SERVICE.gift_events("swsh", trainer)}
    for key in ("1639-888-0", "1640-889-0"):
        assert "2021年10月22日" in origin(cards[key])
    assert "2020年09月29日" in origin(cards["1627-25-1"])
    assert not cards["2001-151-0"]["date"]


@pytest.mark.parametrize("game, count, undated, earliest, latest", [
    ("lgpe", 15, {"2001-151-0"}, "2018-11-16", "2025-02-27"),
    ("bdsp", 9, set(), "2021-11-01", "2025-01-27"),
])
def test_gift_date_ranges_and_chinese_labels(installed, game, count, undated, earliest, latest):
    from datetime import date
    from gui.views.event_gifts import origin

    cards = pokemon.SERVICE.gift_events(game, settings.Settings().trainer(game))
    assert len(cards) == count
    assert {e["key"] for e in cards if not e["date"]} == undated
    days = [e["date"] for e in cards if e["date"]]
    assert (min(days), max(days)) == (earliest, latest)
    guide = (PACK / "docs/gift_simulated.md").read_text(encoding="utf-8")
    for iso in (earliest, latest):
        day = date.fromisoformat(iso)
        assert f"{day.year} 年 {day.month} 月 {day.day} 日" in guide
        card = next(e for e in cards if e["date"] == iso)
        assert day.strftime("%Y年%m月%d日") in origin(card)


def test_gift_language_restriction_keeps_card_and_translates_both_languages(installed):
    from gui.localization import translate

    for card in (1501, 1502):
        text = f"card {card} gave it in Simplified Chinese alone, never to a save in English"
        assert translate(text) == f"卡片 {card} 仅限简体中文，不支持英语存档"


def test_queued_clefairy_item(installed):
    from gui.localization import summary_text

    assert summary_text("holding Moon Stone") == "携带月之石"


@pytest.mark.parametrize("tool", ["frlg-gift", "rse-gift"])
def test_bad_apple_advanced_help(installed, tool):
    assert "bad-apple" in i18n.help_text(tool, "--gift", "")
    text = i18n.help_text(tool, "--bad-apple", "")
    assert all(word in text for word in ("Bad Apple!!", "248 KiB", "hq", "compact", "56 KiB", "妈妈", "神秘礼物", ".bada"))

def test_saved_boost_instructions_match_preset_label(installed):
    from gui.localization import translate
    from pokeldn.frlg.gift.builder import MOM_STEPS

    for prefix in ("", "These boosts are saved in your game. ", "Keep a copy of these boosts in your save. "):
        assert "由妈妈恢复增强功能" in translate(prefix + MOM_STEPS)


def test_served_raid_resources(installed):
    assert i18n.message("Tera Raid (served battle)") == "太晶团体战（全程主持）"
    assert "保持 pokeldn 运行" in i18n.message(
        "Fight on as usual. Keep pokeldn running until the raid is over: the battle runs here.")
    assert "一台游戏机" in i18n.help_text("sv-raid-host", "--raid-serve", "")
    guide = (PACK / "docs/sv_raid.md").read_text(encoding="utf-8")
    assert all(term in guide for term in ("choose(slot)", "声援", "太晶珠", "Tera Raid (served battle)"))


def test_compact_bank_navigation(installed):
    assert i18n.t("bank.pane_boxes", "") == "盒子列表"
    assert i18n.t("bank.pane_box", "") == "盒内内容"


def test_windows_adapter_picker(installed):
    assert i18n.t("ldnd.adapter_hint", "") == "选择已连接的网卡"
    assert i18n.t("ldnd.look_again", "") == "重新检测"
    assert i18n.t("ldnd.usb_id_label", "") == "USB ID"
    assert "从列表中选择网卡" in i18n.t("ldnd.problem_no_usb", "")
    message = i18n.t("ldnd.no_adapters", "")
    assert all(term in message for term in ("未检测到", "WinUSB", "重新检测", "手动输入 USB ID"))


def test_board_update_in_session(installed):
    from types import SimpleNamespace
    from gui.views.games import SessionPanel
    from pokeldn.app.catalog import GAMES

    tool = next(t for game in GAMES for t in game.tools if t.key == "sv-host")
    status = SimpleNamespace(ready=True, update="1.16.0", title="就绪")
    app = SimpleNamespace(settings=settings.Settings(), board_status=lambda: status)
    panel = SimpleNamespace(app=app, tool=tool, games=SimpleNamespace(values={}))
    assert ("update", "开发板固件有可用更新", "可以安装 1.16.0。", "board") in SessionPanel.checklist(panel)
    status.update = ""
    assert ("ok", "就绪", "", "board") in SessionPanel.checklist(panel)


def test_bundled_mod_text(installed):
    from gui.localization import translate
    from pokeldn.frlg.mods.library import bundled

    from pokeldn.app.gift_builder import modes
    for tool in ("frlg-gift", "frlg-mods", "frlg-save"):
        for _, label, _ in modes("frlg", tool):
            assert HAN.search(translate(label)), label
    mods = {key: mod.manifest for key, mod in bundled().items()}
    assert len(mods) == 12
    from pokeldn.frlg.mods.library import find
    mods["archipelago"] = find(str(APP / "pokeldn/frlg/data/mods/archipelago.pokemod")).manifest
    assert len(mods["archipelago"].options) == 13
    assert "archipelago" in i18n.help_text("frlg-mods", "--mod", "")
    for name, key, label, hint in (
        ("archipelago", "rand_starters", "随机化初始宝可梦", "大木博士"),
        ("quality-of-life", "chain", "异色连锁", "按 R"),
        ("roaming-pokemon", "chain", "异色连锁", "按 L"),
        ("kanto-3d", "no_wild", "关闭野生遭遇", "探索"),
        ("minecraft", "no_wild", "关闭野生遭遇", "建造"),
    ):
        option = next(o for o in mods[name].options if o.key == key)
        assert option.default == 0 and translate(option.label) == label
        assert hint in translate(option.help)
    assert translate(mods["survivors"].controls[1].press) == "A 或 B"
    assert "survivors" in i18n.help_text("frlg-mods", "--mod", "")
    for key, minutes in {"linux": 45, "doom": 40, "kanto-3d": 12, "bad-apple": 20}.items():
        assert mods[key].minutes == minutes
    for mod in mods.values():
        texts = [mod.summary, mod.description]
        texts.extend(control.does for control in mod.controls)
        for option in mod.options:
            texts.extend([option.label, option.group, option.help])
        for text in filter(None, texts):
            assert HAN.search(translate(text)), text


def test_mod_transfer_help(installed):
    assert "45 分钟" in i18n.help_text("frlg-gift", "--linux", "")
    for tool in ("frlg-gift", "rse-gift"):
        assert "毁灭战士" in i18n.help_text(tool, "--doom", "")
        assert "关都" in i18n.help_text(tool, "--kanto3d", "")
        assert "自制游戏" in i18n.help_text(tool, "--rom-homebrew", "")
        for flag in ("--trigger", "--linux", "--minecraft", "--roamers"):
            assert HAN.search(i18n.help_text(tool, flag, ""))
        assert "75 KiB" in i18n.help_text(tool, "--kanto3d", "")
        assert "绿宝石" in i18n.help_text(tool, "--save-restore", "")


def test_empty_macro_message(installed):
    from gui.localization import error_message
    from pokeldn.pad.macro import MacroError

    assert error_message(MacroError("the macro has no steps")) == "此宏尚未添加步骤。"


def test_atom_echo_and_check_timeout(installed):
    assert "静音" in i18n.t("board.wireless_atomecho_summary", "")
    assert "检查此宝可梦超时" in i18n.message("PKHeX could not check it (PKHeX took too long to check this Pokemon.)")


def test_mod_save_warning_and_author_change(installed):
    assert i18n.t("mods.reaches_save", ENGLISH["mods.reaches_save"]) == "此模组的代码似乎会直接写入存档内存，可能导致存档损坏。"
    unnamed = i18n.t("mods.unnamed", ENGLISH["mods.unnamed"])
    assert unnamed == "未署名的作者"
    for author in (unnamed, "小明"):
        assert i18n.t("mods.other_author", ENGLISH["mods.other_author"], value0=author) == f"当前版本的作者是{author}。"


def test_served_battle_inherited_help_uses_message_fallback(installed):
    sources = help_keys()
    for option in ("--hold-after-trade", "--keys", "--phy", "--capture", "--ip-host",
                   "--record-set", "--trade-back", "--save-shown"):
        source = sources[f"sv-raid-host:{option}"]
        assert i18n.help_text("sv-raid-battle", option, source) == i18n.help_text("sv-raid-host", option, source)
