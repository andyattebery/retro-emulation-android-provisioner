import re
from dataclasses import replace

import pytest

from reap.appdata import Alternative, Build, Mover, Condition, Input, Place, Key, place_item, key_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, retroarch
from reap.scan.tree import DictTree

CFG = retroarch.CFG
REMAP = retroarch.REMAP

CONFIG = """\
#define DECLARE_BIND(base, bind, desc) { #base, desc, 0, bind, true }
#define DECLARE_META_BIND(level, base, bind, desc) { #base, desc, level, bind, true }

#if defined(HAVE_METAL)
#if defined(HAVE_VULKAN)
static const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_VULKAN;
#else
static const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_METAL;
#endif
#elif defined(HAVE_OPENGL) || defined(HAVE_OPENGLES)
static const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_GL;
#elif defined(HAVE_VULKAN)
static const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_VULKAN;
#else
static const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_NULL;
#endif

const char *config_get_default_video(void)
{
   enum video_driver_enum default_driver = VIDEO_DEFAULT_DRIVER;

   switch (default_driver)
   {
      case VIDEO_GL:
         return "gl";
      case VIDEO_VULKAN:
         return "vulkan";
      case VIDEO_NULL:
         break;
   }
   return "null";
}

const struct input_bind_map input_config_bind_map[RARCH_BIND_LIST_END_NULL] = {
   DECLARE_BIND(b,                             RETRO_DEVICE_ID_JOYPAD_B,     MENU_ENUM_LABEL_VALUE_INPUT_JOYPAD_B),
   DECLARE_BIND(a,                             RETRO_DEVICE_ID_JOYPAD_A,     MENU_ENUM_LABEL_VALUE_INPUT_JOYPAD_A),
   DECLARE_META_BIND(2, enable_hotkey,         RARCH_ENABLE_HOTKEY,          MENU_ENUM_LABEL_VALUE_INPUT_META_ENABLE_HOTKEY),
   DECLARE_META_BIND(2, save_state,            RARCH_SAVE_STATE_KEY,         MENU_ENUM_LABEL_VALUE_INPUT_META_SAVE_STATE_KEY),
   DECLARE_META_BIND(2, save_state,            RARCH_SAVE_STATE_KEY,         MENU_ENUM_LABEL_VALUE_INPUT_META_SAVE_STATE_KEY),
};

static struct config_bool_setting *populate_settings_bool(settings_t *settings, int *size)
{
   SETTING_BOOL("video_smooth",                  &settings->bools.video_smooth, true, DEFAULT_VIDEO_SMOOTH, false);
   SETTING_BOOL("config_save_on_exit",           &settings->bools.config_save_on_exit, true, DEFAULT_CONFIG_SAVE_ON_EXIT, false);
   SETTING_BOOL("input_autodetect_enable",       &settings->bools.input_autodetect_enable, true, input_autodetect_enable, false);
   SETTING_BOOL("config_save_on_exit",           &settings->bools.config_save_on_exit, true, false, false);
   SETTING_BOOL("game_specific_options",         &settings->bools.game_specific_options, true, true, false);
   SETTING_BOOL("auto_overrides_enable",         &settings->bools.auto_overrides_enable, true, true, false);
   SETTING_BOOL("auto_remaps_enable",            &settings->bools.auto_remaps_enable, true, true, false);
   SETTING_BOOL("global_core_options",           &settings->bools.global_core_options, true, false, false);
   SETTING_BOOL("input_remap_sort_by_controller_enable",      &settings->bools.input_remap_sort_by_controller_enable, true, false, false);
   SETTING_BOOL("video_shader_enable",           &settings->bools.video_shader_enable, true, DEFAULT_SHADER_ENABLE, false);
   SETTING_BOOL("auto_shaders_enable",           &settings->bools.auto_shaders_enable, true, DEFAULT_AUTO_SHADERS_ENABLE, false);
#ifdef HAVE_WASAPI
   SETTING_BOOL("audio_wasapi_exclusive_mode",   &settings->bools.audio_wasapi_exclusive_mode, true, DEFAULT_WASAPI_EXCLUSIVE_MODE, false);
#endif
}

static struct config_uint_setting *populate_settings_uint(settings_t *settings, int *size)
{
   SETTING_UINT("content_history_size",          &settings->uints.content_history_size, true, DEFAULT_CONTENT_HISTORY_SIZE, false);
   SETTING_FLOAT("video_scale",                  &settings->floats.video_scale, true, 3.0f, false);
   SETTING_FLOAT("menu_scale_factor",            &settings->floats.menu_scale_factor, true, DEFAULT_MENU_SCALE_FACTOR, false);
#ifdef __WINRT__
   SETTING_UINT("video_fullscreen_x",            &settings->uints.video_fullscreen_x, true, uwp_get_width(), false);
#else
   SETTING_UINT("video_fullscreen_x",            &settings->uints.video_fullscreen_x, true, DEFAULT_FULLSCREEN_X, false);
#endif
   SETTING_PATH("system_directory",              settings->paths.directory_system, false, NULL, true);
   SETTING_PATH("savefile_directory",            settings->paths.directory_savefile, false, NULL, true);
   SETTING_PATH("savestate_directory",           settings->paths.directory_savestate, false, NULL, true);
   SETTING_PATH("rgui_config_directory",         settings->paths.directory_menu_config, true, NULL, true);
   SETTING_PATH("input_remapping_directory",     settings->paths.directory_input_remapping, false, NULL, true);
   SETTING_PATH("core_options_path",             settings->paths.path_core_options, false, NULL, true);
   SETTING_ARRAY("audio_driver",                 settings->arrays.audio_driver, false, NULL, true);
   SETTING_ARRAY("video_driver",                 settings->arrays.video_driver, false, NULL, true);
   SETTING_ARRAY("cheevos_password",             settings->arrays.cheevos_password, false, NULL, true);
   for (i = 0; i < MAX_USERS; i++)
   {
      char key[32];
      size_t _len  = strlcpy(key, "input_player", sizeof(key));
      _len += snprintf(key + _len, sizeof(key) - _len, "%u", i + 1);
      strlcpy(key + _len, "_reserved_device", sizeof(key) - _len);
      SETTING_ARRAY(strdup(key), settings->arrays.input_reserved_devices[i], false, NULL, true);
   }
}

void config_set_defaults(void *data)
{
   const char *def_video            = config_get_default_video();
   const char *def_audio            = config_get_default_audio();
   if (def_video)
      configuration_set_string(settings,
            settings->arrays.video_driver,
            def_video);
}

static bool config_load_file(global_t *global, const char *path, settings_t *settings)
{
   {
      char tmp[64];
      size_t _len = strlcpy(tmp, "network_remote_enable_user_p", sizeof(tmp));
      for (i = 0; i < MAX_USERS; i++)
      {
         bool tmp_bool = false;
         snprintf(tmp + _len, sizeof(tmp) - _len, "%u", i + 1);
         if (config_get_bool(conf, tmp, &tmp_bool))
            configuration_set_bool(settings, settings->bools.network_remote_enable_user[i], tmp_bool);
      }
   }
   {
      char prefix[64];
      size_t _len    = strlcpy(prefix, "input_player", sizeof(prefix));
      for (i = 0; i < MAX_USERS; i++)
      {
         strlcpy(prefix + _len, "_joypad_index", sizeof(prefix) - _len);
         CONFIG_GET_INT_BASE(conf, settings, uints.input_joypad_index[i], prefix);
      }
   }
   if (config_get_bool(conf, "log_verbosity", &tmp_bool))
      verbosity_enable();
   if (config_get_hex(conf, "video_message_color", &msg_color))
      settings->floats.video_msg_color_r = 1.0f;
}

void input_config_parse_joy_axis(char *s,
      void *conf_data, const char *prefix,
      const char *axis, void *bind_data)
{
   fill_pathname_join_delim(key, s,
         "axis", '_', sizeof(key));
   if (config_get_array(conf, key, tmp, sizeof(tmp)))
      bind->valid = true;
   fill_pathname_join_delim(key, s,
         "axis_label", '_', sizeof(key));
   tmp_a = config_get_entry(conf, key);
}

void input_config_parse_joy_button(
      char *s,
      void *data, const char *prefix,
      const char *btn, void *bind_data)
{
   fill_pathname_join_delim(key, s, "btn", '_', sizeof(key));
   if (config_get_array(conf, key, tmp, sizeof(tmp)))
      bind->valid = true;
   fill_pathname_join_delim(key, s,
         "btn_label", '_', sizeof(key));
   tmp_a = config_get_entry(conf, key);
}

bool config_save_file(const char *path)
{
   config_set_string(conf, "log_verbosity", verbosity_is_enabled() ? "true" : "false");
}

static bool config_save_autoconf_profile(const char *device_name, unsigned user)
{
   config_set_int(conf, "input_vendor_id", vendor_id);
}

static bool config_save_file_salamander(void)
{
   config_set_path(conf, "libretro_path", libretro_path);
}

bool config_load_override(void *data)
{
   fill_pathname_application_special(config_directory, sizeof(config_directory), APPLICATION_SPECIAL_DIRECTORY_CONFIG);
   fill_pathname_join_special_ext(game_path, config_directory, core_name, game_name, ".cfg", sizeof(game_path));
   fill_pathname_join_special_ext(content_path, config_directory, core_name, content_dir_name, ".cfg", sizeof(content_path));
   fill_pathname_join_special_ext(core_path, config_directory, core_name, core_name, ".cfg", sizeof(core_path));
}

bool config_load_remap(const char *directory_input_remapping, void *data)
{
   bool sort_remaps_by_controller = settings->bools.input_remap_sort_by_controller_enable;
   fill_pathname_join_special_ext(game_path, directory_input_remapping, remap_path, game_name, FILE_PATH_REMAP_EXTENSION, sizeof(game_path));
   if (input_remapping_load_file(new_conf, game_path))
      goto success;
}

bool input_remapping_load_file(void *data, const char *path)
{
   config_set_int(conf, "not_a_saved_key", 1);
}

bool input_remapping_save_file(const char *path)
{
   char key_strings[RARCH_FIRST_CUSTOM_BIND + 8][8] =
   {
      "b",      "y",      "select", "start",
      "up",     "down",   "left",   "right",
      "a",      "x",      "l",      "r",
      "l2",     "r2",     "l3",     "r3",
      "l_x+",   "l_x-",   "l_y+",   "l_y-",
      "r_x+",   "r_x-",   "r_y+",   "r_y-"
   };
   for (i = 0; i < MAX_USERS; i++)
   {
      _len       = strlcpy(prefix, "input_player",   sizeof(prefix));
      _len       = strlcpy(s1, prefix, sizeof(s1));
      strlcpy(s1 + _len, "_btn", sizeof(s1) - _len);
      strlcpy(s2 + _len, "_key", sizeof(s2) - _len);
      strlcpy(s3 + _len, "_stk", sizeof(s3) - _len);
      _len = strlcpy(s1, "input_libretro_device_p", sizeof(s1));
      config_set_int(conf, s1, input_config_get_device(i));
      strlcpy(s1 + _len, "_analog_dpad_mode", sizeof(s1) - _len);
      _len = strlcpy(s1, "input_remap_port_p", sizeof(s1));
   }
   config_set_string(conf, "input_turbo_enable", settings->bools.input_turbo_enable ? "true" : "false");
   config_set_string(conf, "input_turbo_allow_dpad", settings->bools.input_turbo_allow_dpad ? "true" : "false");
   config_set_int(conf, "input_turbo_mode", settings->uints.input_turbo_mode);
   config_set_int(conf, "input_turbo_bind", settings->ints.input_turbo_bind);
   config_set_int(conf, "input_turbo_button", settings->uints.input_turbo_button);
   config_set_int(conf, "input_turbo_period", settings->uints.input_turbo_period);
   config_set_int(conf, "input_turbo_duty_cycle", settings->uints.input_turbo_duty_cycle);
}
"""

