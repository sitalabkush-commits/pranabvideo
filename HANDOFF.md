# Pronab Video: Handoff Note (v2)

Continue from pronab-video.zip. App name: Pronab Video (Bengali name on the splash only). Old names and the payment provider are removed everywhere.

## Done
- Renamed everything, removed payments, credits, refund. Failed job goes to the MarkFailed state (status FAILED, photos deleted).
- Handoff items 1 to 14 addressed: me Lambda, config.js, ffmpeg layer (fetch script), burned-in ASS subtitles, Gemini image REST call plus Pexels fallback, audio kept per scene, zoompan after scale, Chirp 3 HD voices (female Achernar, male Puck), keys in x-goog-api-key header, CloudFront with origin access control plus deploy script, secrets policy limited to three secrets, README music step, icons 192 and 512.
- New: splash animation (CSS, SVG, little JS, reduced motion fallback), greeting, Usage screen with cost estimate, GET /api/usage, cost_config.json, uploads Lambda with presigned PUT, place photo and up to 2 characters, Photo style (default) or Generated scenes, user story box, colour style (normal, black and white, 2 or 3 custom colours), all UI text English only, simple fonts.
- Limit: 60 seconds, all in Lambda. Joining videos into a long one is left for later.

## Decisions by Pronab
- Max 2 character boxes. UI English only. Hybrid Fargate mode postponed.

## Not tested
Nothing deployed or run on AWS. FFmpeg filters (subtitles, colour mapping, zoompan, sidechain) were not run. Font and ffmpeg download URLs in scripts/fetch_layer_files.sh are unverified. Chirp 3 HD voice names Achernar and Puck for bn-IN, hi-IN, en-IN are from memory and must be checked in the Google voice list. Expect errors on first deploy.

## Tell Pronab
Google Cloud free credit lasts 90 days from account opening, so open it only when ready. Usage costs are estimates only.

## v3
Gemini replaced by Amazon Bedrock. Google is used only for TTS. Not run on AWS.
