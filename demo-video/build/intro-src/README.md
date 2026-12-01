# The six second opening: what the three stills are

Three images, generated for this entry on 2026-12-02, and nothing else. No frame, texture,
typeface, sound or character in the opening comes from another work, and no third-party mark
appears on screen; Kiroween 2026 forbids third-party trademarks and copyrighted assets, so the
opening was drawn rather than licensed.

| file | what it is | what it is for |
|---|---|---|
| `frame1-dead-stone.png` | a cube built tombstone carved `820` in a cold cemetery, no light in it, as generated; `intro.py` lifts its brightness at render time | the dead format, 0:00 to 2:15 |
| `frame2-spec-beam.png` | the same stone with a beam falling from a white sheet onto its shoulder, the carved digits lit green | the spec lands, 2:15 to 4:30 |
| `frame3-awake.png` | the cube ghost risen from the stone beside a panel of three green ledger bars, pumpkins and lanterns lit | awake, 4:30 to 6:00 |

All three are 1672x941 (16:9), scaled to 1920x1080 with nearest neighbour in `intro.py`, so the
cube edges stay square.

## What was asked for

The prompts described a voxel diorama in a limited palette (deep navy, moss green, amber, pale
cyan), a tombstone carved with the number 820, a sheet of paper as the source of a beam, a ghost
built from ledger rows, and a panel of status bars. Text was limited to the carved number: the
captions on screen are drawn as subtitles, not as pixels in the image, so nothing on screen depends
on a generator rendering a word correctly.

Two corrections were made by editing the generated file rather than by hand: the beam was moved off
the middle of the carved number so all three digits read, and the dead frame was derived from the
lit one so the stone, camera and fence are the same object across all three cuts.

## What was checked

- 16:9, and no logo, wordmark, signature or watermark in any of the three.
- The carved number reads 820 in all three stills.
- The stone, fence, gate and trees are the same layout in all three, which is what makes the three
  cuts read as one scene changing rather than three scenes.
- The images are recorded here rather than only on screen, so a judge can compare the still to the
  video frame it becomes.
