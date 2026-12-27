# VOCALOID4 compatibility test

- Date: 2026-12-27
- Editor: VOCALOID4 Editor 4.0.0.3 (Windows)
- Voicebank: MIKU_V4X_Original_EVEC (Japanese)
- Input: 21-second isolated vocal sample, 101 BPM, 3/4 and 4/4
- Lyrics tested: さくらきゃんふぁしぇてぃがっこうサクラくー

## Results
- File opens without warnings: yes
- Singer, tempo and time signature correct: yes
- Note pitches and positions match the app: yes
- Lyrics and phonemes shown as exported (s a, k M, 4 a, k' a, N\, p\ a, k o, M): yes
- っ exported as a rest, ー uses the previous vowel: yes
- Playback sings the lyrics correctly: <no / notes>
- 4/4 project starts in bar 1: no

## Not exported (by design)
Dynamics, vibrato, pitch bends and other expression parameters.
Only Japanese kana lyrics get phonemes; other lyrics are sung as "a" (with a warning).

- Round trip: the VOCALOID4 rendering was analyzed again with pitch detection;
  all 44 exported notes were sung at the exported pitch (error < 0.25 semitone)
  and at the exported times (one constant offset fits all notes).