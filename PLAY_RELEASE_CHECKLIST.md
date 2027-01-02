# Muscle UI v0.3.16 — Google Play release checklist

## v0.3.16: badges (version code 46)
Upload only after v0.3.15 is approved. No Health apps declaration change.
- [x] 19 badges worked out from the logs (earlier workouts count): First rep,
      Early bird (start before 8 am), Late night owl (after 10 pm), Weekend
      warrior, Terminator (workouts 5 days in a row), Unstoppable (10),
      Iron habit (30 logged days), Creature of habit (3 a week for 4 weeks),
      Comeback (after 2 weeks off), 10 / 50 / 100 workouts, Heavy lifter
      (10,000 kg in a workout), 100-tonne club, Personal best (new e1RM),
      Long haul (90 min), Never skip leg day (4 weeks), All-rounder (13
      muscle groups in a week), 10K steps
- [x] Rewards screen: badge grid (earned with date, locked with progress),
      tap for details; streak card on Home shows badges earned (x/19)
- [x] "New badge!" shown once after saving a workout, rest day or activity
- [x] Workout start time (kept when the date changes); dates picked in older
      versions (saved at midnight) earn no time-of-day badge
- Release notes:
  What's new in Muscle UI 0.3.16:
  - Badges: earn 19, from Early bird and Late night owl to Terminator (workouts 5 days in a row) and the 100-tonne club
  - See them all in Rewards (tap the streak card on Home)
  - Set a workout's start time


## v0.3.15: fitness-only (version code 45)
v0.3.14 (code 44) was rejected twice: first "Inaccurate Health Apps
Declaration" (old T2D description), then "Violation of Play Console
Requirements" after declaring Diseases and Conditions Management and
Medication and Treatment Management, which only organisation accounts may
publish. v0.3.15 = v0.3.14 plus:
- [x] Home "Body measurements" card: weight and body composition only; blood
      pressure, fasting blood sugar, HbA1c and cholesterol hidden (not in
      "Add a reading"); Medication log card removed; no medication markers
- [x] Saved readings and medication entries kept in the database, hidden
- [x] Settings privacy text, store listing and privacy policy updated (not a
      medical device; body measurements only)

### Play Console for v0.3.15
1. Run the **Google Play signed AAB** workflow with release `0.3.15` and upload
   the `.aab` from `muscleui-v0315-play-aab` as a new release (code 44 cannot
   be reused).
2. App content > Health apps: tick **Activity and Fitness** and **Nutrition
   and Weight Management** only; untick Diseases and Conditions Management,
   Medication and Treatment Management and Other.
3. Store listing: paste the full description from PLAY_STORE_LISTING.md into
   EVERY language (default and English (United Kingdom), and any other), and
   replace screenshot 5 and 8 with the new files in store/phone_screenshots
   (8 is now 8_night_measurements.png).
3a. Testing tracks: give internal and closed testing a new release with the
   v0.3.15 AAB too, so no track still serves a build with blood pressure,
   blood sugar or the medication log.
4. Publish the updated docs/privacy-policy.html.
5. Paste the release notes below, then Publishing overview > Send changes
   for review.


## v0.3.14: Muscle UI, Settings, a tidier Home and automatic session RPE
- [x] Version: `0.3.14+44` (after `0.3.13+43`)
- [x] "Muscle UI" everywhere the app shows its name (Home, welcome page, About,
      update message, reminder text, notes on charts and forms); About says it
      was called MuscleTrack before version 0.3.14
- [x] Launcher label and Android settings name: "Muscle UI"
- [x] Application ID `au.com.muscletrack.t2d`, database and saved settings
      unchanged, so it updates the existing app and keeps all data
- [x] Updated privacy-policy text (new name, with the old name noted)
- [x] The More tab is now Settings (gear icon); its page is headed Settings,
      with Appearance, the daily reminder and "About Muscle UI"
- [x] Home: one "Log today" card (the second "Today's log" card is gone);
      Workout history and Most recent workout removed from Home (past
      workouts are on the Workouts tab); Training calendar and Body progress stay
- [x] Post-workout: session RPE is worked out automatically as the rounded
      average RPE of the rated sets (shown with how many sets it uses); the
      1-10 picker is gone; older hand-picked values are kept until sets are rated

