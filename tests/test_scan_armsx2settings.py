"""ARMSX2's settings and what its Renderer tab shows of them (reap.scan.apps.armsx2settings), on made-up files."""

import re

import pytest

from reap.appdata import Key
from reap.errors import ScanError
from reap.scan.apps import armsx2settings
from reap.scan.apps.armsx2settings import BACKEND, ENGLISH, HUB, SCRUBBER, SETTINGS, STORE, TAB
from reap.scan.tree import DictTree
from tests.armsx2_tree import SETTINGS_FILES, SETTINGS_KT

FILE = "ARMSX2.xml"
SCREEN = ("All Settings", "Renderer", "Display & Resolution")
EFFECTS = ("All Settings", "Renderer", "Display Effects")
ARTWORK = ("All Settings", "Renderer", "Overlay Artwork")


def scanned(path=None, old="", new="", where=None):
    files = dict(SETTINGS_FILES)
    if path:
        assert files[path].count(old) == 1, old
        files[path] = files[path].replace(old, new)
    return armsx2settings.keys(DictTree(files).read, FILE, {} if where is None else where)


def key(name, kind, default, **shown):
    return Key(FILE, ("config.global", name), kind, default, **shown)


def test_every_setting_config_global_holds_with_what_the_renderer_tab_shows_of_it():
    assert scanned() == [
        key("achievementsEnabled", "bool", "true"),
        key("gsSplitChoice", "int", "0"),  # on another tab
        key("showOverscan", "bool", "false"),  # on no row of the tab
        key("aspectRatio", "enum", "1", values=(("0", "Stretch"), ("1", "Auto"), ("2", "4:3")), label="Display Mode", menu_path=SCREEN),
        key("customAspectRatio", "float", None),  # a default worked out in the source
        key("deinterlaceMode", "int", "7"),
        key("framerateNtsc", "float", "59.939998626708984"),
        key("renderer", "enum", "vulkan", values=(("auto", "Auto"), ("opengl", "OpenGL"), ("vulkan", "Vulkan")), label="Graphics API", menu_path=SCREEN),
        key("upscaleFloat", "enum", "1", values=(("0.5", "0.5x"), ("1", "Native"), ("2", "2x")), label="Upscale", menu_path=SCREEN),
        key("localLinkRoomCode", "string", "", secret=True),
        key("displayBilinear", "enum", "1", values=(("0", "Off"), ("1", "Smooth")), label="Display Filter", menu_path=EFFECTS),
        key("fxaa", "bool", "false", label="FXAA", menu_path=EFFECTS),
        key("overlayArt", "string", "", label="Overlay artwork", menu_path=ARTWORK),  # its choices aren't read
        key("overlayOpacity", "int", "100", label="Overlay opacity", menu_path=ARTWORK),  # shown while there is an overlay
        key("shaderChainEnabled", "bool", "false"),
        key("stretchY", "int", "100"),
        *(key(side, "int", "0") for side in ("cropLeft", "cropTop", "cropRight", "cropBottom")),
        key("displayZoom", "int", "100"),
        key("enableWideScreenPatches", "bool", "false"),
        key("autoProgressiveScan", "bool", "false"),
        key("hwAccurateAlphaTest", "bool", "false"),
    ]


def test_a_key_is_where_it_is_saved_and_where_it_is_shown():
    where = {}
    scanned(where=where)
    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:89, {TAB}:58"
    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:79, {BACKEND}:12"
    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:92" and len(where) == 24


FXAA = "s.graphics.copy(fxaa = it)"
CHANGES = "a row that names renderer, and doesn't change it in a way this scanner reads"
VALUES = "the values of renderer are given in a way this scanner doesn't read"
PART = "            OverlayArtSection(s) { apply(it) }\n"


