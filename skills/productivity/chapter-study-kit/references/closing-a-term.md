# Closing a term

Use this when a term is over and the learner wants its folder off the Mac. The kits and
Anki decks stay, in the Education repository; everything else worth keeping goes to the
archive (Google Drive), and the local week folders go to the Trash.

## What is worth keeping

| Keep | Where | Leave out |
| --- | --- | --- |
| Finished work, as submitted | archive, `Final work/` | drafts, prompts, workspace pages, raw recordings, renders |
| Notebook PDFs | archive, `Notebooks/` | older builds of the same notebook |
| Course content: slides, readings, prompts, class notes | archive, `Course content/` | exact repeats |
| `Chapter-Kits/`, `_study/`, `COURSE.md` | stay local and in GitHub | |

Never ask for grades. Shared group folders keep their recordings: other people may have
no other copy.

## Order

1. **List before copying.** One row per file: source path, archive path, size, SHA-256.
   Files that exist only in iCloud have to download first, so say how much and ask.
2. **Upload.** The Drive connector takes files up to about 7 MB; the learner drags
   larger ones in as folders. "Upload complete" in the browser is not proof.
3. **Compare the archive with the list:** every name and size, then missing, extra, and
   repeated files. Download a few back and compare checksums. The learner opens anything
   too large for that, such as a video.
4. **Ask before removing anything,** naming the folders and saying which files are in
   neither the archive nor GitHub.
5. **Move to the Trash, never delete.** Finder refuses folders holding iCloud-only files
   (error -8013); Swift's `FileManager.trashItem` moves them without a download. Then
   check that the kit files still match their checksums. The learner empties the Trash.
6. **Mark each kit closed** in `hub.json`:

   ```json
   "term_closed": "2026-12-22",
   "archive": "https://drive.google.com/drive/folders/..."
   ```

   `validate_kit.py --kit` then reports the moved sources as one warning instead of an
   error per link, and the builder files a rebuilt notebook in the course's `Notebooks/`.
7. **Point the pages at the archive:** the term README, each `COURSE.md`, and each kit
   README. Turn links to removed folders into plain text.
8. **Record it** in `90-Semester-Archives/<TERM>/`: where things are, the file list, and
   what was checked. Mark reminders done only for work the learner says was handed in.

A closed kit can still be rebuilt or restyled from its notes. To rewrite its Core, fetch
the originals from the archive first: a ledger claim needs its source on hand.
