from reap.access import ALL_FILES, LEGACY, MANAGE, READ, SCOPED, WRITE, Access, predict, read, storage_model
from reap.apk.inspect import inspect_apk
from reap.install.grants import storage_grants
from tests.apkbuild import make_apk
from tests.fakes import FakeDevice

# Target 29: the SDK alone says scoped, and dumpsys doesn't show the legacy flag; the LEGACY_STORAGE op does.
DUMPSYS_BOTH_GRANTED = """Packages:
  Package [com.retroarch.aarch64] (abc):
    userId=10234
    versionCode=1759000000 minSdk=21 targetSdk=29
    versionName=1.22.2_GIT
    requested permissions:
      android.permission.READ_EXTERNAL_STORAGE
      android.permission.WRITE_EXTERNAL_STORAGE
    User 0: ...
      runtime permissions:
        android.permission.READ_EXTERNAL_STORAGE: granted=true, flags=[ USER_SET]
        android.permission.WRITE_EXTERNAL_STORAGE: granted=true, flags=[ USER_SET]
"""

DUMPSYS_ALL_FILES = """Packages:
  Package [org.es_de.frontend] (def):
    userId=10240
    versionCode=50 minSdk=28 targetSdk=34
    versionName=3.4.0
    requested permissions:
      android.permission.MANAGE_EXTERNAL_STORAGE
"""


def inspected(tmp_path, **manifest):
    path = tmp_path / "app.apk"
    path.write_bytes(make_apk("org.example", 1, **manifest))
    return inspect_apk(path)


def test_storage_model_follows_androids_rules():
    assert storage_model(28, False, False, 33) == LEGACY and storage_model(29, True, False, 33) == LEGACY
    assert storage_model(29, False, False, 33) == SCOPED and storage_model(30, True, False, 33) == SCOPED
    assert storage_model(36, False, True, 33) == ALL_FILES and storage_model(33, False, False, 28) == LEGACY


def test_on_sdk_28_and_lower_every_app_has_legacy_storage_and_no_all_files_access():
    assert storage_model(36, False, True, 28) == LEGACY and storage_model(30, False, False, 27) == LEGACY


def test_on_sdk_29_the_target_decides_and_there_is_no_all_files_access():
    assert storage_model(28, False, False, 29) == LEGACY and storage_model(29, True, False, 29) == LEGACY
    assert storage_model(29, False, False, 29) == SCOPED and storage_model(33, False, True, 29) == SCOPED


def test_predict_retroarch_with_its_grants_planned(tmp_path):
    access = predict(inspected(tmp_path, target_sdk=28, permissions=((READ, None), (WRITE, None))), 33, {READ, WRITE})
    assert access == Access(LEGACY, True, True)
    assert access.can_write("primary") and access.can_read("removable") and not access.can_write("removable")


def test_predict_esde_without_its_app_op_planned_cannot_reach_by_path(tmp_path):
    access = predict(inspected(tmp_path, target_sdk=34, permissions=((MANAGE, None),)), 33, set())
    assert access == Access(ALL_FILES, False, True)
    assert not access.can_read("primary")


def test_a_permission_capped_below_the_device_is_not_requested(tmp_path):
    capped = inspected(tmp_path, target_sdk=28, permissions=((READ, None), (WRITE, 28)))
    assert predict(capped, 33, {READ, WRITE}) == Access(LEGACY, False, True)
    assert storage_grants(capped, 33) == ()


def test_read_takes_the_device_over_the_apk():
    dev = FakeDevice(dumpsys={"com.retroarch.aarch64": DUMPSYS_BOTH_GRANTED})
    dev.on("appops get com.retroarch.aarch64 MANAGE_EXTERNAL_STORAGE", lambda c: "No operations.\n")
    dev.on("appops get com.retroarch.aarch64 LEGACY_STORAGE", lambda c: "LEGACY_STORAGE: allow\n")
    assert read(dev, "com.retroarch.aarch64", 33) == Access(LEGACY, True, False)


def test_read_an_all_files_app_with_its_app_op_reaches_both_volumes():
    dev = FakeDevice(dumpsys={"org.es_de.frontend": DUMPSYS_ALL_FILES})
    dev.on("appops get org.es_de.frontend MANAGE_EXTERNAL_STORAGE", lambda c: "MANAGE_EXTERNAL_STORAGE: allow\n")
    access = read(dev, "org.es_de.frontend", 33)
    assert access == Access(ALL_FILES, True, False)
    assert all(access.can_read(v) and access.can_write(v) for v in ("primary", "removable"))


def test_read_an_all_files_app_without_its_app_op_is_not_granted_by_the_storage_permissions():
    both = DUMPSYS_ALL_FILES + (
        "      android.permission.READ_EXTERNAL_STORAGE\n      android.permission.WRITE_EXTERNAL_STORAGE\n"
        "    User 0: ...\n      runtime permissions:\n"
        "        android.permission.READ_EXTERNAL_STORAGE: granted=true, flags=[ USER_SET]\n"
        "        android.permission.WRITE_EXTERNAL_STORAGE: granted=true, flags=[ USER_SET]\n"
    )
    dev = FakeDevice(dumpsys={"org.es_de.frontend": both})
    dev.on("appops get org.es_de.frontend MANAGE_EXTERNAL_STORAGE", lambda c: "MANAGE_EXTERNAL_STORAGE: default\n")
    assert read(dev, "org.es_de.frontend", 33) == Access(ALL_FILES, False, False)


def test_read_on_sdk_29_asks_the_legacy_op_of_an_app_that_requests_manage():
    dev = FakeDevice(dumpsys={"org.es_de.frontend": DUMPSYS_ALL_FILES.replace("targetSdk=34", "targetSdk=29")})
    dev.on("appops get org.es_de.frontend LEGACY_STORAGE", lambda c: "LEGACY_STORAGE: allow\n")
    assert read(dev, "org.es_de.frontend", 29).model == LEGACY


def test_read_of_an_app_not_installed_is_none():
    assert read(FakeDevice(), "com.retroarch.aarch64", 33) is None
