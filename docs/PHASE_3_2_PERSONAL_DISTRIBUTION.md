# Phase 3.2 — Personal Distribution Workflow

## Product mode
NOKTASIZ STÜDYO is configured as a private workspace for one artist account, not a public multi-artist distribution service.

Production configuration:
- `SINGLE_USER_MODE=true`
- `SINGLE_USER_EMAIL=<the existing owner login email>`

In single-user mode, only the configured owner email may create the initial account, and only while the database has no user. Once an account exists, public registration is closed. Login for any other email is rejected. Do not commit the owner email or credentials to the repository.

## RouteNote Free handoff
- Authenticated endpoint: `GET /api/v1/distribution/songs/{song_id}/routenote-package`
- Requires ownership, completed metadata, rights declarations, audio and cover artwork.
- Creates a ZIP with the audio master, JPEG artwork, metadata CSV/JSON reference sheets and manual upload instructions.
- WAV masters are converted to lossless FLAC without resampling. Audio must be stereo at 44.1 kHz. FLAC is preserved; MP3 must be at least 320 kbps.
- Artwork must be exactly 3000 × 3000 pixels and no larger than 25 MB.
- The CSV/JSON files are reference documents, not RouteNote import files. Enter metadata in the RouteNote website form.
- The endpoint never logs in to RouteNote, accepts agreements, submits a release, or claims DSP delivery.

## External facts checked
- RouteNote's official upload instructions state that release creation is available on its website and iOS app, but not yet on its Android app.
- RouteNote Free currently shares 85% of net revenue with the artist; confirm the current agreement and payment terms in the user's RouteNote account.
- SoundOn's signup page currently reports that service is not available in the user's region; it is not configured as a delivery path here.

## First-release steps
1. Configure `SINGLE_USER_EMAIL` to the owner account email in the private production secret file.
2. Upload WAV/FLAC master and 3000 × 3000 artwork to the selected song in NOKTASIZ STÜDYO.
3. Complete metadata and rights declaration, then pass release readiness.
4. Download the RouteNote upload ZIP.
5. On a desktop browser, sign in to RouteNote, create the release, upload audio and artwork separately, and enter metadata manually.
6. Choose the required stores, review the RouteNote agreement and submit for moderation.
7. Record the RouteNote release ID, UPC, status and final DSP links in the release notes after RouteNote confirms them.

## Not automated
No RouteNote public upload API or OAuth integration is assumed. This phase does not submit to Spotify, Apple Music, YouTube Music, TikTok, Instagram or Facebook. Platform acceptance, moderation and publication happen only after the user submits through RouteNote.
