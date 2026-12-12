"""Build a clearly labeled, local synthetic CTA rehearsal; never called for live input."""
import shutil
import subprocess
import wave

from .media import MediaError

DEFAULT_QUOTE = "Intră pe linkul din bio pentru hackathonul Hackstage!"


def build_demo(directory, ffmpeg, phrase=None, language="ro"):
    phrase = phrase or DEFAULT_QUOTE
    # Only controlled/operator text; hand it to TTS on stdin instead of command options.
    if not phrase.isprintable() or len(phrase) > 160 or not 2 <= len(phrase.split()) <= 14:
        raise ValueError("Demo phrase must be 2–14 words.")
    wav = directory / "voice.wav"
    if shutil.which("say"):
        argv = ["say", "-r", "145", "-o", str(wav), "--file-format=WAVE", "--data-format=LEI16@22050"]
        if language == "ro":
            argv += ["-v", "Ioana"]
    elif shutil.which("espeak-ng") or shutil.which("espeak"):
        argv = [shutil.which("espeak-ng") or shutil.which("espeak"), "-s", "145",
                "-v", "ro" if language == "ro" else "en", "-w", str(wav), "--stdin"]
    else:
        raise MediaError("The synthetic CTA demo needs macOS say or Linux espeak-ng.")
    try:
        subprocess.run(argv, input=phrase.encode(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=20, check=True)
        with wave.open(str(wav), "rb") as voice:
            duration = voice.getnframes()/voice.getframerate()
    except (subprocess.SubprocessError, OSError, wave.Error) as err:
        raise MediaError("Could not synthesize the demo line; choose a supported local voice.") from err
    if not 0.1 <= duration <= 11:
        raise MediaError("The spoken line must fit inside the demo clip. Choose a shorter phrase.")
    video = directory / "scripted.mp4"
    try:
        subprocess.run([ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=480x270:rate=25", "-i", str(wav),
                        "-af", "adelay=8000:all=1,apad", "-t", "30",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "48000", str(video)], check=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as err:
        raise MediaError("Could not generate synthetic video.") from err
    words = phrase.split()
    # Script annotations, not measured ASR word timings. The actual recorded sentence
    # occupies the inserted audio envelope; the demo approximates each word within it.
    labels = [{"word": w, "start": 8 + duration*i/len(words),
               "end": 8 + duration*(i+1)/len(words)} for i, w in enumerate(words)]
    return str(video), labels