@pytest.mark.parametrize("path, old, new, problem", [
    # how the settings are saved
    (STORE, "s.toGlobalJson().toString()", "s.toSparseJson().toString()", ": the settings aren't saved as toGlobalJson gives them, under config.global"),
    (STORE, "MainActivityRuntime.prefs.edit", "gamePrefs.edit", ": the settings aren't saved as toGlobalJson gives them, under config.global"),
    (STORE, '"config.global"', '"config.v2"', ": the settings aren't saved as toGlobalJson gives them, under config.global"),
    (SETTINGS, '{ remove("dynamicPacing") }', '{ remove("dynamicPacing") }\n        .also { it.remove("fxaa") }', ": toGlobalJson isn't toJson with names taken out"),
    (SETTINGS, "shaderChainParamsToJson(graphics.shaderChainParams))\n    }", 'shaderChainParamsToJson(graphics.shaderChainParams))\n    }.also { it.remove("fxaa") }', "toJson goes on after its braces, in a way this scanner doesn't read"),
    (SETTINGS, '{ remove("dynamicPacing") }', "{ GAME_ONLY.forEach(::remove) }", ": toGlobalJson isn't toJson with names taken out"),
    (SETTINGS, "fun toJson(): JSONObject = JSONObject().apply {", "fun toJson(): JSONObject = toJson(false).apply {", ": no fun toJson(): JSONObject = JSONObject().apply {"),
    (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        if (graphics.fxaa) put("fxaa", true)\n', "toJson saves something this scanner doesn't read"),
    (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put(FXAA, graphics.fxaa)\n', "toJson saves something this scanner doesn't read"),
    (SETTINGS, '        put("fxaa", graphics.fxaa)\n', '        put("renderer", graphics.fxaa)\n', "renderer is saved twice"),
    (SETTINGS, '"fxaa", graphics.fxaa)', '"fxaa", graphics.fxaa.not())', "fxaa is saved from graphics.fxaa.not(), which this scanner doesn't read"),
    (SETTINGS, '"framerateNtsc", output.framerateNtsc.toDouble())', '"framerateNtsc", output.framerateNtsc)', "framerateNtsc is saved from output.framerateNtsc, which this scanner doesn't read"),
    (SETTINGS, "deinterlaceMode: Int = 7", "deinterlaceMode: Int = 1 shl 3", "deinterlaceMode's default is given in a way this scanner doesn't read: 1 shl 3"),
    (SETTINGS, "= DisplaySettings()", "= DisplaySettings(showOverscan = true)", "gsSplitChoice is saved from display.gsSplitChoice, which this scanner doesn't read"),
    (SETTINGS, 'put("localLinkRoomCode", ', 'put("localLinkCode", ', ": no longer saves localLinkRoomCode, which the scanner keeps secret"),
    (SETTINGS, "        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n', "shareToken is named like a secret, and the scanner doesn't say whether it is one"),
    (SCRUBBER, '"micDevice1"', '"netplayRoom", "micDevice1"', "the bug reports leave out \"netplayRoom\", and the scanner doesn't say whether it is a secret"),
    (SCRUBBER, "= setOf(", "= PRIVATE + setOf(", ": what the bug reports leave out isn't a list this scanner reads"),
    # what the app takes for a setting its saved ones lack
    (SETTINGS, '"aspectRatio", def.output.aspectRatio)', '"aspectRatio", 2)', "aspectRatio isn't read with its own default where the settings lack it"),
    (SETTINGS, "def.output.cropTop)", "def.output.cropLeft)", "cropTop isn't read with its own default where the settings lack it"),
    (SETTINGS, 'fxaa = json.optBoolean("fxaa", def.graphics.fxaa)', "fxaa = false", "fxaa isn't read with its own default where the settings lack it"),
    (SETTINGS, "def.display.hwAccurateAlphaTest)", "true)", "hwAccurateAlphaTest isn't read with its own default where the settings lack it"),
    (SETTINGS, '"hwAat"', '"hwRov"', "hwAccurateAlphaTest isn't read with its own default where the settings lack it"),
    (SETTINGS, "val def = Settings()", "val def = shipped()", ": fromJson doesn't start from Settings(), so what the app takes for a setting it lacks isn't known"),
    (SETTINGS, "fun fromJson(json: JSONObject): Settings {", "fun fromSaved(json: JSONObject): Settings {", ": fromJson doesn't start from Settings(), so what the app takes for a setting it lacks isn't known"),
    # the tab, its sections and its parts
    (HUB, '    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),\n', '    SettingsGroup("tab.video", SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b")),\n', ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, '"tab.renderer", "b"),\n)', '"tab.renderer", "b"),\n).map { it.short() }', ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (ENGLISH, "LSFG_EN + PAUSE_EN", "LSFG_EN + PAUSE_EN + SHORT_EN", ": the English texts aren't the maps BASE_EN, LSFG_EN and PAUSE_EN, so a label may be another"),
    (ENGLISH, '"Overlay opacity",\n)', '"Overlay opacity",\n) + GRAPHICS_EN', ": the English texts aren't the maps BASE_EN, LSFG_EN and PAUSE_EN, so a label may be another"),
    (HUB, 'str("hub.title")', "settingsTitle()", ": the settings' title is there 0 times, not once"),
    (HUB, "?: it }", "?: it }?.trim()", ": the settings' title is there 0 times, not once"),
    # the tabs a scope leaves out, which might be this one
    (HUB, "it.category == SettingsCategory.General", "it.category == SettingsCategory.Graphics", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, "listOf(SettingsCategory.Info, SettingsCategory.Patches)", "listOf(SettingsCategory.Info, SettingsCategory.Graphics)", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, "it.category == SettingsCategory.General", "it.category != SettingsCategory.General", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, "(gameSpecific && it.category == SettingsCategory.General)", "it.isHidden()", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, "SettingsCategory.Patches))\n}\n", "SettingsCategory.Patches))\n} - hidden\n", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (TAB, "fun RendererTab(", "fun RenderTab(", ": no RendererTab"),
    (TAB, 'CollapsibleSection(str("renderer.section.displayEffects"))', 'CollapsibleSection("displayEffects")', 'a label this scanner doesn\'t read: "displayEffects"'),
    (TAB, "            ToggleRow(\n", "            hdrRows(s)\n            ToggleRow(\n", "the Renderer tab shows hdrRows, which this scanner doesn't read"),
    (TAB, "            SettingsDivider()\n", '            GroupTitle(str("renderer.section.overlayArt"))\n', "the Renderer tab shows GroupTitle, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            Box(Modifier.toggleable(s.display.showOverscan) { save(s.withOverscan(it)) })\n            ToggleRow(\n", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
    (BACKEND, "    if (settings", "    Box(Modifier.clickable { save(d.copy(\n        showOverscan = true,\n    )) })\n    if (settings", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
    # a row
    (TAB, "            ToggleRow(\n", "            if (tv) ToggleRow(\n", "ToggleRow may not be there: it isn't straight in its section"),
    (TAB, PART, f"            ShaderChainSection(on) {{\n    {PART}            }}\n", "OverlayArtSection may not be there: it isn't straight in its section"),  # which may not show its block
    (TAB, 'str("renderer.section.displayEffects"))', 'str("renderer.section.displayEffects"), enabled = false)', "a section is given enabled, which this scanner doesn't read"),
    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if(tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it isn't straight in its section"),
    (BACKEND, "    val settings = state.value\n", "    val settings = state.value ?: return\n", "SegmentedRow may not be there: the return of line "),
    (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa,\n                isAdreno,\n", "fxaa's row is given isAdreno, which this scanner doesn't read"),
    (TAB, 'field = "fxaa"', 'field = "smaa"', "a row that names smaa, and doesn't change it in a way this scanner reads"),
    (TAB, FXAA, "s.graphics.copy(shaderChainEnabled = it)", "a row that names fxaa, and doesn't change it in a way this scanner reads"),
    (TAB, FXAA, "s.graphics.copy(fxaa = !it)", "a switch that shows or saves something other than fxaa itself"),
    (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa && s.output.hdr,\n", "a switch that shows or saves something other than fxaa itself"),
    (TAB, 'field = "overlayOpacity",\n            onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) }', f'field = "fxaa",\n            onChange = {{ apply(s.copy(graphics = {FXAA})) }}', "a second row for fxaa, after "),
    (ENGLISH, '"All Settings",\n)', '"All Settings",\n) + hubTexts()', ": the English texts aren't the maps BASE_EN, LSFG_EN and PAUSE_EN, so a label may be another"),
    (ENGLISH, '"All Settings",\n)', '"All Settings",\n    "renderer.fxaa.label" to "Fast AA",\n)', "renderer.fxaa.label has more than one text"),
    (ENGLISH, '"renderer.fxaa.label" to "FXAA"', '"renderer.fxaa.label" to "FXAA \\u2122"', 'a label this scanner doesn\'t read: str("renderer.fxaa.label")'),
    (ENGLISH, '    "tab.app" to "App",\n', '    "tab.app" to "App",\n    "renderer.fxaa.label" to\n        "Fast AA",\n', "renderer.fxaa.label has more than one text"),
    (TAB, 'str("renderer.fxaa.label")', 'str("renderer.fxaa.label") + suffix', 'a label this scanner doesn\'t read: str("renderer.fxaa.label") + suffix'),
    # its values
    (TAB, 'listOf(str("common.off"), "Smooth")', 'listOf("common.off", "Smooth")', 'a label this scanner doesn\'t read: "common.off"'),
    (TAB, "copy(displayBilinear = it))) }", "copy(displayBilinear = it))); if (it == 1) apply(s.copy(graphics = s.graphics.copy(fxaa = true, displayBilinear = 2))) }", "the values of displayBilinear are given in a way this scanner doesn't read"),
    (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "copy(aspectRatio = it)", "copy(aspectRatio = it + 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 2) - 1", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, '+ str("renderer.upscale.custom")', '+ str("renderer.upscale.custom") + more', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(DOUBLE, "2x")', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(2.0f, "2x").hidden()', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, ".coerceAtLeast(0)", ".coerceAtLeast(0) + 1", "the values of renderer are given in a way this scanner doesn't read"),
    (TAB, "UPSCALE_OPTIONS[index].value", "UPSCALE_OPTIONS[index].value / 2", "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, 'listOf("auto", "opengl", "vulkan")', 'listOf("auto", "vulkan")', "the values of renderer are given in a way this scanner doesn't read"),
    (BACKEND, 'listOf("auto", ', 'listOf(RENDERER_AUTO, ', "the values of renderer are given in a way this scanner doesn't read"),
    # the place that is picked, changed or passed over before it is saved
    (TAB, "onChange = { apply(s.copy(output = s.output.copy(aspectRatio = it))) }", "onChange = { if (it != 1) apply(s.copy(output = s.output.copy(aspectRatio = it))) }", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "onChange = { apply(s.copy(output = s.output.copy(aspectRatio = it))) }", "onChange = { place -> ORDER[place].let { apply(s.copy(output = s.output.copy(aspectRatio = it))) } }", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "UPSCALE_OPTIONS[index].value", "UPSCALE_OPTIONS[customIndex].value", "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, "                    apply(s.copy(output = s.output.copy(upscaleFloat = mult)))", "                    if (index != 1) apply(s.copy(output = s.output.copy(upscaleFloat = mult)))", "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, "                    val mult = UPSCALE", "                    if (index == 1) return@SegmentedGridRow\n                    val mult = UPSCALE", "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, "rendererIds[index]", "rendererIds[last]", "the values of renderer are given in a way this scanner doesn't read"),
    (BACKEND, "        onChange = { index ->\n", "        onChange = { picked ->\n            val index = order[picked]\n", CHANGES),
    # a choice that asks about a restart first
    (BACKEND, "copy(renderer = renderer)", 'copy(renderer = "vulkan")', VALUES),
    (BACKEND, "        InGameOverlay.saveSettings(state", "        if (isAdreno) InGameOverlay.saveSettings(state", VALUES),
    (BACKEND, "    fun applyRenderer(renderer: String) {\n", "    fun applyRenderer(renderer: String) {\n        if (renderer == RESERVED) return\n", VALUES),
    (BACKEND, "    SegmentedRow(\n", "    fun applyRenderer(renderer: CharSequence) {\n    }\n    SegmentedRow(\n", CHANGES),  # a second of that name
    (BACKEND, "        ConfirmOverlay(\n", "        if (tv) ConfirmOverlay(\n", CHANGES),  # which may not be there to answer
    (BACKEND, "                else pending = renderer\n", "", CHANGES),  # a pick while a game runs is dropped
    (BACKEND, "                applyRenderer(renderer)\n                Main", "                Main", CHANGES),  # and here, once answered
    (BACKEND, "    pending?.let { renderer ->\n", "    pendingDriver?.let { renderer ->\n", CHANGES),
    (BACKEND, "if (renderer != settings.output.renderer) {", 'if (renderer != "opengl") {', CHANGES),
    (BACKEND, "val renderer = rendererIds[index]", "val renderer = rendererIds[index].uppercase()", "the values of renderer are given in a way this scanner doesn't read"),
])
def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, new, problem):
    line = "" if problem.startswith(": ") else r":\d+: "  # the file alone, where there is no line to name
    with pytest.raises(ScanError, match=rf"^{re.escape(armsx2settings.PKG)}[\w/]+\.kt{line}{re.escape(problem)}"):
        scanned(path, old, new)


@pytest.mark.parametrize("path, old, new", [
    (SETTINGS, "    val fxaa: Boolean = false,\n", "    /** A cheap pass (off by default). */\n    val fxaa: Boolean =\n        false,  // was on\n"),
    (SETTINGS, 'renderer: String = "vulkan"', "renderer: String = Settings.RENDERER_VULKAN"),
    (HUB, 'SettingsSection(SettingsCategory.General, "tab.app", "a"),\n', ""),
    (BACKEND, "@Composable\nfun RendererBackendSection(", "private fun OverlayArtSection() {\n}\n\n@Composable\nfun RendererBackendSection("),  # the tab has its own
    (ENGLISH, '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n', '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n\nprivate val BASE_DE: Map<String, String> = mapOf(\n    "renderer.fxaa.label" to "Kantengl\u00e4ttung",\n)\n'),
])
def test_a_release_that_only_tidies_its_code_still_scans(path, old, new):
    assert scanned(path, old, new) == scanned()


CUSTOM = """\
                    if (index == customIndex) {
                        customOpen.value = true
                    } else {
                        customOpen.value = false
                        val mult = UPSCALE_OPTIONS[index].value
                        if (abs(s.output.upscaleFloat - mult) >= 0.01f) apply(s.copy(output = s.output.copy(upscaleFloat = mult)))
                    }
"""
SAVES_IT = """\
                    val mult = UPSCALE_OPTIONS[index].value
                    apply(s.copy(output = s.output.copy(upscaleFloat = mult)))
"""


def with_custom(custom_index):
    """The tab with a choice Custom that saves nothing, at `custom_index`, as ARMSX2 has it."""
    files = {**SETTINGS_FILES, TAB: SETTINGS_FILES[TAB].replace(SAVES_IT, CUSTOM).replace("            val upscaleIndex =", f"            val customIndex = {custom_index}\n            val upscaleIndex =")}
    assert CUSTOM in files[TAB] and "val customIndex" in files[TAB]
    return armsx2settings.keys(DictTree(files).read, FILE, {})


def test_a_choice_after_the_presets_may_save_nothing_of_its_own():
    assert with_custom("UPSCALE_OPTIONS.size") == scanned()
    with pytest.raises(ScanError, match=rf"^{TAB}:\d+: the values of upscaleFloat are given in a way"):
        with_custom("1")  # a preset, which then saves nothing


def test_what_a_list_names_is_passed_over_and_its_key_stays(monkeypatch):
    monkeypatch.setattr(armsx2settings, "LEFT", {**armsx2settings.LEFT, "renderer.fxaa.label": "", "renderer.hud.label": "", "showOverscan": ""})
    other = '            ToggleRow(str("renderer.hud.label"), hud.value) { hud.value = it }\n'  # a row for none of these settings
    assert scanned(TAB, "            ToggleRow(\n", other + "            ToggleRow(\n") == scanned()
    row = '                description = str("renderer.fxaa.description"),\n                field = "fxaa",\n            ) {\n                apply(s.copy(graphics = s.graphics.copy(fxaa = it)))\n'
    now = '                badge = s.display.showOverscan,\n                field = "fxaa",\n            ) {\n                applyFxaa(it)\n'
    assert scanned(TAB, row, now) == scanned()
    waits = "    if (s.graphics.overlayArt.isNotBlank()) {\n"  # for another setting, in the other way to write it
    assert scanned(TAB, waits, "    if (s.graphics.overlayArt.isBlank()) return\n    run {\n") == scanned()
    monkeypatch.setattr(armsx2settings, "NOT_SECRET", {*armsx2settings.NOT_SECRET, "shareToken"})
    text = SETTINGS_KT.replace("        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n')
    text = text.replace("                    renderer = json", '                    share = json.optInt("shareToken", def.output.deinterlaceMode),\n                    renderer = json')
    assert key("shareToken", "int", "7") in scanned(SETTINGS, SETTINGS_KT, text)