DEFAULTS = """\
#ifndef __CONFIG_DEF_H
#define __CONFIG_DEF_H
#if defined(_3DS) || defined(GEKKO)
#define DEFAULT_VIDEO_SMOOTH true
#else
#define DEFAULT_VIDEO_SMOOTH false
#endif
#ifdef RARCH_CONSOLE
#define DEFAULT_SHADER_ENABLE true
#else
#define DEFAULT_SHADER_ENABLE false
#endif
#define DEFAULT_AUTO_SHADERS_ENABLE true
#ifdef HAVE_WASAPI
#define DEFAULT_WASAPI_EXCLUSIVE_MODE false
#endif
#define DEFAULT_CONFIG_SAVE_ON_EXIT true
#define DEFAULT_CONTENT_HISTORY_SIZE 200
#if defined(VITA)
#define DEFAULT_MENU_SCALE_FACTOR 1.5f
#elif defined(__ANDROID__)
#define DEFAULT_MENU_SCALE_FACTOR 0.75f
#else
#define DEFAULT_MENU_SCALE_FACTOR 1.0f
#endif
#define DEFAULT_FULLSCREEN_X 0
#endif
"""

ANDROID_MK = """\
# what ndk-build compiles RetroArch with
HAVE_VULKAN := 1
GIT_VERSION := $(shell git rev-parse --short HEAD 2>/dev/null)
ifneq ($(GIT_VERSION),)
   DEFINES += -DHAVE_GIT_VERSION -DGIT_VERSION=$(GIT_VERSION)
endif
ifeq ($(TARGET_ARCH_ABI),armeabi-v7a)
   DEFINES += -D__ARM_NEON__ -DANDROID_ARM_V7
endif
ifeq ($(TARGET_ARCH_ABI),arm64-v8a)
   DEFINES += -DANDROID_AARCH64
endif
ifeq ($(GLES),3)
   DEFINES += -DHAVE_OPENGLES3
else
   DEFINES += -DHAVE_OPENGLES2
endif
DEFINES += -DRARCH_MOBILE \\
\t   -DANDROID \\
\t   -DHAVE_OPENGLES \\
\t   -DHAVE_GLSL \\
\t   -DINLINE=inline
ifeq ($(HAVE_VULKAN),1)
DEFINES += -DHAVE_VULKAN \\
\t   -DHAVE_SLANG \\
\t   -DHAVE_SPIRV_CROSS
endif
LOCAL_CFLAGS += -Wall -std=gnu99 $(DEFINES)
"""

APPLICATION_MK = """\
ifeq ($(GLES),3)
   APP_PLATFORM := android-18
else
   APP_PLATFORM := android-9
endif
APP_STL := c++_static
"""

PREFERENCES = """\
	public static String getDefaultConfigPath(Context ctx)
	{
		final String internal = ctx.getFilesDir().getAbsolutePath();
		String external = null;
		File extsd = ctx.getExternalFilesDir(null);
		external = extsd.getAbsolutePath();
		final boolean globalConfigEnabled = prefs.getBoolean("global_config_enable", true);
			append_path = File.separator + "retroarch.cfg";
	}
	public static void updateConfigFile(Context ctx)
	{
		final String dataDir = ctx.getApplicationInfo().dataDir;
		final String dstPath	= dataDir;
			config.setString("bundle_assets_dst_path", dstPath);
	}
"""

