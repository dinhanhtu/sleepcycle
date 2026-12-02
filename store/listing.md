# Play Store listing: Sleep wheel

Copy each block into Play Console. Limits are Play's.

## Main store listing

| Field | Value |
|---|---|
| App name (30) | Sleep wheel |
| Short description (80) | Plan bedtimes and wake-up times in 90-minute sleep cycles. |
| App icon (512 px) | `web/icon-512.png` |
| Feature graphic (1024x500) | `store/feature-graphic.png` |
| Phone screenshots (2-8, 9:16) | `store/screenshots/*.png` (1080x1920) |
| Category | Health & Fitness |
| Contact email | anhtu1812@gmail.com |
| Privacy policy URL | https://sleep.ninosh.us/privacy |

### Full description (4000)

Sleep wheel turns the 90-minute sleep cycle into a simple schedule, so you can pick a bedtime or a wake-up time that lines up with the end of a cycle.

BEDTIMES
See a table of bedtimes against 1 to 6 cycles, with the wake-up time for each. Times on the next day are dimmed.

WAKE-UP
Enter the time you need to get up and see when to go to bed for each number of cycles, with a countdown from now.

HIGHLIGHTS
Mark the cycle count you aim for (5 cycles by default, 7h30) and a bedtime window (9 pm to 11 pm by default), so the best options stand out at a glance.

YOUR OWN NUMBERS
Set how many minutes you need to fall asleep (15 by default), how many cycles to show, the bedtime step and how far ahead to look.

HOME-SCREEN WIDGET
Add the "Sleep now" widget to see when you would wake up for 5 or 6 cycles if you went to bed right now.

PRIVATE AND SIMPLE
No account, no ads, no tracking. Your settings stay on your phone.

Sleep wheel is a planning aid based on an average 90-minute cycle. Sleep varies between people. It is not a medical device and does not diagnose or treat any condition.

## App content answers

- App or game: App. Free.
- Ads: none.
- Target audience: 18 and over (avoids the Families policy).
- Content rating questionnaire: no violence, sexual content, language, controlled substances, gambling, user-generated content or location sharing. Expected rating: Everyone.
- News app: no. Government app: no. Financial features: none.
- Health apps declaration: pick "sleep tracking or planning, no medical claims". The app reads no health data.

## Data safety form

- Does the app collect or share any required user data types: **No**.
- Is all user data encrypted in transit: Yes (HTTPS).
- Can users request deletion: not applicable, nothing is collected. Settings live in on-device storage.
- Permissions: `INTERNET` (loads https://sleep.ninosh.us in the WebView) and `SET_ALARM` (widget alarm buttons). Both are normal permissions with no Play declaration; no data leaves the device.

## Package

Native Android app in `android/` (WebView shell for https://sleep.ninosh.us with a "Sleep now" home-screen widget), uploaded to Play as a signed `bundleRelease` AAB. No Digital Asset Links are needed because it is not a Trusted Web Activity.
