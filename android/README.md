# FileTweek for Android

Native Android companion to the Python FileTweek desktop and CLI application. Package ID: `com.kaiwalyaai.filetweek`. Android 8.0+; targets API 36. No runtime libraries, network permission, advertising, analytics, or broad storage permission.

## Features

- Choose a folder through Android's Storage Access Framework. Access is limited to the selected document tree for the activity session.
- Duplicate finder scans subfolders and compares SHA-256 content, using file size to reduce reads. Choose the newest, oldest or first path as the retained copy, then select extra copies. Deletion is permanent and requires confirmation. The retained and extra copies are rehashed before each deletion. Files with unknown metadata or inaccessible content may be missed. No operation can guarantee safety if another app changes files concurrently.
- Organizer previews moves of files directly inside the chosen folder into category, extension or modified-month subfolders. Existing filenames are skipped and the source is checked again. Providers without move support are skipped; no copy-and-delete fallback. Existing subfolders are not reorganized.
- Folder comparison previews missing files or matching relative paths that meet a newer, larger or different-content rule. Comparison does not replace files on Android; use the desktop edition for replacement.
- Review screens show at most 500 changes at a time. Scan again to process another batch. Use device backups for important files.

## Build and install

Use JDK 17, Gradle 8.13 and Android SDK platform 36. Open `android/` in Android Studio or run:

```sh
cd android
gradle assembleDebug bundleRelease
```

The debug APK can be installed on a test device using Android Studio or `adb install -r app/build/outputs/apk/debug/app-debug.apk`. The release bundle is unsigned unless signing environment variables are supplied. GitHub Actions builds and uploads both artifacts once the Android workflow passes.

## Google Play release

1. Test on physical devices, including Android 14 and 16: select a sample folder, scan nested duplicate files, deselect individual copies, confirm deletion, verify the keeper survives, organize files and check collisions. Test cancelled picker and providers without move/delete support. Do not use personal files during testing.
2. Create an upload keystore locally in Android Studio or with `keytool` and keep it private and backed up. Do not commit it. In Android Studio, use Build > Generate Signed Bundle / APK > Android App Bundle, or supply `FILETWEEK_KEYSTORE` (absolute path), `FILETWEEK_STORE_PASSWORD`, `FILETWEEK_KEY_ALIAS`, `FILETWEEK_KEY_PASSWORD` to Gradle and run `gradle bundleRelease`.
3. In Play Console create an app named FileTweek, choose the application type App and category Tools, and complete content rating, app access, ads, data safety and privacy disclosures. Upload the signed AAB to internal testing first. Supply store graphics/screenshots from the actual app. Complete any Play Console testing or account requirements before production.
4. Publish the privacy policy at an externally accessible URL and enter it in Play Console. Increment `versionCode` on later releases. The repository does not store or create a production upload key.

Suggested short description: Find duplicate files and organize folders safely on your device.