### Play Console for v0.3.14
1. Run the **Google Play signed AAB** workflow with release `0.3.14` and upload
   the `.aab` from the `muscleui-v0314-play-aab` artifact.
2. Store listing > App name: `Muscle UI`. Update the descriptions from
   PLAY_STORE_LISTING.md (they now say Muscle UI).
3. Paste the v0.3.14 release notes below (or the first-production notes if
   this is the first public version).
4. Publish the updated docs/privacy-policy.html (same web address).
5. Health apps declaration (App content > Health apps): tick Activity and
   Fitness, Diseases and Conditions Management, and Medication and Treatment
   Management. v0.3.14 was rejected on 25 Dec 2026 ("Inaccurate Health Apps
   Declaration") because these were missing while the old "MuscleTrack T2D"
   description (Type 2 diabetes, medication timeline) was still on the listing.
   Replace the store listing text with PLAY_STORE_LISTING.md first.
   Data safety: no change (no new data).
6. Screenshots: replace any that show the old name on Home or the welcome page.

## Technical release readiness (v0.3.13 and earlier)
- [x] Display name: Muscle UI from v0.3.14 (MuscleTrack up to v0.3.13)
- [x] Existing package/application ID retained: `au.com.muscletrack.t2d`
- [x] Version: `0.3.13+43`. v0.3.12 was not released on Play: its features ship in
      v0.3.13, and users update straight from v0.3.11 (the database upgrade runs
      steps v4 to v7 in one go; checked against the v0.3.11 schema, data kept)
- [x] Target API 36
- [x] Same patch chain as the preview APK
- [x] Workout-only user interface
- [x] Training calendar
- [x] Exercises, sets, reps, load, duration and notes
- [x] Streaks, levels and rewards
- [x] 3D body map for trained muscle groups
- [x] Workout timer
- [x] Daily activity entered manually from a smartwatch (steps, active minutes, active kcal)
- [x] Blue night mode
- [x] Daily workout reminder (local notification, on/off and time in Settings); default 8:00 am with a "Good morning" message, skipped on days already logged
- [x] In-app updates from Google Play (background download, then Restart)
- [x] Beating-heart animation in the Home greeting card
- [x] Copy a previous workout into a new entry (Log Workout and Workout history)
- [x] New app icon: a red heart with a measuring tape on blue
- [x] 3D body map: the posing hologram (wave, double biceps, twisting back
      pose) plays on opening and after 5 s idle; touching stops it and shows
      front and back hologram images side by side where tapped muscles glow;
      no animation when Android "Remove animations" is on
- [x] Personal profile: name, age and gender on the welcome page; edit from your initials on Home
- [x] Body progress 3D view: weekly/monthly heat map (red > twice a week, orange up to twice, neutral untrained), % share badges, prompts for lagging muscle groups, colour legend
- [x] Exercise list: 67 exercises in 6 groups, searchable, custom names allowed; each exercise's main muscles count toward Body progress (including older workouts with matching names)
- [x] Set RPE: an RPE box on every set (slide a 1-10 bar; 10 = no reps left), (i) explains the scale; kept when editing, blank when copying a workout
- [x] Strength stats: Body progress > Stats shows sessions and strength change per muscle group over 1 week, 1 month, 6 months, 1-5 or 10 years (e1RM of each listed exercise, first vs latest workout of the period; bodyweight exercises compare reps)
- [x] Strength chart: tapping a muscle group in Stats opens a kg-over-time line chart per exercise (heaviest weight lifted or estimated 1RM), touch for a workout's values
- [x] Health biometrics on Home: weight (kg), blood pressure (mmHg), fasting blood sugar (mmol/L), HbA1c (% with mmol/mol) and cholesterol LDL/HDL/non-HDL (mmol/L); trends from 1 week to 10 years; values are recorded and charted only (no ranges, flags or advice)
- [x] Body composition (body fat %, muscle mass, bone mass, body water %, visceral fat rating, waist circumference cm), one chart per measure
- [x] Medication log at the bottom of Home (name, dose, date; any medication, no presets); starts and dose changes are marked on the biometrics charts; no advice
- [x] Appearance (Settings > Appearance): 9 one-tap themes, 13 wallpapers, 9 accent colours, 10 font colours, 4 text sizes and 9 fonts (Atkinson Hyperlegible, Lato, Poppins, Barlow, PT Serif, Space Mono, Comic Neue, Patrick Hand, bundled under the SIL Open Font License)
- [x] Avatar designer (Your account > Design your avatar): 50 3D portraits (25 men, 25 women) filtered by men/women and hairstyle, with skin (8), hair (12) and eye (7) colours; or a drawn avatar (skin, face, hair and colour, eyes, eyebrows, mouth, facial hair, glasses, headwear, outfit and colour, background); shown on Home and the account screen; saved on the device and removed with all app data
- [x] Settings shows the exact version, e.g. "Version 0.3.14 (build 44)"
- [x] Local SQLite storage (database v4 adds age and gender, v5 a per-set RPE column, v6 a biometrics table, v7 body composition columns and a medications table; existing data is kept)
- [x] No meal or dietary logging
- [x] No dosing advice, reminders to take medication or medication management
- [x] No disease-management interface
- [x] No advertising or analytics in this version
- [x] Updated privacy-policy text

## Build (v0.3.13)
Run the **Google Play signed AAB** workflow with release `0.3.13` and download the
`muscletrack-v0313-play-aab` artifact. The `.aab` inside is the file to upload.

## Play Console (v0.3.13)
1. Upload the signed v0.3.13 AAB to the track you are rolling out to.
2. Paste the release notes below (they cover v0.3.12 too, since it was skipped).
3. Update screenshots to show the current interface, including night mode.
   In Store listing, replace the app icon with `tool/icon/play_store_icon_512.png`
   (Play does not take the listing icon from the AAB).
4. In the Health apps declaration, alongside workout logging, include:
   - manually entered daily activity (steps, active minutes, active calories);
   - health measurements the user records (body weight, blood pressure,
     blood glucose, HbA1c and cholesterol);
   - body composition (body fat, muscle, bone, water, visceral fat, waist);
   - the user's own medication log (name, dose, date; a personal record with
     no dosing advice or reminders).
   The app records and charts these values only: it gives no diagnosis,
   targets, or treatment or dosing advice.
