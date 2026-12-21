# Android screen capture: experimental status

Android screen capture is experimental and is not a chart-recognition feature. The app obtains MediaProjection consent for each session, requires the visible foreground-service notification permission on Android 13 and later, keeps captured frames in memory only long enough to inspect basic dimensions/buffer availability, and sends no screenshot pixels to Python or any network service. The signal remains `WAIT` because chart recognition and validated price extraction are not implemented.

The service now treats each projection, virtual display, ImageReader, callback, capture thread, and bridge executor as one identity-owned session. Setup and teardown are serialized on the Android main thread; stale callbacks and late bridge completions are ignored, cleanup is idempotent, and captured-content resize callbacks recreate the image surface. Notification permission is checked before capture and checked again by the service.

## Verification status

JVM tests cover the Android 13 notification-permission policy and session identity/idempotent-teardown guard. They do not run Android's system UI or MediaProjection service on a device. No Android handset or emulator is available in the current execution environment, and no local Android SDK/Gradle installation is present. The Android build and JVM test workflow has not yet run for these changes; no claim of a successful build or device test is made.

The following scenarios remain untested on real Android hardware and should be exercised before treating capture as production-ready:

- Grant, deny, and later revoke `POST_NOTIFICATIONS` on Android 13+; verify denied permission prevents capture and the active notification is visible when granted.
- Grant and deny MediaProjection consent; stop via the app and the notification action; verify the projection, display, reader, thread, and notification all stop.
- Revoke MediaProjection access from system UI, lock/unlock the device, rotate or resize the captured content, and switch foreground apps during capture.
- Rapidly stop and restart sessions; deliver delayed callbacks and bridge responses; confirm an older session cannot change the newer session's state.
- Exercise low-memory/process death, service recreation, app backgrounding, notification-channel settings, and supported Android OEM variations.
- Verify overlay permission lifecycle separately. The overlay does not provide chart recognition and must continue to display `WAIT`.

Until those tests are completed, use capture only as an experimental, user-consented observation scaffold. It is not a validated signal source and must not be interpreted as a trading recommendation.
