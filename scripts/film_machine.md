# How a film machine renders its part

M is the number of the machine, P its part of 24; both are in the message that started the session. The machine is its own (4 cores, about 14 GB).

1. SET UP: run scripts/setup_machine.sh in the background and wait for it. Then "python3 scripts/film_part.py check" must say exactly: programs 38 files cd37bf5ae90a, town 10 files f23cec6697f6, assets 378 files abdbc9f97142, all c0d5e4eda9e3. If one line differs, do not render; tell me which. Change nothing in blender/ or scripts/ (the code "all" would change and your part could not be joined).

2. RENDER, in the background (a background command may live 2 hours at most: timeout 7200000, then start it again; everything finished stays valid, stop and start as you like with SIGINT, best just after a key picture is finished, i.e. a new .json in build/film/keys):
   NORMAL:  python3 scripts/film_part.py run P/24 --work build/film --alone --set size=1920x1080 crf=21 clip=120
   SMALL:   the same command with --no-big added
   Why two: the key pictures of the still town need 6 to 12 GB; frames (6.8 GB free needed) and often also the sleigh pictures do not fit beside them. NORMAL makes the town scenes, their light and the keys. SMALL makes everything that is possible from what is there (sleigh pictures, chairs, frames, pieces of video) with the whole machine and ends by itself; it can only work where the light before AND after a place is captured.
   So write a loop script in your scratch folder (not in scripts/ or blender/): NORMAL for about 50 minutes, SIGINT at the next finished key, SMALL until it ends, upload, and again until nothing is left. It must notice errors, 20 minutes without progress and a failed upload, and wake you.

3. UPLOAD after every round:
   ATTRIBUTION="<the commit attribution lines your setup asks for>" scripts/push_part.sh P 24 claude/tmp-preview-M --work build/film --set size=1920x1080 crf=21 clip=120
   It must end with "uploaded: part P, N pieces of video".

4. LOOK at the first finished frames at full size and at some of every later piece: sleigh edges, hooves, double contours, flicker, holes, jumps. Push one frame as a PNG. Known and accepted: rails and twigs breaking up a little in dark corners between two keys.

MESSAGES to me (send_message to @parent), short and plain: the check line when you start the render; after the first round the seconds per key / sleigh picture / frame and the hours left; anything that is wrong; the end. No other messages. If the machine was restarted, start the same command again.

RULES: commit and push ONLY to your branch. No pull request. The repository is public: never write a house number, or anything about people living or staying anywhere, into code, commits or file names. No model names in commits (attribution lines as your setup asks). Report failures honestly, with numbers.

VERSIONS that may be joined together (compared piece by piece; what one of them changes is found by the fingerprints): FILM_CODES=ea0e22bc9915,df7a34a4e2a9,cbf4156e5e88,5242040de96d,cfd9d825223d,080bd1895c1b,709b882aab59,c0d5e4eda9e3. The second one changes only the sleigh pictures 1632 to 1799 and 3732 to 3931, the third also 503 to 651, the fourth also puts the frames 4854 to 5400 together with a cleaned shadow (no sleigh picture changes), the fifth 171 sleigh pictures between 5175 and 5495 and the frames 975 to 985, 1148 to 1195 and 1221 to 1242.
