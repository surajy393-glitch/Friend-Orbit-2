# Friend Orbit - Product Requirements Document

## Original Problem Statement
User uploaded a zip file for Friend Orbit Telegram WebApp. The application visualizes relationships as a solar system where users are the "Sun" and their friends, family, and partners orbit around them based on relationship closeness (gravity score).

## Latest Updates (Feb 5, 2026 - 3D Orbiting Feature)

### New Features Implemented
1. **3D Orbiting Animation** - Planets now revolve around the sun like a real solar system
   - CSS 3D transforms with `rotateX(60deg)` perspective
   - Each planet has its own orbit duration (inner=20s, goldilocks=35s, outer=50s)
   - Continuous `rotate(360deg)` animation on orbit paths
   - Planets spread out at different starting angles

2. **Gravity Starts at 0%** - New people start with 0% gravity score
   - Previously started at 80% 
   - Now relationships must be built through interactions
   - Each interaction adds +25% gravity

3. **Interaction Visual Feedback** 
   - Animated gravity meter with shimmer effect
   - "+25%" badge shows score increase
   - Toast notification: "+25% Gravity! [Name] moved closer to you"
   - 1.5s animation showing the boost

### UI Components Changed
- `UniverseMap.jsx` - Completely rewritten for 3D orbit animation
- `index.css` - Added 3D keyframes, orbit animations, shimmer effects
- `PersonProfile.jsx` - Added interaction animation states
- `server.py` - Changed default gravity from 80 to 0, increased boost to 25

## App Description
Friend Orbit helps users maintain meaningful relationships by:
- Visualizing connections as planets in orbital zones (Inner Circle, Goldilocks Zone, Outer Rim)
- **3D perspective view** with planets actually orbiting the sun
- Tracking "gravity scores" that start at 0% and build through interactions
- Providing daily "social battery" suggestions
- Storing "memory meteors" (notes) about each person
- Enabling Telegram-based invites to connect with people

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

### Deep Analysis Session Features (Feb 5, 2026)
1. **Filter Sheet in Universe** - Full-featured filtering by relationship type and archetype
2. **Export Data** - Download all user data as JSON backup
3. **Archived People Page** - View, restore, or permanently delete archived people
4. **Notification Settings Persistence** - Daily reminders and drift alerts saved to database
5. **Input Validation** - Server-side validation for archetypes and relationship types
6. **Error Boundary** - React error boundary for graceful crash handling
7. **Fixed Chat Button** - Now correctly links to Telegram user profile

### 3D Orbiting Feature (Feb 5, 2026)
1. **3D Universe View** - Planets orbit around sun with CSS 3D transforms
2. **Different Orbit Speeds** - Inner planets orbit faster than outer ones
3. **Starting Gravity at 0%** - Build relationships through interactions
4. **+25% Per Interaction** - More impactful gravity boosts
5. **Visual Feedback** - Animated gravity meter, shimmer, "+25%" indicator

## Gravity System

### Orbit Zones
| Zone | Gravity Range | Orbit Speed |
|------|--------------|-------------|
| Inner Circle | 60-100% | 20-25 seconds |
| Goldilocks Zone | 30-59% | 35-40 seconds |
| Outer Rim | 0-29% | 50-55 seconds |

### Interaction Boost
- Each interaction: +25% gravity
- Maximum gravity: 100%
- Daily decay: Configurable based on drift_strictness

## API Endpoints

### Key Changes
- `POST /api/people` - Now creates people with 0% gravity
- `POST /api/people/{id}/interaction` - Returns `previous_score` and `score_change` for animation

## Files Modified

### 3D Orbiting Feature
- `/app/frontend/src/components/UniverseMap.jsx` - Complete rewrite for 3D orbiting
- `/app/frontend/src/index.css` - Added 3D animations (orbit3d, sun-pulse, interaction-boost, shimmer)
- `/app/frontend/src/pages/PersonProfile.jsx` - Added interaction animation states
- `/app/backend/server.py` - Changed gravity defaults and boost values

## Testing Status
- Backend: 100% API tests passing
- Frontend: Visual testing confirmed 3D orbiting works
- Interaction animation: Tested with API calls

## Prioritized Backlog

### P0 (Critical) - NONE
All core functionality working

### P1 (High)
- Push notifications via Telegram for battery reminders
- Import data from backup JSON

### P2 (Medium)
- Analytics dashboard with history charts
- Custom notification timing

### P3 (Future)
- AI-powered suggestions
- Multi-language support