PLATFORM = """\
      jstring jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "CONFIGFILE"));
      jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "SDCARD"));
      jstr = (*env)->CallObjectMethod(env, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "EXTERNAL"));
   CALL_OBJ_METHOD_PARAM(env, jstr, obj, android_app->getStringExtra,
         (*env)->NewStringUTF(env, "DATADIR"));
         strlcpy(app_dir, argv, sizeof(app_dir));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_ASSETS], app_dir,
                  "assets", sizeof(g_defaults.dirs[DEFAULT_DIR_ASSETS]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir,
                  "shaders", sizeof(g_defaults.dirs[DEFAULT_DIR_SHADER]));
            switch (storage_permissions)
            {
               case INTERNAL_STORAGE_APPDIR_WRITABLE:
                  strlcpy(parent_path, internal_storage_app_path, sizeof(parent_path));
                  break;
               case INTERNAL_STORAGE_NOT_WRITABLE:
                  strlcpy(parent_path, app_dir, sizeof(parent_path));
                  break;
               case INTERNAL_STORAGE_WRITABLE:
                  fill_pathname_join(parent_path,
                        internal_storage_path, "RetroArch",
                        sizeof(parent_path));
                  break;
            }
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SRAM],
                  parent_path, "saves",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_SRAM]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SAVESTATE],
                  parent_path, "states",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_SAVESTATE]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_SYSTEM],
                  parent_path, "system",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_SYSTEM]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG],
                  parent_path, "config",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG]));
            fill_pathname_join(g_defaults.dirs[DEFAULT_DIR_REMAP],
                  g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG], "remaps",
                  sizeof(g_defaults.dirs[DEFAULT_DIR_REMAP]));
"""

RUNLOOP = """\
static bool validate_per_core_options(char *s, size_t len, bool mkdir, const char *core_name, const char *game_name)
{
   fill_pathname_join_special_ext(s, config_directory, core_name, game_name, ".opt", len);
}

static bool validate_folder_options(char *s, size_t len, bool mkdir)
{
   return validate_per_core_options(s, len, mkdir, core_name, folder_name);
}

static void runloop_init_core_options_path(bool game_specific_options, bool per_core_options, char *s, size_t len, char *s2, size_t len2)
{
   if (game_specific_options && validate_per_core_options(s, len, false, core_name, game_name) && path_is_valid(s))
      return;
   else if (game_specific_options && validate_folder_options(s, len, false) && path_is_valid(s))
      return;
   fill_pathname_resolve_relative(global_options_path, path_get(RARCH_PATH_CONFIG), FILE_PATH_CORE_OPTIONS_CONFIG, sizeof(global_options_path));
}
"""

SHADERS = """\
const char *video_shader_get_preset_extension(enum rarch_shader_type type)
{
   switch (type)
   {
      case RARCH_SHADER_GLSL:
         return ".glslp";
      case RARCH_SHADER_SLANG:
         return ".slangp";
      default:
         break;
   }

   return NULL;
}

static bool video_shader_load_shader_preset_internal(
      char *s,
      size_t len,
      const char *shader_directory,
      const char *core_name,
      const char *special_name)
{
   static enum rarch_shader_type types[] =
   {
      /* Shader preset priority, highest to lowest */
      RARCH_SHADER_SLANG, RARCH_SHADER_GLSL, RARCH_SHADER_CG, RARCH_SHADER_HLSL
   };

   for (i = 0; i < (int)ARRAY_SIZE(types); i++)
   {
      if (!BIT32_GET(flags.flags, video_shader_type_to_flag(types[i])))
            continue;

      if (!string_is_empty(core_name))
         fill_pathname_join_special_ext(s,
               shader_directory, core_name,
               special_name,
               video_shader_get_preset_extension(types[i]),
               len);
      else
      {
         _len = fill_pathname_join(s, shader_directory, special_name, len);
         strlcpy(s + _len, video_shader_get_preset_extension(types[i]), len - _len);
      }

      if (path_is_valid(s))
         return true;
   }

   return false;
}

static size_t video_shader_load_auto_shader_preset(
      const char *video_shader_directory,
      const char *menu_config_directory,
      const char *core_name,
      char *s, size_t len)
{
   if (has_content)
   {
      fill_pathname_parent_dir_name(content_dir_name,
            rarch_path_basename, sizeof(content_dir_name));
      game_name = path_basename(rarch_path_basename);
   }

   dirs[0]                            = menu_config_directory;
   dirs[1]                            = config_file_directory;
   dirs[2]                            = old_presets_directory;

   for (i = 0; i < ARRAY_SIZE(dirs); i++)
   {
      if (has_content)
      {
         /* Game-specific shader preset found? */
         if (video_shader_load_shader_preset_internal(
                  shader_path,
                  sizeof(shader_path),
                  dirs[i], core_name,
                  game_name))
            return strlcpy(s, shader_path, len);

         /* Folder-specific shader preset found? */
         if (video_shader_load_shader_preset_internal(
                  shader_path,
                  sizeof(shader_path),
                  dirs[i], core_name,
                  content_dir_name))
            return strlcpy(s, shader_path, len);
      }

      /* Core-specific shader preset found? */
      if (video_shader_load_shader_preset_internal(
               shader_path,
               sizeof(shader_path),
               dirs[i], core_name,
               core_name))
         return strlcpy(s, shader_path, len);

      /* Global shader preset found? */
      if (video_shader_load_shader_preset_internal(
               shader_path,
               sizeof(shader_path),
               dirs[i], NULL,
               "global"))
         return strlcpy(s, shader_path, len);
   }

   return 0;
}

const char *video_shader_get_current_shader_preset(void)
{
   bool video_shader_enable       = settings->bools.video_shader_enable;
   bool auto_shaders_enable       = settings->bools.auto_shaders_enable;

   if (!video_shader_enable)
      return NULL;

   if (video_st->flags & VIDEO_FLAG_SHADER_PRESETS_NEED_RELOAD)
   {
         if (auto_shaders_enable) /* sets runtime_shader_preset_path */
         {
            if (video_shader_load_auto_shader_preset(
                     settings->paths.directory_video_shader,
                     settings->paths.directory_menu_config,
                     runloop_st->system.info.library_name,
                     runloop_st->runtime_shader_preset_path,
                     sizeof(runloop_st->runtime_shader_preset_path)))
               RARCH_LOG("[Shaders] Specific shader preset found.\\n");
         }
      return runloop_st->runtime_shader_preset_path;
   }
   return NULL;
}
"""

VULKAN_CONTEXT = """\
static uint32_t android_gfx_ctx_vk_get_flags(void *data)
{
   uint32_t flags = 0;

#if defined(HAVE_SLANG) && defined(HAVE_SPIRV_CROSS)
   BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_SLANG);
#endif

   return flags;
}

static void android_gfx_ctx_vk_set_flags(void *data, uint32_t flags) { }
"""

EGL_CONTEXT = """\
static uint32_t android_gfx_ctx_get_flags(void *data)
{
   uint32_t flags = 0;

#ifdef HAVE_GLSL
   BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_GLSL);
#endif

   return flags;
}

static void android_gfx_ctx_set_flags(void *data, uint32_t flags) { }
"""

MANIFEST = """\
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.retroarch"
    android:versionCode="1597175267"
    android:versionName="1.22.2">
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE"/>
    <application
        android:requestLegacyExternalStorage="true">
"""

GRADLE = """\
android {
  compileSdkVersion 30
  defaultConfig {
    minSdkVersion 16
    externalNativeBuild {
      ndkBuild {
        arguments "-j4"
      }
    }
    targetSdkVersion 28
  }
  productFlavors {
    aarch64 {
      applicationIdSuffix '.aarch64'
      ndk {
        abiFilters 'arm64-v8a', 'x86_64'
      }
    }
    playStorePlus {
      minSdkVersion 26
      targetSdkVersion 35
      applicationIdSuffix '.aarch64'
    }
  }
  externalNativeBuild {
    ndkBuild {
      path '../phoenix-common/jni/Android.mk'
    }
  }
}
"""


