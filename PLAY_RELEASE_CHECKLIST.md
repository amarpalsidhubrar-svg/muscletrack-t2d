# MuscleTrack v0.3.9 — Google Play release checklist

## Technical release readiness
- [x] Display name: MuscleTrack
- [x] Existing package/application ID retained: `au.com.muscletrack.t2d`
- [x] Version: `0.3.9+39` (version code 19 was already used on Play)
- [x] Target API 36
- [x] Same patch chain as the tested v0.3.9 preview APK
- [x] Workout-only user interface
- [x] Training calendar
- [x] Exercises, sets, reps, load, duration and notes
- [x] Streaks, levels and rewards
- [x] 3D body map for trained muscle groups
- [x] Workout timer
- [x] Daily activity entered manually from a smartwatch (steps, active minutes, active kcal)
- [x] Blue night mode
- [x] Daily workout reminder (local notification, on/off and time in More)
- [x] Local SQLite storage
- [x] No meal or dietary logging
- [x] No medication logging
- [x] No disease-management interface
- [x] No advertising or analytics in this version
- [x] Updated privacy-policy text

## Build
Run the **Google Play signed AAB** workflow and download the
`muscletrack-v039-play-aab` artifact. The `.aab` inside is the file to upload.

## Play Console
1. Upload the signed v0.3.9 AAB to the track you are rolling out to.
2. Paste the release notes below.
3. Update screenshots to show the current interface, including night mode.
4. In the Health apps declaration, include manually entered daily activity
   (steps, active minutes, active calories) alongside workout logging.
5. Data safety: no change needed. Reminders, daily activity and workouts stay
   on the device and are not collected or shared.
6. Notifications: the app asks for Android's notification permission once.
   No extra Play declaration is needed (no exact-alarm permission is used).

## Suggested release notes
What's new in MuscleTrack 0.3.9:
- Daily workout reminder: pick a time in More. It skips days you've already logged.
- New blue night mode
- Streaks, levels and rewards
- Log trained muscles on a rotatable 3D body map
- Built-in workout timer
- Daily activity: enter steps, active minutes and calories from your smartwatch
