"""ARMSX2's settings and what its Renderer tab shows of them (reap.scan.apps.armsx2settings), on made-up files."""

import re

import pytest

from reap.appdata import Key
from reap.errors import ScanError
from reap.scan.apps import armsx2settings
from reap.scan.apps.armsx2settings import BACKEND, ENGLISH, HUB, SCRUBBER, SETTINGS, STORE, TAB
from reap.scan.tree import DictTree
from tests.armsx2_tree import SETTINGS_FILES

FILE = "ARMSX2.xml"
SCREEN = ("Settings", "Renderer", "Display & Resolution")
EFFECTS = ("Settings", "Renderer", "Display Effects")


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
        key("gsSplitChoice", "int", "0", label="GS Multi-threading", menu_path=SCREEN),  # its choices aren't read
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
        key("overlayOpacity", "int", "100", label="Overlay opacity", menu_path=("Settings", "Renderer", "Overlay Artwork")),
        key("shaderChainEnabled", "bool", "false"),
        key("stretchY", "int", "100"),
        *(key(side, "int", "0") for side in ("cropLeft", "cropTop", "cropRight", "cropBottom")),
        key("displayZoom", "int", "100"),
        key("enableWideScreenPatches", "bool", "false"),
        key("autoProgressiveScan", "bool", "false"),
    ]


def test_a_key_is_where_it_is_saved_and_where_it_is_shown():
    where = {}
    scanned(where=where)
    assert where[f"key {FILE} config.global/fxaa"] == f"{SETTINGS}:86, {TAB}:65"
    assert where[f"key {FILE} config.global/renderer"] == f"{SETTINGS}:76, {BACKEND}:7"
    assert where[f"key {FILE} config.global/shaderChainEnabled"] == f"{SETTINGS}:88" and len(where) == 22