def tree(**changes):
    files = {
        retroarch.CONFIG: CONFIG,
        retroarch.DEFAULTS: DEFAULTS,
        retroarch.PREFERENCES: PREFERENCES,
        retroarch.PLATFORM: PLATFORM,
        retroarch.RUNLOOP: RUNLOOP,
        retroarch.MANIFEST: MANIFEST,
        retroarch.GRADLE: GRADLE,
        retroarch.ANDROID_MK: ANDROID_MK,
        retroarch.APPLICATION_MK: APPLICATION_MK,
        retroarch.SHADERS: SHADERS,
        retroarch.VULKAN_CONTEXT: VULKAN_CONTEXT,
        retroarch.EGL_CONTEXT: EGL_CONTEXT,
    }
    files.update({getattr(retroarch, name): text for name, text in changes.items()})
    return DictTree(files)


def line_of(text, needle):
    return next(n for n, line in enumerate(text.splitlines(), 1) if needle in line)


def where(needle, text=CONFIG, path=retroarch.CONFIG):
    return f"{path}:{line_of(text, needle)}"


def by_key(scan):
    return {(s.file, s.key): s for s in scan.facts.keys}


def test_retroarch_is_registered():
    assert SCANNERS["retroarch"] is retroarch


def test_keys_come_with_types_and_plain_defaults():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("config_save_on_exit",))] == Key(CFG, ("config_save_on_exit",), "bool", "true")
    assert s[(CFG, ("content_history_size",))] == Key(CFG, ("content_history_size",), "int", "200")
    assert s[(CFG, ("video_scale",))] == Key(CFG, ("video_scale",), "float", "3.0")
    assert s[(CFG, ("system_directory",))] == Key(CFG, ("system_directory",), "path")
    assert s[(CFG, ("audio_driver",))] == Key(CFG, ("audio_driver",), "string")
    assert scan.where[key_item(CFG, ("config_save_on_exit",))] == where('"config_save_on_exit"')


def test_a_default_set_per_platform_is_the_android_builds():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("video_smooth",))].default == "false"
    assert s[(CFG, ("video_shader_enable",))].default == "false"
    assert s[(CFG, ("auto_shaders_enable",))].default == "true"
    assert s[(CFG, ("audio_wasapi_exclusive_mode",))].default is None  # its macro is another platform's
    assert s[(CFG, ("input_autodetect_enable",))].default is None  # not a macro
    assert s[(CFG, ("menu_scale_factor",))].default == "0.75"  # by a name the compiler defines, not Android.mk


def test_of_a_keys_two_lines_the_one_the_build_compiles_gives_the_default():
    scan = retroarch.scan(tree())
    assert by_key(scan)[(CFG, ("video_fullscreen_x",))] == Key(CFG, ("video_fullscreen_x",), "int", "0")
    assert scan.where[key_item(CFG, ("video_fullscreen_x",))] == where("DEFAULT_FULLSCREEN_X, false);")
    assert by_key(scan)[(CFG, ("config_save_on_exit",))].default == "true"  # both compiled: the first


def test_the_build_file_reader_follows_makes_conditionals():
    mk = """\
A := 1
B := $(shell git rev-parse --short HEAD 2>/dev/null)
C := 1 # a comment, not part of the value
export E := 3
ifeq ($(A),1)
   DEFINES += -DANDROID -DTAKEN=2   # -DIN_A_COMMENT
else
   DEFINES += -DNOT_TAKEN
endif
ifneq ($(A),1)
   DEFINES += -DSKIPPED
else
   DEFINES += -DELSE_TAKEN
endif
ifeq ($(UNSET),)
   DEFINES += -DUNSET_IS_EMPTY
endif
ifeq ($(C), 1)
   DEFINES += -DCOMMENT_STRIPPED
endif
ifeq ($(E),3)
   DEFINES += -DEXPORTED
endif
ifeq ($(TARGET_ARCH),arm64)
   DEFINES += -DARM64
endif
ifeq ($(TARGET_ARCH),arm)
   DEFINES += -DARM32
endif
ifeq ($(B),x)
   DEFINES += -DMAYBE_ONE
   D := 1
else
   DEFINES += -DMAYBE_TWO
endif
ifeq ($(D),1)
   DEFINES += -DAFTER_UNKNOWN
endif
ifeq ($(B),x)
   ifeq ($(A),1)
      DEFINES += -DKNOWN_IN_UNKNOWN
   endif
endif
ifeq ($(A),1)
   ifeq ($(A),0)
      DEFINES += -DINNER_SKIPPED
   else
      ifeq ($(B),x)
         DEFINES += -DINNER_MAYBE
      endif
      DEFINES += -DINNER_TAKEN
   endif
endif
ifeq ($(A),0)
   ifeq ($(A),1)
      DEFINES += -DNESTED_IN_SKIPPED
   endif
endif
A += 2
ifeq ($(A),1)
   DEFINES += -DAFTER_APPEND
endif
"""
    defines = retroarch._build_defines(mk.splitlines(), APPLICATION_MK.splitlines(), GRADLE.splitlines())
    passed = {"ANDROID": "1", "TAKEN": "2", "ELSE_TAKEN": "1", "UNSET_IS_EMPTY": "1", "COMMENT_STRIPPED": "1", "EXPORTED": "1", "ARM64": "1", "INNER_TAKEN": "1"}
    maybe = {"MAYBE_ONE", "MAYBE_TWO", "AFTER_UNKNOWN", "KNOWN_IN_UNKNOWN", "INNER_MAYBE", "AFTER_APPEND"}
    assert defines.passed == passed
    assert defines.maybe == maybe
    assert defines.named == passed.keys() | maybe | {"NOT_TAKEN", "SKIPPED", "ARM32", "INNER_SKIPPED", "NESTED_IN_SKIPPED"}


def test_the_video_drivers_default_is_the_one_the_build_compiles():
    scan = retroarch.scan(tree())
    assert by_key(scan)[(CFG, ("video_driver",))] == Key(CFG, ("video_driver",), "string", "gl")
    assert scan.where[key_item(CFG, ("video_driver",))] == where("VIDEO_DEFAULT_DRIVER = VIDEO_GL;")


def test_a_build_without_opengl_defaults_to_vulkan():
    mk = ANDROID_MK.replace("\t   -DHAVE_OPENGLES \\\n", "")
    assert mk != ANDROID_MK
    assert by_key(retroarch.scan(tree(ANDROID_MK=mk)))[(CFG, ("video_driver",))].default == "vulkan"


def test_a_macro_the_build_compiles_twice_has_no_default():
    defaults = DEFAULTS.replace("#define DEFAULT_CONFIG_SAVE_ON_EXIT true", "#define DEFAULT_CONFIG_SAVE_ON_EXIT true\n#define DEFAULT_CONFIG_SAVE_ON_EXIT false")
    assert by_key(retroarch.scan(tree(DEFAULTS=defaults)))[(CFG, ("config_save_on_exit",))].default is None