5. Data safety: the profile (name, age, gender), reminders, daily activity,
   health measurements, medication log and workouts stay on the device and are
   not collected or shared. The app makes no network requests of its own
   (apart from Google Play's in-app update check).
   Publish the updated docs/privacy-policy.html, which lists all of them.
6. Notifications: the app asks for Android's notification permission once.
   No extra Play declaration is needed (no exact-alarm permission is used).

## Testing in-app updates
In-app updates only work for a copy installed from Google Play, and only
show when Play has a newer version than the one installed:
1. Install v0.3.10 or later from your testing track.
2. Publish a later build (higher version code) to the same track.
3. Open the installed app: Play asks to update, downloads it in the
   background, then the app shows "A new version of Muscle UI is ready"
   with a Restart button.

## Suggested release notes
What's new in Muscle UI 0.3.15:
- MuscleTrack is now called Muscle UI. Your workouts, settings and avatar are all kept.
- Session RPE is now worked out for you from the RPE of your sets
- A tidier Home page, and the More tab is now Settings
- Body measurements on Home: weight and body composition, with trends

v0.3.14 notes (not released):
What's new in Muscle UI 0.3.14:
- MuscleTrack is now called Muscle UI. Your workouts, health records, settings and avatar are all kept.
- Session RPE is now worked out for you from the RPE of your sets
- A tidier Home page, and the More tab is now Settings

First production release (new users), if 0.3.15 is the first public version:
Welcome to Muscle UI (formerly MuscleTrack), a private workout log:
- Log exercises, sets, reps, load and RPE; session RPE is worked out for you
- Body progress in 3D and strength charts for each muscle group
- Weight and body composition trends
- Training calendar, streaks and a daily reminder
- 3D avatars, themes and fonts
Everything stays on your phone.

v0.3.13 (if it is not released yet):
What's new in MuscleTrack 0.3.13:
- Your avatar: pick one of 50 3D portraits and change its skin, hair and eye colour
- Personal profile: name, age and gender
- Health biometrics and body composition, with trends from 1 week to 10 years
- Medication log, marked on your biometric charts
- Body progress in 3D and strength charts for each muscle group
- Exercise list and RPE for every set
- Themes, fonts and text size
- Daily reminder at 8 am
