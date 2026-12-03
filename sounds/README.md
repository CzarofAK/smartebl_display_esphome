# sounds/ - the six generic sound slots

`smart-ebl-display.yaml` fetches `sound1.wav` ... `sound6.wav` from this folder
at compile time. Format: WAV, 16 kHz, mono, 16 bit.

| File | Sound | Used for | Peak (dBFS) | RMS (dBFS) |
|---|---|---|---|---|
| `sound1.wav` | pre-alarm gong, loopable | Alarmo pending | -3.1 | -9.3 |
| `sound2.wav` | urgent pre-alarm, loopable | last 30 s / triggered | -1.4 | -8.0 |
| `sound3.wav` | info ding-dong | spare | -4.4 | -9.5 |
| `sound4.wav` | confirm / OK, short rising | spare | -5.2 | -7.8 |
| `sound5.wav` | error / rejected, low falling | spare | -3.7 | -6.0 |
| `sound6.wav` | caution triple chime | spare | -2.5 | -8.8 |

## Loudness

The small on-board speaker distorts when the volume is turned up, so loudness
has to come from the files: same peak, higher RMS. `sound1`, `sound2`, `sound3`
and `sound6` were processed with `compress.py` (ratio 2, limit 6 dB), which
gained 3.7 to 5.7 dB RMS at an unchanged peak. `sound4` and `sound5` are almost
steady tones already and were left as they are.

```sh
python3 compress.py 2 6 original.wav sound1.wav
```

The script needs `numpy` and `scipy`. It lifts the decay tails (envelope
compression) and holds the top of the envelope at a ceiling (look-ahead
limiter), then scales the file back to its original peak. The originals are in
the git history.

After changing a file, recompile the display. If the old sound still plays,
run "Clean Build Files" first, because ESPHome caches downloaded files.