@pytest.mark.parametrize(
    "name, old, new, message",
    [
        ("DEFAULTS", "defined(_3DS)", "defined(__NEW_OS__)", r"config\.def\.h:3: #if names __NEW_OS__, a compiler's or a system's macro this scanner doesn't know"),
        ("DEFAULTS", "#ifdef RARCH_CONSOLE", "#ifdef HAVE_GIT_VERSION", r"config\.def\.h:8: #if names HAVE_GIT_VERSION, which pkg/android/phoenix-common/jni/Android\.mk passes only under a condition"),
        ("DEFAULTS", "defined(_3DS) || defined(GEKKO)", "defined(_3DS) + 1", r"config\.def\.h:3: can't read #if"),
        ("DEFAULTS", "#ifdef HAVE_WASAPI", "#ifdef __ARM_NEON__", None),  # a name Android.mk passes for another ABI is known
        ("ANDROID_MK", "ifeq ($(GLES),3)", "ifdef GLES", r"Android\.mk:13: can't follow ifdef GLES"),
        ("ANDROID_MK", "ifeq ($(GLES),3)", "ifeq ($(findstring 3,$(GLES)),3)", r"Android\.mk:13: can't follow ifeq"),
        ("ANDROID_MK", "\t   -DANDROID \\\n", "", r"Android\.mk: no -DANDROID"),
        ("ANDROID_MK", "ifeq ($(HAVE_VULKAN),1)", "ifeq ($(HAVE_VULKAN),1)\nifeq ($(X),1)", r"Android\.mk: a conditional never ends"),
        ("ANDROID_MK", "LOCAL_CFLAGS", "endif\nLOCAL_CFLAGS", r"Android\.mk:28: endif with no conditional open"),
        ("GRADLE", "abiFilters 'arm64-v8a', 'x86_64'", "abiFilters 'x86_64'", r"build\.gradle: the aarch64 flavor no longer builds arm64-v8a"),
        ("GRADLE", 'arguments "-j4"', 'arguments "-j4", "GLES=3"', r"build\.gradle:7: ndk-build is given arguments"),
        ("GRADLE", 'arguments "-j4"', 'arguments "-j4",\n          "GLES=3"', r"build\.gradle:7: ndk-build is given arguments"),
        ("GRADLE", 'arguments "-j4"', 'arguments "-j4"\n        cFlags "-DRARCH_CONSOLE"', r"build\.gradle:8: ndk-build is given cFlags"),
        ("GRADLE", "path '../phoenix-common/jni/Android.mk'", "path '../other/jni/Android.mk'", r"build\.gradle:\d+: ndk-build is given path"),
        ("GRADLE", "      path '../phoenix-common/jni/Android.mk'\n", "", r"build\.gradle: ndk-build no longer builds from pkg/android/phoenix-common/jni/Android\.mk"),
        ("APPLICATION_MK", "APP_STL := c++_static", "GLES := 3", r"Application\.mk:6: sets GLES, which pkg/android/phoenix-common/jni/Android\.mk's conditionals read"),
        ("APPLICATION_MK", "APP_STL := c++_static", "APP_CFLAGS := -DRARCH_CONSOLE", r"Application\.mk:6: passes -DRARCH_CONSOLE"),
        ("ANDROID_MK", "   DEFINES += -DHAVE_OPENGLES2\nendif", "   DEFINES += -DHAVE_OPENGLES2\nelse\n   DEFINES += -DHAVE_OPENGLES1\nendif", r"Android\.mk:17: a second else"),
        ("ANDROID_MK", "DEFINES += -DRARCH_MOBILE", "DEFINES := -DRARCH_MOBILE", r"Android\.mk:18: DEFINES is set again"),
        # a name taken away, or passed where the scanner doesn't look
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)", "-std=gnu99 $(DEFINES) -UHAVE_VULKAN", r"Android\.mk:28: -UHAVE_VULKAN takes a name away"),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)", "-std=gnu99 $(DEFINES) -U HAVE_VULKAN", r"Android\.mk:28: -U HAVE_VULKAN"),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)", "-std=gnu99 $(DEFINES) -D HAVE_METAL", r"Android\.mk:28: -D HAVE_METAL"),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)\n", "-std=gnu99 $(DEFINES)\nLOCAL_CFLAGS := $(filter-out -DHAVE_VULKAN,$(LOCAL_CFLAGS))\n", r"Android\.mk:29: can't follow \$\(filter-out "),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)\n", "-std=gnu99 $(DEFINES)\nLOCAL_CFLAGS := ${patsubst -DHAVE_%,,${LOCAL_CFLAGS}}\n", r"Android\.mk:29: can't follow \$\{patsubst "),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)\n", "-std=gnu99 $(DEFINES)\nLOCAL_CFLAGS := -O2\n", r"Android\.mk:29: LOCAL_CFLAGS is set again, after names were passed in it"),
        ("ANDROID_MK", "HAVE_VULKAN := 1\n", "HAVE_VULKAN := 1\ninclude $(LOCAL_PATH)/flags.mk\n", r"Android\.mk:3: can't follow include \$\(LOCAL_PATH\)/flags\.mk"),
        ("ANDROID_MK", "HAVE_VULKAN := 1\n", "HAVE_VULKAN := 1\n-include flags.mk\n", r"Android\.mk:3: can't follow -include flags\.mk"),
        ("ANDROID_MK", "HAVE_VULKAN := 1\n", "HAVE_VULKAN := 1\n$(eval HAVE_VULKAN := 0)\n", r"Android\.mk:3: can't follow \$\(eval"),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)\n", "-std=gnu99 $(DEFINES)\ninclude $(CLEAR_VARS)\n", r"Android\.mk:29: a second module"),
        ("ANDROID_MK", "ifeq ($(TARGET_ARCH_ABI),armeabi-v7a)\n", "ifeq ($(TARGET_ARCH_ABI),armeabi-v7a)\n   include arm.mk\n   DEFINES += -UHAVE_VULKAN $(filter-out -mthumb,$(X))\n", None),  # another ABI's
        ("ANDROID_MK", "HAVE_VULKAN := 1\n", "include $(CLEAR_VARS)\nHAVE_VULKAN := 1\n", None),
        ("ANDROID_MK", "-std=gnu99 $(DEFINES)\n", "-std=gnu99 $(DEFINES)\nLOCAL_CFLAGS := $(subst -O3,-O2,$(LOCAL_CFLAGS))\ninclude $(BUILD_SHARED_LIBRARY)\n", None),
        ("APPLICATION_MK", "APP_STL := c++_static", "APP_CFLAGS := -UHAVE_VULKAN", r"Application\.mk:6: -UHAVE_VULKAN takes a name away"),
        ("APPLICATION_MK", "APP_STL := c++_static", "include flags.mk", r"Application\.mk:6: can't follow include flags\.mk"),
        # and one the source sets for itself, or a condition in a comment
        ("DEFAULTS", "#ifdef HAVE_WASAPI", "#define HAVE_WASAPI 1\n#ifdef HAVE_WASAPI", r"config\.def\.h:\d+: #ifdef asks for HAVE_WASAPI, which line \d+ of the file itself defines"),
        ("CONFIG", "#if defined(HAVE_METAL)\n", "#undef HAVE_OPENGLES\n#if defined(HAVE_METAL)\n", r"configuration\.c:\d+: #elif asks for HAVE_OPENGLES, which line 4 of the file itself undefs"),
        ("CONFIG", "#if defined(HAVE_METAL)\n", "#if defined(HAVE_METAL)\n/*\n#endif\n*/\n", r"configuration\.c:6: #endif in a block comment, or after one"),  # which would leave Vulkan's line alone
        ("CONFIG", '   SETTING_ARRAY("video_driver"', '   /* gone:\n   SETTING_BOOL("fps_old", NULL, true, false, false);\n   */\n   SETTING_ARRAY("video_driver"', r"configuration\.c:\d+: a SETTING_ line in a block comment"),
        ("CONFIG", "            settings->arrays.video_driver,\n            def_video);", "            settings->arrays.video_driver,\n            def_audio);", r"configuration\.c: video_driver no longer takes config_get_default_video"),
        ("CONFIG", "VIDEO_DEFAULT_DRIVER = VIDEO_GL;", "VIDEO_DEFAULT_DRIVER = VIDEO_GL;\nstatic const enum video_driver_enum VIDEO_DEFAULT_DRIVER = VIDEO_NULL;", r"configuration\.c: the build compiles 2 VIDEO_DEFAULT_DRIVER lines, not one"),
        ("CONFIG", 'return "gl";', "return video_gl_name();", r"configuration\.c: config_get_default_video no longer names VIDEO_GL"),
        ("CONFIG", "def_video            = config_get_default_video();", "def_video            = NULL;", r"configuration\.c: video_driver no longer takes config_get_default_video"),
        ("CONFIG", 'SETTING_ARRAY("video_driver"', 'SETTING_ARRAY("video_drv"', r"configuration\.c: video_driver isn't a key"),
    ],
)
def test_a_build_the_scanner_cant_follow_is_a_scanner_problem(name, old, new, message):
    text = globals()[name].replace(old, new)
    assert text != globals()[name]
    if message is None:
        retroarch.scan(tree(**{name: text}))
        return
    with pytest.raises(ScanError, match=message):
        retroarch.scan(tree(**{name: text}))


