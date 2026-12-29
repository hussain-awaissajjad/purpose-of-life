"""Build the offline data bundle the app reads (app/data/), and copy the app for Android.

Usage:  python scripts/build_mobile.py            # app/data/ for the laptop server and website
        python scripts/build_mobile.py --android  # also copies the app into mobile/www/

Run it again whenever the questions, tafsir, hadith or Tafheem change.
"""

import argparse
import shutil
from pathlib import Path

from pol import hadith as hadith_lib
from pol import tafheem as tafheem_lib
from pol import tafsir as tafsir_lib
from pol.hadith import HadithStore
from pol.mobile import BUNDLE, build_bundle
from pol.tafheem import TafheemStore
from pol.tafsir import TafsirStore

APP = Path("app")
WWW = Path("mobile/www")
ROOT_GRADLE = Path("mobile/android/build.gradle")
# mobile/android/build.gradle as Capacitor makes it. If the Cordova plugins' build.gradle ends up
# here instead, Gradle stops with "unknown property 'cdvPluginPostBuildExtras'".
ROOT_GRADLE_TEXT = """\
// Top-level build file where you can add configuration options common to all sub-projects/modules.

buildscript {
    
    repositories {
        google()
        mavenCentral()
    }
    dependencies {
        classpath 'com.android.tools.build:gradle:9.4.1'
        classpath 'com.google.gms:google-services:4.5.0'

        // NOTE: Do not place your application dependencies here; they belong
        // in the individual module build.gradle files
    }
}

apply from: "variables.gradle"

allprojects {
    repositories {
        google()
        mavenCentral()
    }
}

task clean(type: Delete) {
    delete rootProject.buildDir
}
"""


def fix_root_gradle() -> None:
    """Put back the project's own build.gradle when the plugins' one has taken its place."""
    text = ROOT_GRADLE.read_text(encoding="utf-8") if ROOT_GRADLE.exists() else ""
    if "cdvPluginPostBuildExtras" in text:
        ROOT_GRADLE.write_text(ROOT_GRADLE_TEXT, encoding="utf-8")
        print(f"Fixed {ROOT_GRADLE}: it held the Cordova plugins' build file "
              "(the 'cdvPluginPostBuildExtras' error)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--android", action="store_true", help="also copy the app to mobile/www")
    args = ap.parse_args()

    tafsir = TafsirStore.load() if tafsir_lib.OUT.exists() else None
    hadith = HadithStore.load() if hadith_lib.OUT.exists() else None
    manifest = tafheem_lib.OUT / "manifest.json"
    tafheem = None
    if manifest.exists():
        tafheem = TafheemStore(TafheemStore.load().manifest, url_prefix="data/tafheem/")
    for name, store, script in (("tafsir", tafsir, "import_tafsir.py"),
                                ("hadith", hadith, "import_hadith.py"),
                                ("Tafheem", tafheem, "import_tafheem.py")):
        if store is None:
            print(f"  WARNING: no {name} in the app: run python scripts/{script} first, "
                  "then this script again")
    if tafsir is not None:
        names = [e["name"] + " (" + e["language"] + ")" for e in tafsir.library["editions"]]
        print(f"  Tafsirs in the app: Tafheem ul Quran + {len(names)}: {', '.join(names)}")
    print("Training Model A on all training questions and building the bundle...")
    b = build_bundle(BUNDLE, tafsir=tafsir, hadith=hadith, tafheem=tafheem,
                     tafheem_dir=tafheem_lib.OUT)
    size = sum(f.stat().st_size for f in BUNDLE.rglob("*") if f.is_file()) / 1e6
    print(f"Saved {BUNDLE}: {b['ayat']} ayat, {b['passages']} tafsir passages, "
          f"{b['hadith']} hadith, {b['related']} related ayat, {len(b['files'])} files, "
          f"{size:.1f} MB")
    if b.get("books"):
        bk = b["books"]
        print(f"  Hadith checker: {bk['count']:,} hadith from {bk['books']} books")
    else:
        print("  Hadith checker: the books are not downloaded "
              "(python scripts/fetch_hadith_books.py)")
    nz = b["namaz"]
    print(f"  Namaz: {nz['study']} tafsir sections, {nz['hadith']} hadith and {nz['related']} "
          "related ayat about Al-Fatihah in namaz")
    if b["hadith_quoted"]:
        print(f"  The tafsirs quote the hadith in {b['hadith_quoted']} places "
              "(shown on each hadith with 'show where')")
    for p in b["related_problems"]:  # a related ayah whose proof could not be checked is left out
        print(f"  WARNING: related ayah left out: {p}")

    if args.android:
        if WWW.exists():
            shutil.rmtree(WWW)
        shutil.copytree(APP, WWW)
        fix_root_gradle()
        print(f"Copied the app to {WWW}. Next: cd mobile, then npx cap sync android")


if __name__ == "__main__":
    main()
