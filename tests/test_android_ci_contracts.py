from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


class AndroidAndCIContractTests(unittest.TestCase):
    def test_manifest_declares_notification_and_projection_foreground_permissions(self):
        manifest = ET.parse(ROOT / "android/app/src/main/AndroidManifest.xml").getroot()
        permissions = {element.attrib.get(ANDROID_NS + "name") for element in manifest.findall("uses-permission")}
        self.assertIn("android.permission.POST_NOTIFICATIONS", permissions)
        self.assertIn("android.permission.FOREGROUND_SERVICE", permissions)
        self.assertIn("android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION", permissions)

    def test_activity_requests_notification_permission_before_projection(self):
        source = (ROOT / "android/app/src/main/java/com/lucijk60/expertassistant/MainActivity.kt").read_text(encoding="utf-8")
        self.assertIn("ActivityResultContracts.RequestPermission()", source)
        self.assertIn("notificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)", source)
        self.assertIn("launchCaptureConsent()", source)

    def test_android_session_service_uses_identity_guard_and_resize_callback(self):
        source = (ROOT / "android/app/src/main/java/com/lucijk60/expertassistant/ProjectionService.kt").read_text(encoding="utf-8")
        self.assertIn("sessions.isCurrent(session)", source)
        self.assertIn("sessions.finish(session)", source)
        self.assertIn("onCapturedContentResize", source)
        self.assertIn("shutdownNow()", source)

    def test_python_and_android_ci_are_limited_to_master_pushes_and_prs(self):
        for workflow in ("python-app.yml", "android-build.yml"):
            with self.subTest(workflow=workflow):
                text = (ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8")
                self.assertIn('push:\n    branches: ["master"]', text)
                self.assertIn('pull_request:\n    branches: ["master"]', text)

    def test_gemini_secret_is_scoped_to_safe_server_side_smoke_step(self):
        workflow = (ROOT / ".github/workflows/python-app.yml").read_text(encoding="utf-8")
        self.assertIn("secrets.GEMINI_API_KEY", workflow)
        self.assertIn("python -m signal_assistant.gemini_smoke", workflow)
        self.assertIn("GEMINI_MODEL: gemini-3.5-flash-lite", workflow)
        self.assertNotIn("echo $GEMINI_API_KEY", workflow)
        android_sources = "\n".join(
            path.read_text(encoding="utf-8")
            for path in (ROOT / "android/app/src/main").rglob("*")
            if path.is_file() and path.suffix in {".kt", ".xml"}
        )
        self.assertNotIn("GEMINI_API_KEY", android_sources)


if __name__ == "__main__":
    unittest.main()
