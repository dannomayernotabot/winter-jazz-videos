# Upload notes

Checked on 25 December 2026. The build machine cannot open YouTube's own pages, so the YouTube rules here come from extracts of those pages in a web search. Open each link once before the upload. General information, not legal advice.

## 1. "AI use" / altered or synthetic content: answer Yes

- YouTube asks creators to say when content is realistic and was altered or generated: a real person doing something they did not do, changed footage of a real event or place, or a realistic scene that did not happen. Clearly unrealistic or animated content is exempt. ([Help page](https://support.google.com/youtube/answer/14328491?hl=en), [update on labels](https://support.google.com/youtube/thread/424874071/updates-to-ai-content-disclosure-and-labels?hl=en), [blog](https://blog.youtube/news-and-events/improving-ai-labels-viewers-creators/))
- A flying Santa is plainly fantasy, and ordinary 3D animation might not need the label. But this film aims to look like a photograph of a real, named town, and it was made with an AI system. Yes is the safe answer.
- The Help page has also listed AI-generated music as something to disclose; the newer announcement speaks only of photorealistic content. Yes covers both.
- Since May 2026 YouTube also adds the label by itself when it detects such content. Leaving the question empty is therefore not a way around it. One version of the Help page says that disclosing does not limit the audience or the ability to earn money.
- Where: YouTube Studio, upload, Details, "AI use" (older name: "Altered content").

## 2. Limits that matter

| What | Limit | This video | Source |
|---|---|---|---|
| Length | 15 minutes until the account is verified by phone at youtube.com/verify; then 12 hours | about 4 h 1 min: **verify first** | [15 minutes](https://support.google.com/youtube/answer/71673?hl=en), [verify](https://support.google.com/youtube/answer/171664?hl=en); "12 hours" was seen only in a user's post |
| File size | 256 GB | see below | same page |
| Title / description | 100 / 5,000 characters | 74 at most / about 2,300 | [upload help](https://support.google.com/youtube/answer/57407?hl=en&co=GENIE.Platform%3DDesktop) |
| Tags | 500 characters in all (from memory) | 285 | [tags](https://support.google.com/youtube/answer/146402?hl=en) |
| Chapters | first at 0:00, at least three, each 10 s or longer, in order | 29 lines | [chapters](https://support.google.com/youtube/answer/9884579?hl=en) |

## 3. File format

[YouTube's recommended settings](https://support.google.com/youtube/answer/1722171?hl=en) against what `scripts/assemble_video.py` writes:

| | YouTube recommends | The script |
|---|---|---|
| Container | MP4 with the index at the front | yes (`+faststart`) |
| Video | H.264 High, progressive, 4:2:0, 24 fps as made | yes |
| Bitrate, 1080p at 24 to 30 fps, SDR | 8 Mbit/s, no hard limit | set by quality (`crf=18`), so it depends on the picture |
| Keyframes | closed GOP of half the frame rate | closed, every 2 s; accepted in practice, only a recommendation |
| Colour | BT.709 | yes |
| Sound | AAC-LC, 48 kHz | AAC 256 kbit/s, 48 kHz |

Expected size at 8 Mbit/s for 4 h 1 min, sound included: about 15 GB. At 16 Mbit/s: about 29 GB. Upload time for 15 GB: about 40 minutes at 50 Mbit/s, about 3.3 hours at 10 Mbit/s. A dark, snowy picture suffers most from compression, so more than 8 Mbit/s is worthwhile. Uploading an enlarged 1440p or 4K version is a common way to get a better stream from YouTube (experience, not from its help pages).

YouTube first offers a low resolution; the higher ones can take hours. It names up to 4 hours for one hour of 4K. Upload as Private or Unlisted and publish when 1080p is ready.

## 4. Audience: "not made for kids", if that is true

Santa, reindeer and carols appeal to children, and YouTube names characters and songs among the signs of a children's video. A video for everyone that is not aimed at children should be set to "not made for kids". This is background music for adults and families, so that looks right, but the choice is the uploader's legal responsibility (COPPA). Keep title, thumbnail and tags free of "for kids", "toddler" and the like. ([Help page](https://support.google.com/youtube/answer/9528076?hl=en))

## 5. Copyright claims and money

- The carols are in the public domain, but YouTube's Content ID may still match one of them to somebody's recording. The answer is a dispute: own arrangement and performance of a public-domain tune, no recording used. Keep `music/` and `build/music/tracks.json` as proof.
- Earning money: AI help is allowed, but repetitive or mass-produced content is not eligible ("inauthentic content"). One long film with hourly rides and four hours of music without a repeat is easier to defend than many near-identical uploads. A real person's own selection and work should be visible. ([policy](https://support.google.com/youtube/answer/1311392?hl=en))
- How far purely AI-made pictures and music can be protected by copyright is unsettled; do not count on being able to stop copies.

## 6. Real shops and buildings

- **Buildings.** In the United States, pictures of buildings visible from a public place are allowed even for newer, protected architecture ([17 U.S.C. 120(a)](https://www.law.cornell.edu/uscode/text/17/120)). That rule covers buildings, not sculptures, murals or artistic signs on them.
- **Shop names.** Showing a real street with its real names is common in film and usually unproblematic as long as nobody could think the shop made, paid for or approved the video, and nothing bad is shown about it. Names stay out of the title, tags and thumbnail.
- **Logos.** Plain lettering is the careful choice; copying a logo's own drawing adds a copyright question to the trademark one. From the code, these come closest and deserve a look:
  - `b900.py`, petrol station: red capsule with a white border and rounded lower-case lettering, twice. This follows the brand's actual logo. **Simplest fix: plain lettering on a rectangular board, or an invented name.**
  - `b500.py`, `spacesign`: detailed copy of the landmark roadside sign at 644 Lincoln (drawn lettering, starburst ball).
  - `b800l.py`, `horse` and the yellow sign of 830 Lincoln: copy of the shop's painted horse figure, which is a sculpture rather than a building.
  - `b700.py` and `b500.py`: names of big brands (outdoor and clothing chains, a bank) in ordinary fonts, no logo drawing. Low risk, but big companies are the ones that write letters.
- **If a shop complains**, change its sign and render those frames again. Asking the shops, or telling the local chamber of commerce beforehand, is friendly and cheap.

## 7. Checklist

- [ ] CREDITS.md still matches the assets, fonts and tunes in use
- [ ] Watch the first minute at full size: no house number, and no pair of street signs that points to a private home
- [ ] Watch one full hour and all three dissolves; listen to the point where the music set repeats
- [ ] Decide on the petrol station sign (section 6)
- [ ] After the last soundtrack build put `music/timestamps.txt` into the MUSIC part of `description_final.txt` (done on 25 December 2026); paste `description_final.txt`
- [ ] Title and thumbnail: a frame of the film, not of the opening; no shop logo, no reference photograph
- [ ] Account verified for long videos
- [ ] File: MP4, 1080p, 24 fps, about 4 h, 15 GB or more; plays to the end
- [ ] Upload as Unlisted or Private; category Music
- [ ] Title, description, tags; the three required credit lines are in the description
- [ ] AI use: Yes. Audience: not made for kids. No video location set
- [ ] Wait for the copyright check and for 1080p
- [ ] Watch five minutes on a phone and on a TV; click three chapters
- [ ] Publish; look again after a day for claims
