# Friend Orbit - Product Requirements Document

## Original Problem Statement
User uploaded a zip file for Friend Orbit Telegram WebApp. The application visualizes relationships as a solar system where users are the "Sun" and their friends, family, and partners orbit around them based on relationship closeness (gravity score).

## Latest Updates (Feb 5, 2026 - Flat 2D Orbiting v3.1)

### New Features Implemented
1. **Flat 2D Orbiting Animation** - Complete UI overhaul from 3D tilted view to flat 2D
   - Planets orbit in a flat circular path around the sun
   - Planets remain **upright** (not tilted) for better readability and tapping
   - Counter-rotate animation keeps planet labels readable during orbit
   - Orbit duration: 60-100 seconds (slower than before for better UX)

2. **Gravity System Overhaul**
   - **New people start at 0% gravity** (180px distance - outer rim)
   - **+2% per interaction** (previously +25%)
   - **-4% per day missed** (uniform decay rate)
   - **Negative gravity hides planets** from universe view
   - Planets reappear when gravity becomes positive again

3. **Distance Display**
   - Shows distance in pixels from sun to orbit
   - 0% gravity = 180px (maximum distance, outer rim)
   - 100% gravity = 50px (minimum distance, closest to sun)
   - Distance decreases as gravity increases

4. **Mobile-Optimized Layout**
   - Reduced orbit sizes to fit mobile screens (400px width)
   - Inner ring: 130px, Goldilocks: 230px, Outer: 340px
   - All planets visible without scrolling

### UI Components Changed
- `UniverseMap.jsx` - Rewritten for flat 2D orbit animation
- `index.css` - New CSS keyframes: `orbitFlat`, `counterRotate`
- `PersonProfile.jsx` - Shows distance in px, decay rule "-4%/day"
- `server.py` - Changed gravity logic: +2%, -4%, distance calculation
- `App.js` - Version tag v3.1-Flat for cache debugging

## App Description
Friend Orbit helps users maintain meaningful relationships by:
- Visualizing connections as planets in orbital zones (Inner Circle, Goldilocks Zone, Outer Rim)
- **Flat 2D orbit view** with planets circling the sun
- Tracking "gravity scores" that start at 0% and build through interactions
- **Distance-based visualization**: closer = stronger relationship
- Providing daily "social battery" suggestions
- Storing "memory meteors" (notes) about each person
- Enabling Telegram-based invites to connect with people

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
3. **Add People** - Partner (max 1), Family, Friends with archetypes
4. **Log Interactions** - +2% gravity per interaction
5. **Memory Meteors** - Notes/reminders for each person
6. **Social Battery** - Daily check-in with suggestions
7. **Archived People** - Soft delete with restore option
8. **Export Data** - Download all data as JSON
9. **Notification Settings** - Daily reminders, drift alerts
10. **Telegram Integration** - Bot commands, WebApp, invites

### Gravity Rules
| Action | Effect |
|--------|--------|
| Log Interaction | +2% gravity |
| Day without interaction | -4% gravity |
| New person added | Starts at 0% |
| Gravity < 0% | Planet hidden |
| Pinned person | No decay |

### Distance Formula
```
MAX_DISTANCE = 180px (outer rim)
MIN_DISTANCE = 50px (inner circle)
distance = 180 - (gravity_score / 100 * 130)
```

## Testing Status
- Backend: 100% (17/17 tests pass)
- Frontend: 100% (all features verified)
- Test files: `/app/backend/tests/test_gravity_system.py`

## Pending/Future Tasks

### P1 - High Priority
- [ ] Push Notifications - Backend scheduler to send drift alerts via Telegram
- [ ] Backend Refactoring - Split `server.py` into modules (/routes, /models, /services)

### P2 - Medium Priority
- [ ] API Rate Limiting - Protect backend from abuse
- [ ] Custom Cadence - User-defined check-in frequency per person

### P3 - Future
- [ ] AI-driven Suggestions - Smart interaction recommendations
- [ ] Calendar Integration - Sync birthdays from external calendars
- [ ] PWA Support - Offline access
- [ ] Multi-language Support - i18n

## Known Issues
- Telegram WebApp caching - Users may need to clear cache to see updates
- Version tag (v3.1-Flat) helps confirm which version is loaded

## Credentials for Testing
- Set localStorage: `fo_demo_id` = `test_demo_123`
- Navigate to `/universe` to see test data