def test_secrets_are_matched_by_whole_suffix():
    s = by_key(retroarch.scan(tree()))
    assert s[(CFG, ("cheevos_password",))].secret is True
    assert s[(CFG, ("video_smooth",))].secret is False
    assert retroarch.is_secret("netplay_password") and retroarch.is_secret("twitch_stream_key")
    assert retroarch.is_secret("video_stream_url")  # the service's address with the stream key at its end
    assert not retroarch.is_secret("netplay_show_passworded")


def test_binds_cover_every_player_and_each_form():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("input_player1_a",))].type == "keyboard_key"
    assert scan.where[key_item(CFG, ("input_player1_a",))] == where("DECLARE_BIND(a,")
    assert s[(CFG, ("input_player1_a_btn",))].type == "button"
    assert s[(CFG, ("input_player1_a_axis",))].type == "axis"
    assert s[(CFG, ("input_player16_b_mbtn",))].type == "mouse_button"
    assert (CFG, ("input_player17_a",)) not in s


def test_bind_labels_are_read_from_retroarch_cfg_as_text():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("input_player1_a_btn_label",))] == Key(CFG, ("input_player1_a_btn_label",), "string")
    assert s[(CFG, ("input_player16_b_axis_label",))].type == "string"
    assert s[(CFG, ("input_enable_hotkey_btn_label",))].type == "string"
    assert s[(CFG, ("input_save_state_axis_label",))].type == "string"
    assert (CFG, ("input_player1_save_state_btn_label",)) not in s
    assert scan.where[key_item(CFG, ("input_player1_a_btn_label",))] == where("DECLARE_BIND(a,")


def test_per_player_and_per_port_keys_take_their_types():
    s = by_key(retroarch.scan(tree()))
    assert s[(CFG, ("input_player1_reserved_device",))].type == "string"
    assert s[(CFG, ("input_player16_joypad_index",))].type == "int"
    assert s[(CFG, ("network_remote_enable_user_p3",))].type == "bool"


def test_keys_read_or_written_by_name_take_the_read_calls_type():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(CFG, ("log_verbosity",))].type == "bool"
    assert scan.where[key_item(CFG, ("log_verbosity",))] == where('config_get_bool(conf, "log_verbosity"')
    assert s[(CFG, ("video_message_color",))].type == "hex"


def test_the_remap_files_keys_are_listed_once_under_the_core_remap():
    scan = retroarch.scan(tree())
    s = by_key(scan)
    assert s[(REMAP, ("input_player1_btn_b",))] == Key(REMAP, ("input_player1_btn_b",), "int")
    assert s[(REMAP, ("input_player16_key_r3",))].type == "int"
    assert s[(REMAP, ("input_player2_stk_l_x+",))].type == "int"
    assert s[(REMAP, ("input_player2_key_l_x+",))].type == "int"
    assert (REMAP, ("input_player1_btn_l_x+",)) not in s
    assert (REMAP, ("input_player1_stk_b",)) not in s
    assert s[(REMAP, ("input_libretro_device_p2",))].type == "int"
    assert s[(REMAP, ("input_player3_analog_dpad_mode",))].type == "int"
    assert s[(REMAP, ("input_remap_port_p16",))].type == "int"
    assert s[(REMAP, ("input_turbo_enable",))].type == "bool"
    assert s[(REMAP, ("input_turbo_mode",))].type == "int"
    assert (REMAP, ("not_a_saved_key",)) not in s
    assert scan.where[key_item(REMAP, ("input_player1_btn_b",))] == where("char key_strings[")
    assert scan.where[key_item(REMAP, ("input_turbo_mode",))] == where('"input_turbo_mode"')
    assert sum(1 for file, _key in s if file == REMAP) == 16 * (16 * 2 + 8 * 2 + 3) + 7


def test_every_key_is_counted_once():
    # retroarch.cfg: 24 keys, 2 binds x 16 players x 6 forms, 2 hotkeys x 6 forms, 3 per-player or per-port
    # families x 16, 2 keys read by name; core_remap: 823
    scan = retroarch.scan(tree())
    assert sum(1 for s in scan.facts.keys if s.file == CFG) == 24 + 192 + 12 + 48 + 2
    assert len(scan.facts.keys) == 278 + 823


def test_the_data_folder_and_its_launcher_extras():
    scan = retroarch.scan(tree())
    assert scan.facts.places["data"] == Place(
        "folder",
        purpose="data",
        at=(
            Alternative("shared", "RetroArch", "path_access"),
            Alternative("app_external"),
            Alternative("private", when="fallback"),
        ),
        moved_by=(Mover("launcher", name="SDCARD"), Mover("launcher", name="EXTERNAL")),
    )
    assert scan.where[place_item("data")] == where("switch (storage_permissions)", PLATFORM, retroarch.PLATFORM)


def test_retroarch_cfg_is_the_file_its_launcher_passes():
    scan = retroarch.scan(tree())
    assert scan.facts.places[CFG] == Place(
        "file",
        format="retroarch_cfg",
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    )
    assert scan.where[place_item(CFG)] == where('"retroarch.cfg"', PREFERENCES, retroarch.PREFERENCES)


def test_the_folders_under_the_data_folder_each_have_their_key():
    scan = retroarch.scan(tree())
    places = scan.facts.places
    assert places["saves"] == Place("folder", purpose="saves", at=(Alternative("data", "saves"),), moved_by=(Mover("key", CFG, ("savefile_directory",)),))
    assert places["states"].purpose == "states" and places["states"].at[0].path == "states"
    assert places["bios"] == Place("folder", purpose="bios", at=(Alternative("data", "system"),), moved_by=(Mover("key", CFG, ("system_directory",)),))
    assert places["config"] == Place("folder", at=(Alternative("data", "config"),), moved_by=(Mover("key", CFG, ("rgui_config_directory",)),))
    assert places["remaps"] == Place("folder", at=(Alternative("config", "remaps"),), moved_by=(Mover("key", CFG, ("input_remapping_directory",)),))
    assert scan.where[place_item("saves")] == where("g_defaults.dirs[DEFAULT_DIR_SRAM],", PLATFORM, retroarch.PLATFORM)


def test_overrides_stack_and_take_retroarch_cfgs_keys():
    scan = retroarch.scan(tree())
    on = (Condition(CFG, ("auto_overrides_enable",), "true"),)
    assert scan.facts.places["core_override"] == Place(
        "file", format="retroarch_cfg", keys_from=CFG, takes="all", scope="core", layering="stack",
        at=(Alternative("config", "{library_name}/{library_name}.cfg", "key", if_=on),),
    )
    assert scan.facts.places["content_folder_override"].at[0].path == "{library_name}/{content_folder}.cfg"
    assert scan.facts.places["game_override"].at[0].path == "{library_name}/{game}.cfg"
    assert scan.where[place_item("game_override")] == where("bool config_load_override(")


def test_remaps_take_the_most_specific_file_and_may_sort_by_controller():
    scan = retroarch.scan(tree())
    on = Condition(CFG, ("auto_remaps_enable",), "true")
    sorted_ = Condition(CFG, ("input_remap_sort_by_controller_enable",), "true")
    assert scan.facts.places[REMAP] == Place(
        "file", format="retroarch_cfg", keys_from="own", scope="core", layering="first",
        at=(
            Alternative("remaps", "{library_name}/{controller}/{library_name}.rmp", "key", if_=(on, sorted_)),
            Alternative("remaps", "{library_name}/{library_name}.rmp", "key", if_=(on,)),
        ),
    )
    assert scan.facts.places["game_remap"].keys_from == REMAP
    assert scan.facts.places["game_remap"].at[1].path == "{library_name}/{game}.rmp"
    assert scan.facts.places["content_folder_remap"].at[0].path == "{library_name}/{controller}/{content_folder}.rmp"