FXAA = "s.graphics.copy(fxaa = it)"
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
    (SETTINGS, "graphics.fxaa)", "graphics.fxaa.not())", "fxaa is saved from graphics.fxaa.not(), which this scanner doesn't read"),
    (SETTINGS, "graphics.fxaa)", "graphics.fxaa.not().toDouble())", "fxaa is saved from graphics.fxaa.not().toDouble(), which this scanner doesn't read"),
    (SETTINGS, "output.framerateNtsc.toDouble())", "output.framerateNtsc)", "framerateNtsc is saved from output.framerateNtsc, which this scanner doesn't read"),
    (SETTINGS, "deinterlaceMode: Int = 7", "deinterlaceMode: Int = 1 shl 3", "deinterlaceMode's default is given in a way this scanner doesn't read: 1 shl 3"),
    (SETTINGS, "= DisplaySettings()", "= DisplaySettings(showOverscan = true)", "gsSplitChoice is saved from display.gsSplitChoice, which this scanner doesn't read"),
    (SETTINGS, "val fxaa: Boolean = false", "val fxaa: Level = Level.Off", "fxaa is saved from graphics.fxaa, which this scanner doesn't read"),
    (SETTINGS, 'put("localLinkRoomCode", ', 'put("localLinkCode", ', ": no longer saves localLinkRoomCode, which the scanner keeps secret"),
    (SETTINGS, "        // The picture's own.\n", '        put("shareToken", output.deinterlaceMode)\n', "shareToken is named like a secret, and the scanner doesn't say whether it is one"),
    (SCRUBBER, '"micDevice1"', '"netplayRoom", "micDevice1"', "the bug reports leave out \"netplayRoom\", and the scanner doesn't say whether it is a secret"),
    (SCRUBBER, "= setOf(", "= PRIVATE + setOf(", ": what the bug reports leave out isn't a list this scanner reads"),
    # the tab, its sections and its parts
    (HUB, "RendererTab(viewModel.settings)", "GraphicsTab(viewModel.settings)", ": the Renderer tab is there 0 times, not once"),
    (HUB, "SettingsSection(SettingsCategory.Graphics, ", "SettingsSection(SettingsCategory.Video, ", ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (HUB, '    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),\n', '    SettingsGroup("tab.video", SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b")),\n', ": the Renderer tab's title, in one list of tabs, is there 0 times, not once"),
    (ENGLISH, "BASE_EN + LSFG_EN", "BASE_EN + LSFG_EN + SHORT_EN", ": the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
    (ENGLISH, '"Overlay opacity",\n)', '"Overlay opacity",\n) + GRAPHICS_EN', ": the English texts aren't the map BASE_EN and LSFG_EN, so a label may be another"),
    (HUB, 'str("action.settings")', "settingsTitle()", ": the settings' title is there 0 times, not once"),
    (TAB, "fun RendererTab(", "fun RenderTab(", ": no RendererTab"),
    (TAB, 'CollapsibleSection(str("renderer.section.displayEffects"))', 'CollapsibleSection("displayEffects")', 'a label this scanner doesn\'t read: "displayEffects"'),
    (TAB, "            ToggleRow(\n", "            PostProcessRows(s)\n            ToggleRow(\n", "the Renderer tab shows PostProcessRows, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            HdrCard(state)\n            ToggleRow(\n", "the Renderer tab shows HdrCard, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            hdrRows(s)\n            ToggleRow(\n", "the Renderer tab shows hdrRows, which this scanner doesn't read"),
    (TAB, "            SettingsDivider()\n", '            GroupTitle(str("renderer.section.overlayArt"))\n', "the Renderer tab shows GroupTitle, which this scanner doesn't read"),
    (TAB, "            ToggleRow(\n", "            Box(Modifier.toggleable(s.display.showOverscan) { save(s.withOverscan(it)) })\n            ToggleRow(\n", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
    (BACKEND, "    if (settings", "    Box(Modifier.clickable { save(d.copy(\n        showOverscan = true,\n    )) })\n    if (settings", "the tab mentions showOverscan, and this scanner finds no row for showOverscan"),
    # a row
    (TAB, PART, f"            if (s.graphics.fxaa and tv) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on s.graphics.fxaa and tv"),
    (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv"),
    (TAB, PART, f"            if (tv) {{\n                Spacer()\n            }} else if (s.graphics.fxaa) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on tv && s.graphics.fxaa"),
    (TAB, PART, f"            if (tv)\n                Spacer()\n            else\n{PART}", "OverlayArtSection may not be there: it rests on an else"),
    (TAB, PART, f"            for (game in games)\n{PART}", "OverlayArtSection may not be there: it rests on game in games"),
    (TAB, PART, f"            ShaderChainSection(on) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),  # which may not show its block
    (TAB, PART, f"            val fast = remember(s.graphics.fxaa) {{ GpuInfo.isAdreno }}\n            if (fast) {{\n{PART}            }}\n", "OverlayArtSection may not be there: it rests on fast"),
    (TAB, 'str("renderer.section.displayEffects"))', 'str("renderer.section.displayEffects"), enabled = false)', "a section is given enabled, which this scanner doesn't read"),
    (TAB, PART, f"            LocalGame.current?.let {{ game ->\n{PART}            }}\n", "OverlayArtSection may not be there: it is in the { of line "),
    (TAB, PART, f"            if (tv) return@CollapsibleSection\n{PART}", "OverlayArtSection may not be there: the return of line "),
    (TAB, "        CollapsibleSection(str(\"renderer.section.displayEffects", "        if(tv) CollapsibleSection(str(\"renderer.section.displayEffects", "SegmentedRow may not be there: it rests on tv"),
    (TAB, "apply: (Settings) -> Unit) {\n", "apply: (Settings) -> Unit) {\n    val game = LocalGame.current ?: return@OverlayArtSection\n", "IntSliderRow may not be there: the return of line "),
    (BACKEND, "    val settings = state.value\n", "    val settings = state.value ?: return\n", "SegmentedRow may not be there: the return of line "),
    (TAB, 'field = "displayBilinear",\n', 'field = "displayBilinear",\n                hidden = setOf(1),\n', "displayBilinear's row is given hidden, which this scanner doesn't read"),
    (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa,\n                isAdreno,\n", "fxaa's row is given isAdreno, which this scanner doesn't read"),
    (TAB, 'field = "fxaa"', 'field = "smaa"', "a row whose setting isn't the one it names, smaa"),
    (TAB, '                field = "fxaa",\n', "", "a row whose setting isn't the one it names, none"),
    (TAB, FXAA, "s.graphics.copy(shaderChainEnabled = it)", "a row whose setting isn't the one it names, fxaa"),
    (TAB, FXAA, "s.graphics.copy(fxaa = !it)", "a switch that shows or saves something other than fxaa itself"),
    (TAB, "                s.graphics.fxaa,\n", "                s.graphics.fxaa && s.output.hdr,\n", "a switch that shows or saves something other than fxaa itself"),
    (TAB, 'field = "overlayOpacity",\n        onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) }', f'field = "fxaa",\n        onChange = {{ apply(s.copy(graphics = {FXAA})) }}', "a second row for fxaa, after "),
    (ENGLISH, '"renderer.fxaa.label" to "FXAA"', '"renderer.fxaa.label" to "FXAA \\u2122"', 'a label this scanner doesn\'t read: str("renderer.fxaa.label")'),
    (ENGLISH, '    "tab.app" to "App",\n', '    "tab.app" to "App",\n    "renderer.fxaa.label" to\n        "Fast AA",\n', "renderer.fxaa.label has more than one text"),
    (TAB, 'str("renderer.fxaa.label")', 'str("renderer.fxaa.label") + suffix', 'a label this scanner doesn\'t read: str("renderer.fxaa.label") + suffix'),
    # its values
    (TAB, 'listOf(str("common.off"), "Smooth")', 'listOf("common.off", "Smooth")', 'a label this scanner doesn\'t read: "common.off"'),
    (TAB, "copy(displayBilinear = it))) }", "copy(displayBilinear = it))); if (it == 1) apply(s.copy(graphics = s.graphics.copy(fxaa = true, displayBilinear = 2))) }", "the values of displayBilinear are given in a way this scanner doesn't read"),
    (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "copy(aspectRatio = it)", "copy(aspectRatio = it + 1)", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, 'listOf("Stretch", "Auto", "4:3")', "SHAPES.map { str(it) }", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, "s.output.aspectRatio.coerceIn(0, 2)", "s.output.aspectRatio.coerceIn(0, 2) - 1", "the values of aspectRatio are given in a way this scanner doesn't read"),
    (TAB, '+ str("renderer.upscale.custom")', '+ str("renderer.upscale.custom") + more', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(DOUBLE, "2x")', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (TAB, 'UpscaleOption(2.0f, "2x")', 'UpscaleOption(2.0f, "2x").hidden()', "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, ".coerceAtLeast(0)", ".coerceAtLeast(0) + 1", "the values of renderer are given in a way this scanner doesn't read"),
    (TAB, "UPSCALE_OPTIONS[index].value", "UPSCALE_OPTIONS[index].value / 2", "the values of upscaleFloat are given in a way this scanner doesn't read"),
    (BACKEND, 'listOf("auto", "opengl", "vulkan")', 'listOf("auto", "vulkan")', "the values of renderer are given in a way this scanner doesn't read"),
    (BACKEND, "val renderer = rendererIds[index]", "val renderer = rendererIds[index].uppercase()", "the values of renderer are given in a way this scanner doesn't read"),
    (SETTINGS, 'val renderer: String = "vulkan"', 'val renderer: String = "metal"', "config.global/renderer's default 'metal' isn't one of the values its row offers"),
])
def test_settings_or_a_tab_that_changed_shape_are_a_scanner_problem(path, old, new, problem):
    line = "" if problem.startswith(": ") else r":\d+: "  # the file alone, where there is no line to name
    with pytest.raises(ScanError, match=rf"^{re.escape(armsx2settings.PKG)}[\w/]+\.kt{line}{re.escape(problem)}"):
        scanned(path, old, new)


@pytest.mark.parametrize("path, old, new", [
    (SETTINGS, "    val fxaa: Boolean = false,\n", "    /** A cheap pass (off by default). */\n    val fxaa: Boolean =\n        false,  // was on\n"),
    (TAB, "                label = str(\"renderer.displayMode.label\"),\n                // A new shape goes last.\n", "                // A new shape goes last, here and in the menu's copy.\n                label = str(\"renderer.displayMode.label\"),\n"),
    (SETTINGS, 'renderer: String = "vulkan"', "renderer: String = Settings.RENDERER_VULKAN"),
    (TAB, PART, f"            val smooth = s.graphics.displayBilinear != 0\n            if (smooth || s.graphics.fxaa) {{\n{PART}            }}\n"),  # while another setting is on
    (TAB, "    fun apply(updated: Settings) = InGameOverlay.saveSettings(updated)\n", "    fun apply(updated: Settings) {\n        if (updated == s) return\n        InGameOverlay.saveSettings(updated)\n    }\n"),  # which leaves only that
    (TAB, "            com.armsx2.ui.common.ShaderChainSection(\n", "            if (tv) return@CollapsibleSection\n            Text(\"Press B to return\")\n            com.armsx2.ui.common.ShaderChainSection(\n"),  # and this only its section
    (TAB, "            SettingsDivider()\n", "            /* SegmentedRow(label = old) */\n            SettingsDivider()\n"),
    (HUB, 'SettingsSection(SettingsCategory.General, "tab.app", "a"),\n', ""),
    (BACKEND, "@Composable\nfun RendererBackendSection(", "private fun OverlayArtSection() {\n}\n\n@Composable\nfun RendererBackendSection("),  # the tab has its own
    (ENGLISH, '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n', '    "renderer.overlayArt.opacity" to "Overlay opacity",\n)\n\nprivate val BASE_DE: Map<String, String> = mapOf(\n    "renderer.fxaa.label" to "Kantengl\u00e4ttung",\n)\n'),
])
def test_a_release_that_only_tidies_its_code_still_scans(path, old, new):
    assert scanned(path, old, new) == scanned()
