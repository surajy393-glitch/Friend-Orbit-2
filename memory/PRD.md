# Friend Orbit - PRD

## Original Problem Statement
User uploaded a zip file for Friend Orbit Telegram WebApp and needed to set up the Telegram bot and webapp with the provided BOT_TOKEN.

## App Description
Friend Orbit is a Telegram WebApp that helps users maintain and visualize their relationships as a universe. Users are the "Sun" and their friends, family, and partners orbit around them based on relationship closeness (gravity score).

## User Personas
- **Primary**: Individuals who want to maintain meaningful relationships and stay connected with their inner circle
- **Secondary**: Users who need help remembering to reach out to people they care about

## Core Features (Implemented)
- User authentication via Telegram WebApp or demo mode
- People (planets) management with relationship types (partner, family, friend)
- Gravity score system that decays over time without interactions
- Orbit zones (inner, goldilocks, outer) based on gravity scores
- Social battery logging with suggestions
- Memory meteors for storing notes about people
- Invite system for connecting people
- Telegram bot with webhook integration
- Beautiful space-themed UI

## Architecture
- **Frontend**: React 19 + TailwindCSS + Radix UI components
- **Backend**: FastAPI with Motor (async MongoDB driver)
- **Database**: MongoDB
- **Bot**: Telegram Bot API with webhook

## What's Been Implemented (Feb 5, 2026)
1. Extracted and set up the uploaded codebase
2. Updated Telegram BOT_TOKEN to user-provided token
3. Configured webhook for Telegram bot
4. Fixed environment URLs to use correct preview URL
5. Verified all API endpoints working
6. Frontend and backend services running

## Configuration
- **Preview URL**: https://1d0169df-30f1-41ec-9950-fca3992932b8.preview.emergentagent.com
- **Telegram Bot**: @Friendorbitbot
- **Webhook**: Configured and active

## Prioritized Backlog
### P0 (Critical)
- None - core functionality working

### P1 (High)
- Add notifications for drifting relationships
- Implement analytics dashboard

### P2 (Medium)
- Add more archetype options
- Implement relationship strength visualization
- Add export/backup feature

## Next Tasks
- Test bot interaction via Telegram
- Add more onboarding guidance
- Implement push notifications for daily battery check
