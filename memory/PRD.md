# Friend Orbit - Product Requirements Document

## Original Problem Statement
User uploaded a zip file for Friend Orbit Telegram WebApp. The application visualizes relationships as a solar system where users are the "Sun" and their friends, family, and partners orbit around them based on relationship closeness (gravity score).

## App Description
Friend Orbit helps users maintain meaningful relationships by:
- Visualizing connections as planets in orbital zones (Inner Circle, Goldilocks Zone, Outer Rim)
- Tracking "gravity scores" that decay without interaction
- Providing daily "social battery" suggestions
- Storing "memory meteors" (notes) about each person
- Enabling Telegram-based invites to connect with people

## User Personas
- **Primary**: Individuals who want to maintain meaningful relationships and stay connected
- **Secondary**: Users who need reminders to reach out to people they care about

## Architecture
- **Frontend**: React 19 + TailwindCSS + Radix UI (Shadcn) components
- **Backend**: FastAPI with Motor (async MongoDB driver)
- **Database**: MongoDB
- **Bot**: Telegram Bot API with webhook
- **Scheduler**: APScheduler for daily gravity decay

## What's Been Implemented

### Core Features (Original)
- User authentication via Telegram WebApp or demo mode
- People (planets) management with relationship types (partner, family, friend)
- Gravity score system that decays over time without interactions
- Orbit zones (inner, goldilocks, outer) based on gravity scores
- Social battery logging with suggestions
- Memory meteors for storing notes about people
- Invite system for connecting people
- Telegram bot with webhook integration
- Space-themed UI with orbital visualization

### New Features (Feb 5, 2026 - Deep Analysis Session)
1. **Filter Sheet in Universe** - Full-featured filtering by relationship type and archetype
2. **Export Data** - Download all user data as JSON backup
3. **Archived People Page** - View, restore, or permanently delete archived people
4. **Notification Settings Persistence** - Daily reminders and drift alerts saved to database
5. **Input Validation** - Server-side validation for archetypes and relationship types
6. **Error Boundary** - React error boundary for graceful crash handling
7. **Fixed Chat Button** - Now correctly links to Telegram user profile
8. **Tailwind Safelist** - Dynamic archetype colors work properly

## Bug Fixes (Feb 5, 2026)
1. Filter button in Universe page now opens properly (added SheetTrigger)
2. Chat button uses connected person's Telegram ID instead of empty URL
3. Notification settings now persist to database
4. Dynamic Tailwind classes work via safelist

## API Endpoints

### Users
- `POST /api/auth/telegram` - Authenticate user
- `GET /api/users/{telegram_id}` - Get user by Telegram ID
- `PATCH /api/users/{user_id}` - Update user settings
- `POST /api/users/{user_id}/onboard` - Complete onboarding
- `GET /api/users/{user_id}/export` - Export all user data
- `DELETE /api/users/{user_id}/data` - Delete all user data

### People (Planets)
- `POST /api/people` - Create person
- `GET /api/people` - Get all people
- `GET /api/people/archived` - Get archived people
- `GET /api/people/{person_id}` - Get specific person
- `PATCH /api/people/{person_id}` - Update person
- `DELETE /api/people/{person_id}` - Archive person
- `POST /api/people/{person_id}/interaction` - Log interaction
- `POST /api/people/{person_id}/restore` - Restore archived person
- `DELETE /api/people/{person_id}/permanent` - Permanently delete

### Meteors (Notes)
- `POST /api/meteors` - Create meteor
- `GET /api/meteors` - Get meteors
- `PATCH /api/meteors/{meteor_id}` - Update meteor
- `DELETE /api/meteors/{meteor_id}` - Archive meteor

### Battery & Stats
- `POST /api/battery` - Log battery score
- `GET /api/battery/{user_id}` - Get battery status
- `GET /api/stats/{user_id}` - Get user statistics

### Invites
- `POST /api/invites` - Create invite
- `POST /api/invites/{token}/accept` - Accept invite

## Configuration
- **Preview URL**: https://friend-orbit-app.preview.emergentagent.com
- **Telegram Bot**: @Friendorbitbot
- **Webhook**: Configured and active

## Database Schema

### Users Collection
```json
{
  "id": "uuid",
  "telegram_id": "string",
  "display_name": "string",
  "timezone": "string",
  "inner_circle_size": 6,
  "drift_strictness": "gentle|normal|strict",
  "onboarded": true,
  "last_battery": 50,
  "daily_reminder": true,
  "drift_alerts": true,
  "digest_time": "10:00"
}
```

### People Collection
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "name": "string",
  "relationship_type": "partner|family|friend",
  "archetype": "Anchor|Spark|Sage|Comet",
  "gravity_score": 80.0,
  "pinned": false,
  "archived": false
}
```

## Prioritized Backlog

### P0 (Critical) - NONE
All core functionality working

### P1 (High)
- Push notifications via Telegram for battery reminders
- Import data from backup JSON

### P2 (Medium)
- Analytics dashboard with history charts
- Custom notification timing
- Relationship strength visualization over time

### P3 (Future)
- AI-powered suggestions based on patterns
- Group chat detection
- Calendar integration for birthdays
- Multi-language support

## Testing Status
- Backend: 100% (17/17 tests passed)
- Frontend: 100% (all features verified working)
- Test report: /app/test_reports/iteration_4.json

## Files Modified in This Session
- `/app/frontend/src/pages/Universe.jsx` - Added filter sheet with SheetTrigger
- `/app/frontend/src/pages/Settings.jsx` - Added export, archived, notification persistence
- `/app/frontend/src/pages/PersonProfile.jsx` - Fixed chat button URL
- `/app/frontend/src/pages/Archived.jsx` - NEW: Archived people page
- `/app/frontend/src/components/ErrorBoundary.jsx` - NEW: React error boundary
- `/app/frontend/src/App.js` - Added ErrorBoundary and Archived route
- `/app/frontend/tailwind.config.js` - Added safelist for dynamic colors
- `/app/backend/server.py` - Added export, archived APIs, validation, notification fields
