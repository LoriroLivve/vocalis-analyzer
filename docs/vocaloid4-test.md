# VOCALOID4 compatibility test

**English** | [简体中文](zh-CN/vocaloid4-test.md) | [日本語](ja/vocaloid4-test.md)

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
- Playback sings the lyrics correctly: yes (see the listening comparison below)
- 4/4 project starts in bar 1: yes
- Round trip: the VOCALOID4 rendering was analyzed again with pitch detection;
  all 44 exported notes were sung at the exported pitch (error < 0.25 semitone)
  and at the exported times (one constant offset fits all notes).

## Listening comparison with the original recording
The VOCALOID4 rendering of an exported project (real lyrics entered in the app) was
compared with the original vocal sample:
- Pitch follows the original melody with no key shift; average difference about
  1/3 semitone (steady notes versus the singer's continuous pitch).
- Duration (about 21 s of singing) and phrase positions match.
- Expected differences, not exported by design: brightness and loudness (voice
  parameters and mixing), reverb, and vibrato. The leading silence comes from
  VOCALOID's four pre-measures.

## Not exported (by design)
Dynamics, vibrato, pitch bends and other expression parameters.
Only Japanese kana lyrics get phonemes; other lyrics are sung as "a" (with a warning).