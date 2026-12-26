import wave

import numpy as np
import pytest
import soundfile as sf

from vocalis_analyzer.core.audio import AudioError, is_silent, load_audio


def test_load_wav(make_sine, write_audio):
    path = write_audio("tone.wav", make_sine(440, 1.0))
    audio = load_audio(path)
    assert audio.sample_rate == 22050
    assert audio.samples.ndim == 1
    assert audio.samples.dtype == np.float32
    assert audio.duration == pytest.approx(1.0)


def test_load_flac(make_sine, write_audio):
    path = write_audio("tone.flac", make_sine(440, 0.5))
    assert load_audio(path).duration == pytest.approx(0.5)


@pytest.mark.skipif("MP3" not in sf.available_formats(), reason="no MP3 support")
def test_load_mp3(make_sine, write_audio):
    path = write_audio("tone.mp3", make_sine(440, 1.0))
    # MP3 encoding adds a little padding, so allow some tolerance
    assert load_audio(path).duration == pytest.approx(1.0, abs=0.1)


def test_uppercase_extension_accepted(make_sine, write_audio):
    path = write_audio("TONE.WAV", make_sine(440, 0.2))
    assert load_audio(path).duration == pytest.approx(0.2)


def test_stereo_is_mixed_to_mono(make_sine, write_audio):
    left = make_sine(440, 0.5)
    stereo = np.column_stack([left, np.zeros_like(left)])
    audio = load_audio(write_audio("stereo.wav", stereo))
    assert audio.samples.ndim == 1
    np.testing.assert_allclose(audio.samples, left / 2, atol=1e-3)


def test_missing_file(tmp_path):
    with pytest.raises(AudioError, match="not found"):
        load_audio(tmp_path / "nope.wav")


def test_unsupported_format(tmp_path):
    path = tmp_path / "song.ogg"
    path.write_bytes(b"data")
    with pytest.raises(AudioError, match="Unsupported format"):
        load_audio(path)


def test_empty_file(tmp_path):
    path = tmp_path / "empty.wav"
    path.write_bytes(b"")
    with pytest.raises(AudioError, match="empty"):
        load_audio(path)


def test_corrupted_file(tmp_path):
    path = tmp_path / "broken.wav"
    path.write_bytes(b"this is not audio data at all")
    with pytest.raises(AudioError, match="corrupted"):
        load_audio(path)


def test_wav_with_no_frames(tmp_path):
    path = tmp_path / "noframes.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"")
    with pytest.raises(AudioError, match="no audio"):
        load_audio(path)


def test_is_silent(make_sine, write_audio):
    silent = load_audio(write_audio("silent.wav", np.zeros(22050, dtype=np.float32)))
    tone = load_audio(write_audio("tone.wav", make_sine(440, 1.0)))
    assert is_silent(silent)
    assert not is_silent(tone)
