# mobile: the Android app

The Android app is the web app in `../app/`, wrapped by Capacitor 9 (target Android API 37,
minimum Android 8). All Qur'an text, tafsir, hadith and Tafheem pages are inside the app, and
Model A answers on the phone. When Model D's server is reachable, the app asks Model D instead.

## One-time setup on Windows
1. Node.js 24 LTS:  `winget install OpenJS.NodeJS.LTS`  (check: `node --version` shows v24 or later)
2. Android Studio (latest): https://developer.android.com/studio. Open it once and let it
   install the Android SDK. In SDK Manager, tick "Android API 37".
3. In this folder: `npm install`

## Every build
From the project folder (`purpose-of-life`):
```
python scripts/build_mobile.py --android
cd mobile
npx cap sync android
npx cap open android
```
In Android Studio:
- Try it on your phone: phone in Developer mode with USB debugging on, plug in, press Run.
- For Google Play: Build > Generate Signed App Bundle or APK > Android App Bundle > Create new
  key store (first time) > release. The .aab is in `android/app/release/`.
  KEEP THE KEY STORE FILE AND ITS PASSWORD SAFE (two copies). Losing it means you cannot update.
- Before every new upload, raise `versionCode` in `android/app/build.gradle` (1, 2, 3...).

## Model D from the app
Edit `../app/config.json`:
- `server_url`: a fixed server address, or
- `server_config_url`: the raw link to `server.json` in a public GitHub repo or gist
  (for example `https://raw.githubusercontent.com/<you>/<repo>/main/server.json`).
  `python scripts/go_online.py --push` writes and pushes that file, so the app follows the
  laptop's new tunnel address without a new build.
Without a reachable server, the app still works: Model A answers on the phone.

The app id `com.purposeoflife.app` is in `capacitor.config.json` and `android/app/build.gradle`.
It can never change after the first upload to Google Play, so change it before then if you want.
