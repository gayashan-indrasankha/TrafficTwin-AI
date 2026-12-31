# Team road clips (TT-006)

Two clips filmed by the team in Pettah, Colombo, on 28 December 2026. They are for
vehicle counting (RQ3) only and are never joined with data from other places.

| Clip | Original file | Local time | Length | Original | Camera |
|---|---|---|---:|---|---|
| `pettah-a` | `2026_12_28_08_06_IMG_7933.MOV` | 08:06:06 | 301.8 s | 3840 x 2160, 29.98 fps | iPhone 14, handheld |
| `pettah-b` | `IMG_7935.MOV` | 08:12:14 | 97.8 s | 3840 x 2160, 29.98 fps | iPhone 14, handheld |

Time, length, size and phone were read from the files. Filmed by Lasal.
The originals hold the exact GPS position, so they stay in `TT_DATA_DIR/team-cctv/`
and are not shared.

## Prepared copies

The counting code uses smaller copies without sound or GPS position, in
`TT_DATA_DIR/team-cctv/prepared/`. They fit the 200 MB and 5 minute limit.

| Copy | Frames | Size | SHA-256 |
|---|---:|---:|---|
| `pettah-a-1080p.mp4` (first 300 s) | 8,992 | 188 MB | `e6ce276897caca55f9783f2624f8546a3217b8433574ca184f0a1c4c9408559c` |
| `pettah-b-1080p.mp4` | 2,929 | 59 MB | `32724b0229d1aa95d15b4a83fcf11dd932e0a180274dfbe288007966113b36a2` |

Made with FFmpeg 8.0.1, with `-t 300` for `pettah-a` and `-t 97.7` for `pettah-b`:

```
ffmpeg -i <original> -t <seconds> -an -map 0:v:0 -vf scale=1920:1080,format=yuv420p -r 30000/1001 -fps_mode cfr -c:v libx264 -preset veryfast -b:v 5M -maxrate 6M -bufsize 10M -map_metadata -1 -movflags +faststart <copy>
```

## Split

| Section | Clip and seconds | Use |
|---|---|---|
| Train | `pettah-a` 0-75, `pettah-b` all | 124 labelled frames for fine-tuning (TT-053) |
| Validation | `pettah-a` 90-165 | Choosing thresholds and settings (TT-052), and the training run (TT-053, with 15 labelled frames) |
| Test | `pettah-a` 180-300 | Final result: used once for the pretrained versions (TT-052) and once for the fine-tuned model (TT-053). No frame labelled |

The 15 seconds between sections are not used, so neighbouring frames never fall in two
sections. Counts are made for every 15 seconds, which gives 5 validation and 8 test intervals.

The plan asked for three clips, with validation and test in different clips. Gayashan chose
on 29 December 2026 to continue with these two. All members agreed
(reported by Gayashan on 29 December 2026).
