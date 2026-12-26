"""ARMSX2's settings files, made up in the shape of its source at 3.0.6: what reap.scan.apps.armsx2settings reads."""

from reap.scan.apps import armsx2settings

SETTINGS_KT = """package com.armsx2.config

data class Dev9HostMapping(
    val name: String,
)

/** RetroAchievements (one of the emulator core's settings). */
data class AchievementsSettings(
    val enabled: Boolean = true,
)

data class EmuCoreSettings(
    val achievements: AchievementsSettings = AchievementsSettings(),
    val dynamicPacing: Boolean = false,  // only a game has it
)

data class DisplaySettings(
    val gsSplitChoice: Int = Settings.THREAD_AUTO,
    val showOverscan: Boolean = false, val hwAccurateAlphaTest: Boolean = false,
)

data class OutputSettings(
    /** 0 Stretch, 1 Auto, 2 4:3: saved by number, so never renumber. */
    val aspectRatio: Int = 1,
    val autoProgressiveScan: Boolean = false,
    val cropLeft: Int = 0, val cropTop: Int = 0, val cropRight: Int = 0, val cropBottom: Int = 0,
    val displayZoom: Int = 100,
    val customAspectRatio: Float = 16f / 9f,
    val deinterlaceMode: Int = 7,
    val enableWideScreenPatches: Boolean = false,
    val framerateNtsc: Float = 59.94f,
    val renderer: String = "vulkan",
    val stretchY: Int = 100,
    val upscaleFloat: Float = 1.0f,
)

data class GraphicsSettings(
    val displayBilinear: Int = 1,
    val fxaa: Boolean = false,
    val overlayArt: String = "",
    val overlayOpacity: Int = 100,
    val shaderChainEnabled: Boolean = false,
    val shaderChainParams: Map<String, Map<String, Float>> = emptyMap(),
)

data class NetworkSettings(
    val hosts: List<Dev9HostMapping> = emptyList(),
    val localLinkRoomCode: String = "",
)

data class Settings(
    val emuCore: EmuCoreSettings = EmuCoreSettings(),
    val display: DisplaySettings = DisplaySettings(),
    val output: OutputSettings = OutputSettings(),
    val graphics: GraphicsSettings = GraphicsSettings(),
    val network: NetworkSettings = NetworkSettings(),
) {
    private fun put(section: String, key: String, type: String, value: String) {
        else NativeApp.setSetting(section, key, type, value)
    }

    fun applyTo() = withOwnCard().pushFields()

    private fun pushFields() {
        put("EmuCore/Speedhacks", "EECycleRate", "int", cpu.eeCycleRate.toString())
    }

    internal fun toGlobalJson(): JSONObject = toJson().apply { remove("dynamicPacing") }

    fun toJson(): JSONObject = JSONObject().apply {
        put("achievementsEnabled", emuCore.achievements.enabled)
        put("dynamicPacing", emuCore.dynamicPacing)
        put("gsSplitChoice", display.gsSplitChoice)
        put("showOverscan", display.showOverscan)
        put("aspectRatio", output.aspectRatio)
        put("customAspectRatio", output.customAspectRatio.toDouble())
        put("deinterlaceMode", output.deinterlaceMode)
        put("framerateNtsc", output.framerateNtsc.toDouble())
        put("renderer", output.renderer)
        put("upscaleFloat", output.upscaleFloat.toDouble())
        put("dev9EthHosts", JSONArray().apply {
            network.hosts.forEach { h ->
                put(JSONObject().apply { put("name", h.name) })
            }
        })
        put("localLinkRoomCode", network.localLinkRoomCode)
        // The picture's own.
        put("displayBilinear", graphics.displayBilinear)
        put("fxaa", graphics.fxaa)
        put("overlayArt", graphics.overlayArt)
        put("overlayOpacity", graphics.overlayOpacity)
        put("shaderChainEnabled", graphics.shaderChainEnabled)
        // What the 1x size was read at, besides.
        put("stretchY", output.stretchY)
        put("cropLeft", output.cropLeft)
        put("cropTop", output.cropTop)
        put("cropRight", output.cropRight)
        put("cropBottom", output.cropBottom)
        put("displayZoom", output.displayZoom)
        put("enableWideScreenPatches", output.enableWideScreenPatches)
        put("autoProgressiveScan", output.autoProgressiveScan)
        put("hwAccurateAlphaTest", display.hwAccurateAlphaTest)
        put("shaderChainParams", shaderChainParamsToJson(graphics.shaderChainParams))
    }

    companion object {
        const val THREAD_AUTO = 0
        const val RENDERER_VULKAN = "vulkan"

        fun fromJson(json: JSONObject): Settings {
            val def = Settings()
            return Settings(
                emuCore = EmuCoreSettings(
                    achievements = AchievementsSettings(
                        enabled = json.optBoolean("achievementsEnabled", def.emuCore.achievements.enabled),
                    ),
                ),
                display = DisplaySettings(
                    gsSplitChoice = threadChoice(json.optInt("gsSplitChoice", def.display.gsSplitChoice)),
                    showOverscan = json.optBoolean("showOverscan", def.display.showOverscan),
                    hwAccurateAlphaTest = json.optBoolean(
                    "hwAccurateAlphaTest",
                    json.optBoolean("hwAat", def.display.hwAccurateAlphaTest),
                ),
                ),
                output = OutputSettings(
                    aspectRatio = json.optInt("aspectRatio", def.output.aspectRatio),
                    autoProgressiveScan = json.optBoolean("autoProgressiveScan", def.output.autoProgressiveScan),
                    cropLeft = json.optInt("cropLeft", def.output.cropLeft),
                    cropTop = json.optInt("cropTop", def.output.cropTop),
                    cropRight = json.optInt("cropRight", def.output.cropRight),
                    cropBottom = json.optInt("cropBottom", def.output.cropBottom),
                    displayZoom = json.optInt("displayZoom", def.output.displayZoom),
                    customAspectRatio = json.optDouble("customAspectRatio", def.output.customAspectRatio.toDouble()).toFloat(),
                    deinterlaceMode = json.optInt("deinterlaceMode", def.output.deinterlaceMode),
                    enableWideScreenPatches = json.optBoolean("enableWideScreenPatches", def.output.enableWideScreenPatches),
                    framerateNtsc = json.optDouble("framerateNtsc", def.output.framerateNtsc.toDouble()).toFloat(),
                    renderer = json.optString("renderer", def.output.renderer),
                    stretchY = json.optInt("stretchY", def.output.stretchY),
                    upscaleFloat = json.optDouble("upscaleFloat", def.output.upscaleFloat.toDouble()).toFloat(),
                ),
                graphics = GraphicsSettings(
                    displayBilinear = json.optInt("displayBilinear", def.graphics.displayBilinear),
                    fxaa = json.optBoolean("fxaa", def.graphics.fxaa),
                    overlayArt = json.optString("overlayArt", def.graphics.overlayArt),
                    overlayOpacity = json.optInt("overlayOpacity", def.graphics.overlayOpacity),
                    shaderChainEnabled = json.optBoolean("shaderChainEnabled", def.graphics.shaderChainEnabled),
                ),
                network = NetworkSettings(
                    localLinkRoomCode = json.optString("localLinkRoomCode", def.network.localLinkRoomCode),
                ),
            )
        }
    }
}
"""
STORE_KT = """package com.armsx2.config

object ConfigStore {
    private const val KEY_GLOBAL = "config.global"
    /** The copy in the data folder ([BACKUP_FILENAME]). */
    internal const val BACKUP_FILENAME = "armsx2-settings.json"

    fun saveGlobal(s: Settings) {
        if (!canEdit(KEY_GLOBAL, SettingsScope.Global)) return
        MainActivityRuntime.prefs.edit { putString(KEY_GLOBAL, s.toGlobalJson().toString()) }
        written()
    }

    fun clearOverrides(serial: String) {
        prefs.edit { remove(keyForGame(serial)) }
        written()
    }

    private fun backupFile(): File? {
        val root = MainActivityRuntime.currentInitDataRoot()?.takeIf { it.isNotBlank() } ?: return null
        return File(root, BACKUP_FILENAME)
    }

    internal fun mirrorSnapshot(values: Map<String, *>): JSONObject {
        val root = JSONObject()
        val games = JSONObject()
        for ((key, raw) in values) {
            if (key == KEY_GLOBAL) root.put("global", forEdit(raw as String, SettingsScope.Global))
            if (key.startsWith("config.game.")) {
                val game = forEdit(raw as String, SettingsScope.Game)
                if (game != null && game.length() > 0) games.put(key.removePrefix("config.game."), game)
            }
        }
        if (games.length() > 0) root.put("games", games)
        return root
    }

    internal fun replaceMirror(file: File, write: (java.io.FileOutputStream) -> Unit) {
        file.outputStream().use(write)
    }

    @Synchronized
    private fun written() {
        writes.intValue++
        writeBackupMirror()
    }

    /** Write the in-folder settings mirror. Silently no-ops until the data root is known. */
    @Synchronized
    private fun writeBackupMirror() {
        val file = backupFile() ?: return
        if (!MainActivityRuntime.prefs.getBoolean(KEY_FOLDER_RECONCILE, false)) return
        runCatching {
            val root = mirrorSnapshot(MainActivityRuntime.prefs.all)
            file.parentFile?.mkdirs()
            replaceMirror(file) { it.write(root.toString().toByteArray()) }
        }.onFailure { println("Settings backup failed: $it") }
    }
}
"""
TAB_KT = """package com.armsx2.ui.settings

internal data class UpscaleOption(val value: Float, val label: String)

internal val UPSCALE_OPTIONS = listOf(
    // Fewer pixels than the console's own.
    UpscaleOption(0.5f, "0.5x"),
    UpscaleOption(1.0f, "Native"),
    UpscaleOption(2.0f, "2x"),
)

@Composable
fun RendererTab(state: MutableState<Settings>) {
    val s = state.value
    fun apply(updated: Settings) = InGameOverlay.saveSettings(updated)
    Column(modifier = Modifier.fillMaxWidth()) {
        CollapsibleSection(str("renderer.section.displayResolution"), initiallyExpanded = true) {
            RendererBackendSection(state)
            SettingsDivider()
            SpeedOutputRows(state)
            val upscaleIndex = if (showCustom) customIndex else presetIndex
            SegmentedGridRow(
                label = str("renderer.upscale.label"),
                options = UPSCALE_OPTIONS.map { it.label } + str("renderer.upscale.custom"),
                selectedIndex = upscaleIndex,
                columns = 4,
                onChange = { index ->
                    val mult = UPSCALE_OPTIONS[index].value
                    apply(s.copy(output = s.output.copy(upscaleFloat = mult)))
                },
                field = "upscaleFloat",
            )
            if (upscaleIndex == customIndex) {
                IntSliderRow(
                    label = str("renderer.upscale.customScale"),
                    value = (s.output.upscaleFloat * 100f).roundToInt(),
                    onChange = { pct -> apply(s.copy(output = s.output.copy(upscaleFloat = pct / 100f))) },
                    field = "upscaleFloat",
                )
            }
            SegmentedRow(
                label = str("renderer.displayMode.label"),
                // A new shape goes last.
                options = listOf("Stretch", "Auto", "4:3"),
                selectedIndex = s.output.aspectRatio.coerceIn(0, 2),
                onChange = { apply(s.copy(output = s.output.copy(aspectRatio = it))) },
                field = "aspectRatio",
            )
        }
        CollapsibleSection(str("renderer.section.displayEffects")) {
            SegmentedRow(
                label = str("renderer.displayFilter.label"),
                options = listOf(str("common.off"), "Smooth"),
                selectedIndex = s.graphics.displayBilinear.coerceIn(0, 1),
                onChange = { apply(s.copy(graphics = s.graphics.copy(displayBilinear = it))) },
                field = "displayBilinear",
            )
            ToggleRow(
                str("renderer.fxaa.label"),
                s.graphics.fxaa,
                description = str("renderer.fxaa.description"),
                field = "fxaa",
            ) {
                apply(s.copy(graphics = s.graphics.copy(fxaa = it)))
            }
            if (s.output.renderer in listOf("auto", "vulkan")) {
                ShaderPresetControl(s, apply = ::apply)
                ShaderTools(s, ::apply)
            }
        }
        CollapsibleSection(str("renderer.section.overlayArt")) {
            OverlayArtSection(s) { apply(it) }
        }
    }
}

@Composable
private fun OverlayArtSection(s: Settings, apply: (Settings) -> Unit) {
    SegmentedGridRow(
        label = str("renderer.overlayArt.label"),
        options = options,
        selectedIndex = selected,
        field = "overlayArt",
        onChange = { idx -> apply(s.copy(graphics = s.graphics.copy(overlayArt = paths[idx]))) },
    )
    if (s.graphics.overlayArt.isNotBlank()) {
        IntSliderRow(
            label = str("renderer.overlayArt.opacity"),
            value = s.graphics.overlayOpacity.coerceIn(5, 100),
            field = "overlayOpacity",
            onChange = { apply(s.copy(graphics = s.graphics.copy(overlayOpacity = it))) },
        )
    }
}

@Composable
internal fun ShaderTools(s: Settings, apply: (Settings) -> Unit) {
    com.armsx2.ui.common.ShaderChainSection(
        enabled = s.graphics.shaderChainEnabled,
        onEnabledChange = { apply(s.copy(graphics = s.graphics.copy(shaderChainEnabled = it))) },
    )
}
"""
BACKEND_KT = """package com.armsx2.ui.settings

@Composable
fun RendererBackendSection(state: MutableState<Settings>) {
    val settings = state.value
    val rendererIds = listOf("auto", "opengl", "vulkan")
    var pending by remember { mutableStateOf<String?>(null) }
    fun applyRenderer(renderer: String) {
        InGameOverlay.saveSettings(state.value.copy(output = state.value.output.copy(renderer = renderer)))
        MainActivityRuntime.renderer.value = renderer
    }
    SegmentedRow(
        label = str("backend.graphicsApi.label"),
        options = listOf(str("backend.renderer.auto"), "OpenGL", "Vulkan"),
        selectedIndex = rendererIds.indexOf(settings.output.renderer).coerceAtLeast(0),
        onChange = { index ->
            val renderer = rendererIds[index]
            if (renderer != settings.output.renderer) {
                if (MainActivityRuntime.eState.value == EmuState.STOPPED) applyRenderer(renderer)
                else pending = renderer
            }
        },
        field = "renderer",
    )
    pending?.let { renderer ->
        ConfirmOverlay(
            title = str("backend.applyRestart"),
            onDismiss = { pending = null },
            onConfirm = {
                pending = null
                applyRenderer(renderer)
                MainActivityRuntime.restart()
            },
        )
    }
    if (settings.output.renderer == "vulkan") {
        com.armsx2.ui.common.DriverManagerSection()
    }
}

@Composable
internal fun ShaderPresetControl(settings: Settings, apply: (Settings) -> Unit) {
    com.armsx2.ui.common.ShaderPresetPicker(
        preset = if (settings.graphics.shaderChainEnabled) "" else "",
        onPresetChange = { apply(settings.copy(graphics = settings.graphics.copy(shaderChainEnabled = it.isNotBlank()))) },
    )
}
"""
HUB_KT = """package com.armsx2.ui.settingshub

@Composable
fun SettingsScreen(viewModel: SettingsViewModel) {
    ArmsTopBar(
        // The game being edited.
        title = scopeSerial?.let { scopeGame?.title?.takeIf(String::isNotBlank) ?: it }
            ?: str("hub.title"),
    )
}

private fun settingsSections(gameSpecific: Boolean, gameMetadataAvailable: Boolean) = listOf(
    SettingsSection(SettingsCategory.General, "tab.app", "a"),
    SettingsSection(SettingsCategory.Graphics, "tab.renderer", "b"),
).filterNot {
    (gameSpecific && it.category == SettingsCategory.General) ||
        (gameSpecific && !gameMetadataAvailable && it.category in listOf(SettingsCategory.Info, SettingsCategory.Patches))
}

@Composable
private fun CategoryContent(category: SettingsCategory, viewModel: SettingsViewModel) {
    when (category) {
        SettingsCategory.General -> AppTab()
        SettingsCategory.Graphics -> RendererTab(viewModel.settings)
    }
}
"""
ENGLISH_KT = """package com.armsx2.i18n

private val BASE_EN: Map<String, String> = mapOf(
    "tab.app" to "App",
    "tab.renderer" to "Renderer",
    "common.off" to "Off",
    "backend.graphicsApi.label" to "Graphics API",
    "backend.renderer.auto" to "Auto",
    "renderer.section.displayResolution" to "Display & Resolution",
    "renderer.section.displayEffects" to "Display Effects",
    "renderer.section.overlayArt" to "Overlay Artwork",
    "renderer.upscale.label" to "Upscale",
    "renderer.upscale.custom" to "Custom",
    "renderer.upscale.customScale" to "Custom resolution scale",
    "renderer.displayMode.label" to "Display Mode",
    "renderer.displayFilter.label" to "Display Filter",
    "renderer.fxaa.label" to "FXAA",
    "renderer.fxaa.description" to
        "Smooths jagged edges.",
    "renderer.overlayArt.label" to "Overlay artwork",
    "renderer.overlayArt.opacity" to "Overlay opacity",
)

private val PAUSE_EN = mapOf(
    "hub.title" to "All Settings",
)

val EN: Map<String, String> = BASE_EN + LSFG_EN + PAUSE_EN
"""
SCRUBBER_KT = """package com.armsx2.bugreport

class Scrubber {
    companion object {
        /** Settings that are removed outright. */
        val DROPPED_SETTINGS = setOf("localLinkRoomCode", "micDevice1", "micDevice2")
    }
}
"""
SETTINGS_FILES = {
    armsx2settings.SETTINGS: SETTINGS_KT,
    armsx2settings.STORE: STORE_KT,
    armsx2settings.TAB: TAB_KT,
    armsx2settings.BACKEND: BACKEND_KT,
    armsx2settings.HUB: HUB_KT,
    armsx2settings.ENGLISH: ENGLISH_KT,
    armsx2settings.SCRUBBER: SCRUBBER_KT,
}
