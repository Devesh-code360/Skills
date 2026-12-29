# Cinema mode: the frozen-time shots

The trick: the AI clip starts on the **exact** frame the real footage stops on. The tool exports that frame (logos removed, same crop), measures how
the clip's first frame differs, and warps the first 20 frames so the cut does not jump.

## Which shots
| Id | Starts on | Worth it |
|---|---|---|
| `freeze` | the punch impact | first choice, make this one if you make only one |
| `shout` | the victory shout | second |
| `reaction` | a frame with the referee (or a corner) | third |
| `ending` | the shout again, low angle | nice to have |

Any missing clip is replaced by the frozen real frame with a slow push-in and a defocus pulse, so the edit always finishes.

## Making them (Higgsfield, Seedance 2.6)
Website: Video -> Seedance 2.6 -> the frame as start image, omni reference -> paste the prompt from `ai/PROMPTS.md` -> 16:9, 1080p, 8 s (ending 5 s), no
audio. With the Higgsfield MCP: `generate_video` with the same settings; ask the user before spending credits. Any other image-to-video model that takes a start frame works too.

## Lessons paid for with real credits
- "shirtless" and "bullet time" got jobs flagged. Say "athlete celebrating his win with a huge shout" and "like a famous sci-fi movie freeze effect".
- Ask for a SMALL, restrained reaction, lips pressed, no teeth. Big AI grimaces look fake. If the clip starts well and overacts later, use only the start.
- 1080p is enough. 4K costs about 1.75 times as much and the edit is 1080p.
- One camera move per clip, described in order: where it passes, where it ends. Say that nobody moves and nobody blinks.
- Describe people by shorts and gloves, not by name.

## Checking a clip
Open `work/sheets/ai_<id>.jpg` and look for: a melting glove or face, extra fingers, a different person after the camera passes behind, warped ropes, invented text.
Then set `from`, `to` and `slow_at`. "CHECK IT" on the match cut means the clip does not start on the exported frame: wrong file, or the model
re-framed the picture. Make it again, or set `"match": false` and let the defocus pulse hide the cut.
