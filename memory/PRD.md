# Friend Orbit - Product Requirements Document

## Original Problem Statement
User uploaded a zip file for Friend Orbit Telegram WebApp. The application visualizes relationships as a solar system where users are the "Sun" and their friends, family, and partners orbit around them based on relationship closeness (gravity score).

## Latest Updates (Feb 5, 2026 - Daily Interaction Limit v3.2)

### New Features Implemented
1. **Daily Interaction Limit**
   - Users can only log ONE interaction per person per day
   - After logging, the button shows a lock icon with countdown
   - Resets at 00:00 (midnight) in user's local timezone
   - Auto-detects user's timezone via browser's Intl API

2. **Timezone-Aware Reset**
   - Backend uses `zoneinfo.ZoneInfo` for timezone handling
   - Frontend passes `user_timezone` parameter to API calls
   - Countdown timer shows hours and minutes until midnight

3. **Locked State UI**
   - Button changes from "Log Interaction" to lock icon + countdown
   - Info box shows "Today's interaction logged! Resets at midnight."
   - Real-time countdown updates every minute

### Previous Updates (v3.1)
1. **Flat 2D Orbiting Animation** - Planets orbit in flat circular path
2. **Gravity System**: +2% per interaction, -4% per day missed
3. **Distance Display**: 0% = 180px (outer), 100% = 50px (inner)

## App Description
Friend Orbit helps users maintain meaningful relationships by:
- Visualizing connections as planets in orbital zones
- **Daily interaction logging** - One interaction per person per day
- Tracking "gravity scores" that build through consistent interactions
- **Timezone-aware resets** at midnight in user's local time
- Providing daily "social battery" suggestions
- Storing "memory meteors" (notes) about each person

## Architecture
- **Frontend**: React 19 + Vite + TailwindCSS + Shadcn/UI
- **Backend**: FastAPI with Motor (async MongoDB driver)
- **Database**: MongoDB
- **Bot**: Telegram Bot API with webhook
- **Scheduler**: APScheduler for daily gravity decay

## What's Been Implemented

### Core Features
1. **Universe Map** - Flat 2D orbiting solar system visualization
2. **Person Profiles** - Detailed view with gravity meter, distance, zone
3. **Daily Interaction Limit** - One interaction per person per day
4. **Timezone Detection** - Auto-detects user's timezone
5. **Add People** - Partner (max 1), Family, Friends with archetypes
6. **Memory Meteors** - Notes/reminders for each person
7. **Social Battery** - Daily check-in with suggestions
8. **Archived People** - Soft delete with restore option
9. **Export Data** - Download all data as JSON
10. **Telegram Integration** - Bot commands, WebApp, invites

### Gravity Rules
| Action | Effect |
|--------|--------|
| Log Interaction | +2% gravity (once per day) |
| Day without interaction | -4% gravity |
| New person added | Starts at 0% |
| Gravity < 0% | Planet hidden |
| Pinned person | No decay |

### API Changes for Daily Limit
```
GET /api/people/{id}?user_timezone=Asia/Kolkata
  Response includes:
  - can_interact_today: boolean
  - next_interaction_at: ISO datetime
  - time_until_reset: "Xh Ym" string

POST /api/people/{id}/interaction?user_timezone=Asia/Kolkata
  - Returns 200 on success (first interaction of day)
  - Returns 429 if already interacted today
```

## Testing Status
- Backend: All tests pass
- Frontend: All features verified
- Daily limit: Tested with timezone=Asia/Kolkata

## Pending/Future Tasks

### P1 - High Priority
- [ ] Push Notifications - Backend scheduler to send drift alerts via Telegram
- [ ] Backend Refactoring - Split `server.py` into modules

### P2 - Medium Priority
- [ ] API Rate Limiting - Protect backend from abuse
- [ ] Custom Cadence - User-defined check-in frequency per person

### P3 - Future
- [ ] AI-driven Suggestions - Smart interaction recommendations
- [ ] Calendar Integration - Sync birthdays from external calendars
- [ ] PWA Support - Offline access
- [ ] Multi-language Support - i18n

## Known Issues
- **Telegram WebApp caching** - Users may need to:
  1. Remove and re-add the bot
  2. Clear Telegram app cache
  3. Force close and restart Telegram
- Version tag (v3.2-Daily) helps confirm which version is loaded

## Credentials for Testing
- Set localStorage: `fo_demo_id` = `test_demo_123`
- Navigate to `/universe` to see test data