def test_core_options_are_per_core_unless_global():
    scan = retroarch.scan(tree())
    places = scan.facts.places
    assert places["core_options"] == Place(
        "file", format="retroarch_cfg", keys_from="cores", takes="all", scope="core", layering="first",
        at=(Alternative("config", "{library_name}/{library_name}.opt", "key", if_=(Condition(CFG, ("global_core_options",), "false"),)),),
    )
    game_specific = (Condition(CFG, ("game_specific_options",), "true"),)
    assert places["game_options"].at == (Alternative("config", "{library_name}/{game}.opt", "key", if_=game_specific),)
    assert places["content_folder_options"].at == (Alternative("config", "{library_name}/{content_folder}.opt", "key", if_=game_specific),)
    assert places["global_options"] == Place(
        "file", format="retroarch_cfg", keys_from="cores", takes="all",
        at=(
            Alternative("app_external", "retroarch-core-options.cfg", "key", if_=(Condition(CFG, ("global_core_options",), "true"),)),
            Alternative("private", "retroarch-core-options.cfg", "fallback"),
        ),
        moved_by=(Mover("key", CFG, ("core_options_path",)),),
    )
    assert scan.where[place_item("core_options")] == where("runloop_init_core_options_path(", RUNLOOP, retroarch.RUNLOOP)


def test_one_preset_is_loaded_the_most_specific_while_three_keys_allow():
    scan = retroarch.scan(tree())
    on = (
        Condition(CFG, ("video_shader_enable",), "true"),
        Condition(CFG, ("auto_shaders_enable",), "true"),
        Condition(CFG, ("video_driver",), "vulkan"),
    )
    places = scan.facts.places
    assert places["core_preset"] == Place(
        "file", format="shader_preset", keys_from="shaders", takes="all", scope="core", layering="first",
        at=(Alternative("config", "{library_name}/{library_name}.slangp", "key", if_=on),),
    )
    assert places["content_folder_preset"] == replace(
        places["core_preset"], scope="content_folder", at=(Alternative("config", "{library_name}/{content_folder}.slangp", "key", if_=on),)
    )
    assert places["game_preset"] == replace(
        places["core_preset"], scope="game", at=(Alternative("config", "{library_name}/{game}.slangp", "key", if_=on),)
    )
    assert places["global_preset"] == Place(
        "file", format="shader_preset", keys_from="shaders", takes="all", at=(Alternative("config", "global.slangp", "key", if_=on),)
    )
    assert scan.where[place_item("game_preset")] == where("size_t video_shader_load_auto_shader_preset(", SHADERS, retroarch.SHADERS)
    assert scan.where[place_item("global_preset")] == scan.where[place_item("game_preset")]


def test_the_bundled_shaders_are_in_the_apps_own_folder_and_nothing_moves_them():
    scan = retroarch.scan(tree())
    assert scan.facts.places["bundled_shaders"] == Place("folder", at=(Alternative("private", "shaders"),))
    assert scan.where[place_item("bundled_shaders")] == where("g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir", PLATFORM, retroarch.PLATFORM)


@pytest.mark.parametrize(
    "name, old, new, message",
    [
        ("SHADERS", "dirs[0]                            = menu_config_directory;", "dirs[0]                            = config_file_directory;", "no longer looks in the menu config folder first"),
        ("SHADERS", "dirs[i], core_name,\n                  game_name))", "dirs[i], core_name,\n                  rom_name))", "no longer tries the game's, the content folder's, the core's, then global"),
        ("SHADERS", 'dirs[i], NULL,\n               "global"))\n         return strlcpy(s, shader_path, len);', "dirs[i], NULL,\n               global_name))\n         return strlcpy(s, shader_path, len);", "no longer tries the game's, the content folder's, the core's, then global"),
        ("SHADERS", 'return ".slangp";', "return slang_extension();", "video_shader_get_preset_extension no longer names RARCH_SHADER_SLANG"),
        ("SHADERS", "if (!video_shader_enable)", "if (!shaders_on)", "no longer returns nothing while video_shader_enable is off"),
        ("SHADERS", "if (!video_shader_enable)\n      return NULL;", "if (!video_shader_enable)\n      RARCH_LOG(\"off\");", "no longer returns nothing while video_shader_enable is off"),
        ("SHADERS", "= settings->bools.video_shader_enable;", "= settings->bools.video_shader_on;", "no longer returns nothing while video_shader_enable is off"),
        ("SHADERS", "if (auto_shaders_enable)", "if (true)", "no longer looks for a preset only while auto_shaders_enable is on"),
        ("SHADERS", "settings->paths.directory_video_shader,\n                     settings->paths.directory_menu_config,", "settings->paths.directory_menu_config,\n                     settings->paths.directory_video_shader,", "no longer looks for a preset only while auto_shaders_enable is on"),
        ("SHADERS", "const char *video_shader_directory,\n      const char *menu_config_directory,", "const char *menu_config_directory,\n      const char *video_shader_directory,", "no longer looks in the menu config folder first"),
        ("SHADERS", "game_name))\n            return strlcpy(s, shader_path, len);", "game_name))\n            found = strlcpy(s, shader_path, len);", "no longer tries the game's, the content folder's, the core's, then global"),
        ("SHADERS", "game_name = path_basename(rarch_path_basename);", "game_name = rarch_path_basename;", "no longer names a preset after the game's file or its folder"),
        ("SHADERS", "RARCH_SHADER_SLANG, RARCH_SHADER_GLSL, RARCH_SHADER_CG", "RARCH_SHADER_GLSL, RARCH_SHADER_CG", "no longer tries Slang presets"),
        ("SHADERS", "shader_directory, core_name,\n               special_name,", "shader_directory, special_name,\n               core_name,", "no longer builds a preset's path from the folder, the core's name, the name and the extension"),
        ("SHADERS", "fill_pathname_join(s, shader_directory, special_name, len);", "fill_pathname_join(s, shader_directory, core_name, len);", "no longer builds a preset's path from the folder, the core's name, the name and the extension"),
        ("SHADERS", "if (!BIT32_GET(flags.flags, video_shader_type_to_flag(types[i])))\n            continue;", "", "no longer goes by the video context's flags"),
        ("SHADERS", "static bool video_shader_load_shader_preset_internal(", "static bool video_shader_find_preset(", "no function video_shader_load_shader_preset_internal"),
        ("VULKAN_CONTEXT", "defined(HAVE_SLANG) && defined(HAVE_SPIRV_CROSS)", "defined(HAVE_SLANG) && defined(HAVE_HLSL)", "the Vulkan context no longer takes Slang presets"),
        ("EGL_CONTEXT", "BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_GLSL);", "BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_GLSL);\n   BIT32_SET(flags, GFX_CTX_FLAGS_SHADERS_SLANG);", "the OpenGL ES context takes Slang presets now"),
        ("CONFIG", 'SETTING_BOOL("auto_shaders_enable"', 'SETTING_BOOL("auto_shader_presets"', "auto_shaders_enable isn't a key"),
        ("CONFIG", 'return "vulkan";', "return vulkan_name();", "config_get_default_video no longer names VIDEO_VULKAN"),
        ("PLATFORM", "g_defaults.dirs[DEFAULT_DIR_SHADER], app_dir", "g_defaults.dirs[DEFAULT_DIR_SHADER], parent_path", "can't find the bundled shaders' folder"),
        ("PLATFORM", '"DATADIR"', '"DATA_DIR"', "can't find the bundled shaders' folder"),
        ("PREFERENCES", '"bundle_assets_dst_path"', '"assets_dst_path"', "the launcher no longer sets bundle_assets_dst_path"),
        ("PREFERENCES", "ctx.getApplicationInfo().dataDir", "ctx.getFilesDir().getParent()", "the launcher no longer sets bundle_assets_dst_path"),
    ],
)
def test_a_preset_reader_that_moved_is_a_scanner_problem(name, old, new, message):
    text = globals()[name].replace(old, new)
    assert text != globals()[name]
    with pytest.raises(ScanError, match=re.escape(message)):
        retroarch.scan(tree(**{name: text}))


