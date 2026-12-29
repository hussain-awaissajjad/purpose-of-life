"""Try the hadith checker's listening on the laptop, with a sound or video file.

Usage:  python scripts/listen.py "C:\\Users\\you\\Downloads\\hadith clip.mp4"
        python scripts/listen.py clip.mp4 --check          (then look it up in the 9 books)
        python scripts/listen.py clip.mp4 --start 45       (a long video: 30 seconds from 0:45)

Any sound or video file works (.mp4, .mp3, .m4a, .ogg, .opus, .webm, .wav), for example a
WhatsApp video saved to the laptop. Whisper (pol/listen.py) writes what is said and says which
language it is: the same thing the phone gets when someone taps the microphone on the Check
page. Needs, once:   pip install faster-whisper "av<19"
The first run downloads the model (POL_WHISPER_MODEL, "small" by default: about 0.5 GB).
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

from pol.listen import Listener


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--check", action="store_true", help="then check the text in the 9 books")
    ap.add_argument("--start", type=float, default=0.0, help="where to start, in seconds")
    args = ap.parse_args()
    if not args.file.is_file():
        sys.exit(f"No file at {args.file}\nPut the path of a real sound or video file, in "
                 'quotes if it has spaces: python scripts/listen.py "C:\\path\\to\\clip.mp4"')
    try:
        from faster_whisper import decode_audio
        sound = decode_audio(str(args.file))  # 16,000 samples a second
    except ImportError:
        sys.exit('Listening is off: pip install faster-whisper "av<19"')
    except Exception as e:
        sys.exit(f"Could not open the sound in {args.file.name}: {e}")
    a, total = int(args.start * 16000), len(sound) / 16000
    sound = sound[a:a + 30 * 16000]
    if total > 30:
        print(f"The file is {total:.0f} s long: using 30 s from {args.start:g} s "
              "(the phone also listens up to 30 s). Choose another part with --start.")
    lis = Listener()
    print(f"Loading {lis.status()['model']} (the first time it downloads its model)...")
    lis.load_in_background()
    while not lis.status()["ready"] and "loading" in lis.status()["why"]:
        time.sleep(0.5)
    if not lis.status()["ready"]:
        sys.exit("Listening is off: " + lis.status()["why"])
    r = lis.transcribe(sound)
    print(f"\nHeard ({r['language_name']}, {r['confidence']:.0%} sure, {r['seconds']} s of sound, "
          f"{r['took']} s to write):\n  {r['text'] or '(nothing clear)'}")
    if args.check and r["text"]:
        check = Path(__file__).with_name("check_hadith.py")
        subprocess.run([sys.executable, str(check), r["text"]])


if __name__ == "__main__":
    main()
