# Pronab Video

Personal app for making short videos (25 to 60 seconds). One main user, room for two or three more.
Stack: AWS SAM, Lambda (Python 3.12, arm64), Step Functions, DynamoDB, S3, Cognito, CloudFront. Amazon Bedrock writes the script and images (Nova 2 Lite, Stable Image Core), Google Cloud Text-to-Speech does the voice.

## 1. Secrets (AWS Secrets Manager, same region as the stack)
Create these two, as plain text secrets:
- `pronab-video/google-tts-key`  (Google Cloud Text-to-Speech API key)
- `pronab-video/pexels-api-key`  (Pexels key, used only as an image fallback; put any text if you have none)

## 2. FFmpeg and fonts
Run `scripts/fetch_layer_files.sh` once. It puts ffmpeg, ffprobe and the Bengali, Hindi and English subtitle fonts into `backend/layers/ffmpeg`.

## 3. Deploy
```
sam build
sam deploy --guided      # stack name: pronab-video
scripts/deploy_frontend.sh pronab-video
```
The deploy script writes `frontend/config.js` from the stack outputs, uploads the frontend and clears the CloudFront cache.

## 4. Create users by hand
Open sign up is off. For each user:
```
scripts/create_user.sh pronab@example.com "Pronab Sutradhar" "StrongPass123"
```

## 5. Music
Upload royalty-free tracks to the assets bucket (see the `AssetsBucketName` output) in the `music/` folder. Put the mood in the file name: `calm_1.mp3`, `energetic_1.mp3`, `emotional_1.mp3`, `funny_1.mp3`, `suspense_1.mp3`.

## Limits and privacy
- Videos per user per day: parameter `DailyJobLimit` (default 10).
- Uploaded photos are private, deleted when the video finishes, and by a 1 day S3 lifecycle rule.
- The Usage screen shows estimated costs from `backend/layer_common/python/common/cost_config.json`. These are estimates, not the real bill.

## Bedrock (once)
Run each model once in the Bedrock console playground before using the app: Amazon Nova 2 Lite (ap-south-1, global profile) and Stable Image Core (us-west-2). The Lambdas use IAM roles, so no Bedrock API key is needed. In Generated scenes mode, scenes with characters use the uploaded photo; other scenes are generated from text.

## Quality switch, stock photos, sound effects
- Premium: Claude Sonnet 5.6 (global profile) and Stable Image Ultra (us-west-2). Economy: Nova 2 Lite and Stable Image Core. Enable all four in the Bedrock console once.
- Stock photos: put your Pexels key in the secret `pronab-video/pexels-api-key`.
- Sound effects: upload to the assets bucket, folder `sfx/`, named `wind_1.mp3`, `door_1.mp3`, `rain_1.mp3` (the word before `_` is what the AI picks).
