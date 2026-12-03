# MuscleTrack v0.3.11 — Google Play release checklist

## Technical release readiness
- [x] Display name: MuscleTrack
- [x] Existing package/application ID retained: `au.com.muscletrack.t2d`
- [x] Version: `0.3.11+41` (previous Play build: `0.3.10+40`)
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
- [x] Daily workout reminder (local notification, on/off and time in More)
- [x] In-app updates from Google Play (background download, then Restart)
- [x] Beating-heart animation in the Home greeting card
- [x] Copy a previous workout into a new entry (Log Workout and Workout history)
- [x] New app icon: a red heart with a measuring tape on blue
- [x] 3D body map: after 5 s idle the rendered hologram (wave, double biceps,
      twisting back pose) plays; touching shows the drawn front/back figure
      with a beating heart where tapped muscles light up; no hologram when
      Android "Remove animations" is on
- [x] Local SQLite storage
- [x] No meal or dietary logging
- [x] No medication logging
- [x] No disease-management interface
- [x] No advertising or analytics in this version
- [x] Updated privacy-policy text

## Build
Run the **Google Play signed AAB** workflow and download the
`muscletrack-v0311-play-aab` artifact. The `.aab` inside is the file to upload.

## Play Console
1. Upload the signed v0.3.11 AAB to the track you are rolling out to.
2. Paste the release notes below.
3. Update screenshots to show the current interface, including night mode.
   In Store listing, replace the app icon with `tool/icon/play_store_icon_512.png`
   (Play does not take the listing icon from the AAB).
4. In the Health apps declaration, include manually entered daily activity
   (steps, active minutes, active calories) alongside workout logging.
5. Data safety: no change needed. Reminders, daily activity and workouts stay
   on the device and are not collected or shared.
6. Notifications: the app asks for Android's notification permission once.
   No extra Play declaration is needed (no exact-alarm permission is used).

## Testing in-app updates
In-app updates only work for a copy installed from Google Play, and only
show when Play has a newer version than the one installed:
1. Install v0.3.10 or later from your testing track.
2. Publish a later build (higher version code) to the same track.
3. Open the installed app: Play asks to update, downloads it in the
   background, then the app shows "A new version of MuscleTrack is ready"
   with a Restart button.

## Suggested release notes
What's new in MuscleTrack 0.3.11:
- Copy a previous workout: start a new log from an earlier session's exercises, sets and weights
- A beating heart on the Home screen shows how your training is going
- New 3D body map: a hologram that waves and strikes bodybuilding poses when you pause, plus front and back views where tapped muscles light up
- New app icon: a heart with a measuring tape