def test_build_version_and_controllers():
    scan = retroarch.scan(tree())
    assert scan.facts.build == Build("com.retroarch.aarch64", "aarch64", 28)
    assert scan.where["build"] == f"{where('package=', MANIFEST, retroarch.MANIFEST)}, {where('targetSdkVersion 28', GRADLE, retroarch.GRADLE)}"
    assert scan.facts.version == "1.22.2"
    assert scan.where["version"] == where("versionName", MANIFEST, retroarch.MANIFEST)
    assert scan.facts.input == Input("by_name", "input_enable_hotkey")
    assert scan.where["input"] == where("enable_hotkey,")


def test_the_aarch64_flavors_own_target_sdk_wins():
    gradle = GRADLE.replace("applicationIdSuffix '.aarch64'\n      ndk {", "applicationIdSuffix '.aarch64'\n      targetSdkVersion 30\n      ndk {")
    assert gradle != GRADLE
    assert retroarch.scan(tree(GRADLE=gradle)).facts.build.target_sdk == 30


def test_a_config_with_no_keys_is_a_scanner_problem():
    with pytest.raises(ScanError, match="no keys found"):
        retroarch.scan(tree(CONFIG="/* moved elsewhere */\n"))


def test_a_config_path_that_moved_is_a_scanner_problem():
    with pytest.raises(ScanError, match="can't find where retroarch.cfg lives"):
        retroarch.scan(tree(PREFERENCES="public class UserPreferences {}\n"))


def test_a_folder_whose_key_is_gone_is_a_scanner_problem():
    with pytest.raises(ScanError, match="savefile_directory isn't a key"):
        retroarch.scan(tree(CONFIG=CONFIG.replace('SETTING_PATH("savefile_directory"', 'SETTING_PATH("savefile_dir"')))


def test_changed_remap_suffixes_are_a_scanner_problem():
    with pytest.raises(ScanError, match="remap key suffixes"):
        retroarch.scan(tree(CONFIG=CONFIG.replace('strlcpy(s3 + _len, "_stk"', 'strlcpy(s3 + _len, "_analog"')))


def test_key_strings_that_never_close_are_a_scanner_problem():
    config = CONFIG.replace('"r_y+",   "r_y-"\n   };', '"r_y+",   "r_y-"\n   }')
    assert config != CONFIG
    with pytest.raises(ScanError, match=r"configuration\.c: input_remapping_save_file's key_strings never closes"):
        retroarch.scan(tree(CONFIG=config))


def test_a_bind_map_with_no_player_binds_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"configuration\.c: no DECLARE_BIND"):
        retroarch.scan(tree(CONFIG=CONFIG.replace("DECLARE_BIND(", "DECLARE_PAD_BIND(")))


@pytest.mark.parametrize(
    "old, new",
    [
        ('SETTING_UINT("content_history_size"', 'SETTING_UINT32("content_history_size"'),
        ('SETTING_FLOAT("video_scale",                  &', 'SETTING_FLOAT("video_scale",\n      &'),
    ],
    ids=["a new type", "wrapped over lines"],
)
def test_a_setting_line_the_scanner_cant_read_is_a_scanner_problem(old, new):
    config = CONFIG.replace(old, new)
    assert config != CONFIG
    with pytest.raises(ScanError, match=rf"configuration\.c:{line_of(config, new.splitlines()[0])}: can't read this SETTING_ line"):
        retroarch.scan(tree(CONFIG=config))


@pytest.mark.parametrize(
    "old, new, message",
    [
        ('"btn_label"', '"btn_text"', "input_config_parse_joy_button no longer reads the btn_label form"),
        ('"axis_label"', '"axis_text"', "input_config_parse_joy_axis no longer reads the axis_label form"),
        ("void input_config_parse_joy_axis(", "void input_config_read_joy_axis(", "no function input_config_parse_joy_axis"),
    ],
    ids=["no btn_label", "no axis_label", "function renamed"],
)
def test_a_bind_label_reader_that_changed_is_a_scanner_problem(old, new, message):
    config = CONFIG.replace(old, new)
    assert config != CONFIG
    with pytest.raises(ScanError, match=rf"configuration\.c: {message}"):
        retroarch.scan(tree(CONFIG=config))


def test_a_defaults_file_with_no_defaults_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"config\.def\.h: no DEFAULT_"):
        retroarch.scan(tree(DEFAULTS="/* moved elsewhere */\n"))


@pytest.mark.parametrize(
    "old, new",
    [
        ('"l3",     "r3",', '"l3",     "r3",     "m",'),
        ("key_strings[RARCH_FIRST_CUSTOM_BIND + 8]", "key_strings[RARCH_ANALOG_BIND_LIST_END]"),
    ],
    ids=["one string more", "declared another way"],
)
def test_key_strings_of_another_count_are_a_scanner_problem(old, new):
    config = CONFIG.replace(old, new)
    assert config != CONFIG
    with pytest.raises(ScanError, match=r"configuration\.c: input_remapping_save_file's key_strings"):
        retroarch.scan(tree(CONFIG=config))


SOURCE_SETS = "  sourceSets {\n    aarch64 {\n      res.srcDirs = ['res', 'res64']\n    }\n  }\n"


def test_an_aarch64_block_outside_product_flavors_isnt_the_flavor():
    gradle = GRADLE.replace("  productFlavors {", SOURCE_SETS + "  productFlavors {")
    scan = retroarch.scan(tree(GRADLE=gradle))
    assert scan.facts.build == Build("com.retroarch.aarch64", "aarch64", 28)
    assert scan.where["build"].endswith(f"{retroarch.GRADLE}:{line_of(gradle, 'targetSdkVersion 28')}")


def test_a_flavor_missing_from_product_flavors_is_a_scanner_problem():
    gradle = GRADLE.replace("    aarch64 {\n      applicationIdSuffix '.aarch64'\n      ndk {\n        abiFilters 'arm64-v8a', 'x86_64'\n      }\n    }\n", "")
    assert gradle != GRADLE
    gradle = gradle.replace("  productFlavors {", SOURCE_SETS + "  productFlavors {")
    with pytest.raises(ScanError, match=r"build\.gradle: no aarch64 block in productFlavors"):
        retroarch.scan(tree(GRADLE=gradle))


def test_the_target_sdk_falls_back_to_default_config_only():
    with pytest.raises(ScanError, match=r"build\.gradle: no targetSdkVersion in the aarch64 flavor or defaultConfig"):
        retroarch.scan(tree(GRADLE=GRADLE.replace("    targetSdkVersion 28", "    targetSdk 28")))


def test_a_missing_configfile_extra_names_the_file_it_was_looked_for_in():
    with pytest.raises(ScanError, match=r"frontend/drivers/platform_unix\.c: the launcher extra CONFIGFILE is gone"):
        retroarch.scan(tree(PLATFORM=PLATFORM.replace('"CONFIGFILE"', '"CONFIG_FILE"')))


def test_input_with_no_autodetect_switch_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"configuration\.c: no input_autodetect_enable key"):
        retroarch.scan(tree(CONFIG=CONFIG.replace('"input_autodetect_enable"', '"input_autodetect"')))
