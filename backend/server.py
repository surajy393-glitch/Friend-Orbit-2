from fastapi import FastAPI, APIRouter, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional, Dict, Any, Literal
import uuid
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import json
from urllib.parse import parse_qsl
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import httpx

# Valid archetypes and relationship types
VALID_ARCHETYPES = ['Anchor', 'Spark', 'Sage', 'Comet']
VALID_RELATIONSHIP_TYPES = ['partner', 'family', 'friend']
VALID_DRIFT_STRICTNESS = ['gentle', 'normal', 'strict']

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Telegram Bot Token
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
WEBHOOK_SECRET = os.environ.get('WEBHOOK_SECRET', 'default_secret')

# Create the main app
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Scheduler for cron jobs
scheduler = AsyncIOScheduler()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== MODELS ==============

class UserCreate(BaseModel):
    telegram_id: str
    display_name: str
    avatar_url: Optional[str] = None
    timezone: str = "Asia/Kolkata"

class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None
    timezone: Optional[str] = None
    inner_circle_size: Optional[int] = None
    drift_strictness: Optional[str] = None
    daily_reminder: Optional[bool] = None
    drift_alerts: Optional[bool] = None
    digest_time: Optional[str] = None

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    telegram_id: str
    display_name: str
    avatar_url: Optional[str] = None
    timezone: str = "Asia/Kolkata"
    inner_circle_size: int = 6
    drift_strictness: str = "normal"  # gentle, normal, strict
    onboarded: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_battery: Optional[int] = None
    last_battery_at: Optional[datetime] = None
    daily_reminder: bool = True
    drift_alerts: bool = True
    digest_time: str = "10:00"

class PersonCreate(BaseModel):
    name: str
    relationship_type: str  # partner, family, friend
    relationship_subtype: Optional[str] = None  # mom, dad, brother, etc.
    archetype: Optional[str] = None  # Anchor, Spark, Sage, Comet
    cadence_days: int = 7
    tags: List[str] = []
    pinned: bool = False
    
    @field_validator('relationship_type')
    @classmethod
    def validate_relationship_type(cls, v):
        if v not in VALID_RELATIONSHIP_TYPES:
            raise ValueError(f'relationship_type must be one of {VALID_RELATIONSHIP_TYPES}')
        return v
    
    @field_validator('archetype')
    @classmethod
    def validate_archetype(cls, v):
        if v is None:
            return 'Anchor'  # Default
        # Normalize case (accept 'anchor', 'ANCHOR', etc.)
        normalized = v.capitalize()
        if normalized not in VALID_ARCHETYPES:
            raise ValueError(f'archetype must be one of {VALID_ARCHETYPES}')
        return normalized

class PersonUpdate(BaseModel):
    name: Optional[str] = None
    archetype: Optional[str] = None
    cadence_days: Optional[int] = None
    tags: Optional[List[str]] = None
    pinned: Optional[bool] = None
    archived: Optional[bool] = None
    
    @field_validator('archetype')
    @classmethod
    def validate_archetype(cls, v):
        if v is None:
            return None
        normalized = v.capitalize()
        if normalized not in VALID_ARCHETYPES:
            raise ValueError(f'archetype must be one of {VALID_ARCHETYPES}')
        return normalized

class Person(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    relationship_type: str
    relationship_subtype: Optional[str] = None
    archetype: str = "Anchor"
    cadence_days: int = 7
    tags: List[str] = []
    pinned: bool = False
    archived: bool = False
    gravity_score: float = 0.0  # Start at 0% - build relationship through interactions
    distance_from_sun: int = 180  # Start at max distance (outer rim)
    last_interaction: Optional[datetime] = None
    telegram_user_id: Optional[str] = None
    connected: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MeteorCreate(BaseModel):
    person_id: str
    content: str
    tag: Optional[str] = None
    due_date: Optional[str] = None

class MeteorUpdate(BaseModel):
    content: Optional[str] = None
    tag: Optional[str] = None
    done: Optional[bool] = None
    archived: Optional[bool] = None

class Meteor(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    person_id: str
    user_id: str
    content: str
    tag: Optional[str] = None
    due_date: Optional[str] = None
    done: bool = False
    archived: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class BatteryLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    score: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Invite(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    token: str
    inviter_id: str
    person_id: str
    status: str = "pending"  # pending, accepted, declined
    invitee_telegram_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc) + timedelta(days=7))

# ============== TELEGRAM HELPERS ==============

async def send_telegram_message(chat_id: str, text: str, reply_markup: Optional[Dict] = None):
    """Send a message via Telegram Bot API"""
    if not TELEGRAM_BOT_TOKEN:
        logger.warning("No Telegram bot token configured")
        return
    
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup)
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=payload)
            response.raise_for_status()
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")

def validate_telegram_init_data(init_data: str) -> Optional[Dict]:
    """Validate Telegram Web App init data"""
    if not TELEGRAM_BOT_TOKEN:
        return None
    
    try:
        parsed = dict(parse_qsl(init_data, keep_blank_values=True))
        hash_value = parsed.pop('hash', '')
        
        # Create check string
        data_check_string = '\n'.join(f'{k}={v}' for k, v in sorted(parsed.items()))
        
        # Create secret key
        secret_key = hmac.new(b'WebAppData', TELEGRAM_BOT_TOKEN.encode(), hashlib.sha256).digest()
        
        # Calculate hash
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
        
        if calculated_hash == hash_value:
            user_data = json.loads(parsed.get('user', '{}'))
            return user_data
    except Exception as e:
        logger.error(f"Failed to validate init data: {e}")
    
    return None

# ============== GRAVITY ENGINE ==============

def calculate_gravity_decay(person: Dict) -> float:
    """Calculate gravity decay based on time since last interaction
    
    Rules:
    - Each day missed: -4% gravity
    - If gravity goes negative, planet disappears from universe view
    - Planet reappears when gravity becomes positive again
    """
    base_score = person.get('gravity_score', 0.0)
    last_interaction = person.get('last_interaction')
    pinned = person.get('pinned', False)
    
    if pinned:
        return base_score  # No decay for pinned
    
    if not last_interaction:
        # If never interacted, decay from creation date
        created_at = person.get('created_at')
        if created_at:
            if isinstance(created_at, str):
                created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
            days_since = (datetime.now(timezone.utc) - created_at).days
        else:
            days_since = 0
    else:
        if isinstance(last_interaction, str):
            last_interaction = datetime.fromisoformat(last_interaction.replace('Z', '+00:00'))
        days_since = (datetime.now(timezone.utc) - last_interaction).days
    
    # -4% per day missed (uniform for all relationship types)
    daily_decay = 4.0
    new_score = base_score - (days_since * daily_decay)
    
    # Allow negative scores - planets with negative gravity will be hidden
    return round(new_score, 1)

def get_orbit_zone(gravity_score: float) -> str:
    """Determine orbit zone based on gravity score"""
    if gravity_score >= 60:
        return "inner"
    elif gravity_score >= 30:
        return "goldilocks"
    else:
        return "outer"

async def run_gravity_decay():
    """Cron job to update gravity scores for all people
    
    Rules:
    - Each day without interaction: -4% gravity
    - Updates distance from sun based on new gravity
    - Negative gravity planets will be hidden from UI
    """
    logger.info("Running gravity decay job...")
    MAX_DISTANCE = 180
    MIN_DISTANCE = 50
    
    try:
        async for person in db.people.find({"archived": False}):
            new_score = calculate_gravity_decay(person)
            
            # Calculate new distance from sun
            clamped_score = max(0, new_score)  # Use 0 for distance calc if negative
            new_distance = MAX_DISTANCE - ((clamped_score / 100) * (MAX_DISTANCE - MIN_DISTANCE))
            
            if new_score != person.get('gravity_score') or new_distance != person.get('distance_from_sun'):
                await db.people.update_one(
                    {"id": person['id']},
                    {"$set": {
                        "gravity_score": new_score,
                        "distance_from_sun": round(new_distance)
                    }}
                )
        logger.info("Gravity decay job completed")
    except Exception as e:
        logger.error(f"Gravity decay job failed: {e}")

# ============== BATTERY SUGGESTIONS ==============

def get_suggestions(user: Dict, people: List[Dict], battery_score: int) -> List[Dict]:
    """Get rule-based suggestions based on battery score"""
    # Sort by gravity score (ascending = most drifting first)
    sorted_people = sorted(people, key=lambda p: p.get('gravity_score', 100))
    
    # Number of suggestions based on battery
    if battery_score <= 20:
        count = 1
    elif battery_score <= 50:
        count = 2
    else:
        count = 3
    
    suggestions = []
    for person in sorted_people[:count]:
        suggestions.append({
            "id": person['id'],
            "name": person['name'],
            "gravity_score": person.get('gravity_score', 0),
            "orbit_zone": get_orbit_zone(person.get('gravity_score', 0)),
            "reason": "Drifting - last interaction was a while ago"
        })
    
    return suggestions

# ============== API ROUTES ==============

@api_router.get("/")
async def root():
    return {"message": "Friend Orbit API", "status": "running"}

@api_router.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# ---------- USER ROUTES ----------

@api_router.post("/users", response_model=Dict)
async def create_user(user_data: UserCreate):
    """Create or get user by Telegram ID"""
    existing = await db.users.find_one({"telegram_id": user_data.telegram_id}, {"_id": 0})
    if existing:
        return existing
    
    user = User(**user_data.model_dump())
    doc = user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.users.insert_one(doc.copy())
    doc.pop('_id', None)
    return doc

@api_router.get("/users/{telegram_id}", response_model=Dict)
async def get_user(telegram_id: str):
    """Get user by Telegram ID"""
    user = await db.users.find_one({"telegram_id": telegram_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@api_router.patch("/users/{user_id}", response_model=Dict)
async def update_user(user_id: str, update_data: UserUpdate):
    """Update user settings"""
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if not update_dict:
        raise HTTPException(status_code=400, detail="No update data provided")
    
    result = await db.users.update_one({"id": user_id}, {"$set": update_dict})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    return user

@api_router.post("/users/{user_id}/onboard", response_model=Dict)
async def complete_onboarding(user_id: str):
    """Mark user as onboarded"""
    result = await db.users.update_one({"id": user_id}, {"$set": {"onboarded": True}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    return user

# ---------- PEOPLE ROUTES ----------

@api_router.post("/people", response_model=Dict)
async def create_person(person_data: PersonCreate, user_id: str):
    """Add a new person (planet) to user's orbit
    
    New people start at:
    - 0% gravity score
    - 180px distance from sun (outer rim)
    """
    # Check for existing partner
    if person_data.relationship_type == "partner":
        existing_partner = await db.people.find_one({
            "user_id": user_id, 
            "relationship_type": "partner",
            "archived": False
        })
        if existing_partner:
            raise HTTPException(status_code=400, detail="You can only have one active partner")
    
    person = Person(user_id=user_id, **person_data.model_dump())
    doc = person.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    if doc.get('last_interaction'):
        doc['last_interaction'] = doc['last_interaction'].isoformat()
    
    # Ensure starting values
    doc['gravity_score'] = 0.0
    doc['distance_from_sun'] = 180  # Start at outer rim
    
    await db.people.insert_one(doc.copy())
    doc.pop('_id', None)
    return doc

@api_router.get("/people", response_model=List[Dict])
async def get_people(user_id: str, include_archived: bool = False, user_timezone: str = "UTC"):
    """Get all people in user's orbit"""
    query = {"user_id": user_id}
    if not include_archived:
        query["archived"] = False
    
    people = await db.people.find(query, {"_id": 0}).to_list(1000)
    
    MAX_DISTANCE = 180
    MIN_DISTANCE = 50
    
    # Get user's timezone
    try:
        from zoneinfo import ZoneInfo
        user_tz = ZoneInfo(user_timezone)
    except Exception:
        user_tz = timezone.utc
    
    now_in_user_tz = datetime.now(timezone.utc).astimezone(user_tz)
    
    # Calculate current orbit zones, distances, and interaction availability
    for person in people:
        gravity = person.get('gravity_score', 0)
        person['orbit_zone'] = get_orbit_zone(gravity)
        
        # Calculate distance if not present
        if 'distance_from_sun' not in person:
            clamped_score = max(0, gravity)
            person['distance_from_sun'] = round(MAX_DISTANCE - ((clamped_score / 100) * (MAX_DISTANCE - MIN_DISTANCE)))
        
        # Check if interaction is available today
        last_interaction = person.get('last_interaction')
        person['can_interact_today'] = True
        person['next_interaction_at'] = None
        
        if last_interaction:
            if isinstance(last_interaction, str):
                last_dt = datetime.fromisoformat(last_interaction.replace('Z', '+00:00'))
            else:
                last_dt = last_interaction
            
            last_in_user_tz = last_dt.astimezone(user_tz)
            
            if last_in_user_tz.date() == now_in_user_tz.date():
                person['can_interact_today'] = False
                # Calculate time until midnight
                tomorrow = now_in_user_tz.date() + timedelta(days=1)
                midnight = datetime.combine(tomorrow, datetime.min.time()).replace(tzinfo=user_tz)
                person['next_interaction_at'] = midnight.isoformat()
    
    return people

@api_router.get("/people/archived", response_model=List[Dict])
async def get_archived_people(user_id: str):
    """Get all archived people for a user"""
    people = await db.people.find(
        {"user_id": user_id, "archived": True}, 
        {"_id": 0}
    ).to_list(1000)
    
    for person in people:
        person['orbit_zone'] = get_orbit_zone(person.get('gravity_score', 0))
    
    return people

@api_router.get("/people/{person_id}", response_model=Dict)
async def get_person(person_id: str, user_timezone: str = "UTC"):
    """Get a specific person"""
    person = await db.people.find_one({"id": person_id}, {"_id": 0})
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    
    person['orbit_zone'] = get_orbit_zone(person.get('gravity_score', 0))
    
    # Check if interaction is available today
    try:
        from zoneinfo import ZoneInfo
        user_tz = ZoneInfo(user_timezone)
    except Exception:
        user_tz = timezone.utc
    
    now_in_user_tz = datetime.now(timezone.utc).astimezone(user_tz)
    
    last_interaction = person.get('last_interaction')
    person['can_interact_today'] = True
    person['next_interaction_at'] = None
    person['time_until_reset'] = None
    
    if last_interaction:
        if isinstance(last_interaction, str):
            last_dt = datetime.fromisoformat(last_interaction.replace('Z', '+00:00'))
        else:
            last_dt = last_interaction
        
        last_in_user_tz = last_dt.astimezone(user_tz)
        
        if last_in_user_tz.date() == now_in_user_tz.date():
            person['can_interact_today'] = False
            # Calculate time until midnight
            tomorrow = now_in_user_tz.date() + timedelta(days=1)
            midnight = datetime.combine(tomorrow, datetime.min.time()).replace(tzinfo=user_tz)
            time_until = midnight - now_in_user_tz
            hours = int(time_until.total_seconds() // 3600)
            minutes = int((time_until.total_seconds() % 3600) // 60)
            person['next_interaction_at'] = midnight.isoformat()
            person['time_until_reset'] = f"{hours}h {minutes}m"
    
    return person

@api_router.patch("/people/{person_id}", response_model=Dict)
async def update_person(person_id: str, update_data: PersonUpdate):
    """Update a person"""
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if not update_dict:
        raise HTTPException(status_code=400, detail="No update data provided")
    
    result = await db.people.update_one({"id": person_id}, {"$set": update_dict})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Person not found")
    
    person = await db.people.find_one({"id": person_id}, {"_id": 0})
    person['orbit_zone'] = get_orbit_zone(person.get('gravity_score', 0))
    return person

@api_router.post("/people/{person_id}/interaction", response_model=Dict)
async def log_interaction(person_id: str, user_timezone: str = "UTC"):
    """Log an interaction - increases gravity score by 2%
    
    Limited to ONE interaction per person per day.
    Resets at 00:00 in the user's timezone.
    """
    person = await db.people.find_one({"id": person_id}, {"_id": 0})
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    
    # Check if interaction already logged today (in user's timezone)
    last_interaction = person.get('last_interaction')
    if last_interaction:
        if isinstance(last_interaction, str):
            last_interaction_dt = datetime.fromisoformat(last_interaction.replace('Z', '+00:00'))
        else:
            last_interaction_dt = last_interaction
        
        # Convert to user's timezone to check if it's the same day
        try:
            from zoneinfo import ZoneInfo
            user_tz = ZoneInfo(user_timezone)
        except Exception:
            user_tz = timezone.utc
        
        now_in_user_tz = datetime.now(timezone.utc).astimezone(user_tz)
        last_in_user_tz = last_interaction_dt.astimezone(user_tz)
        
        # Check if last interaction was on the same calendar day in user's timezone
        if last_in_user_tz.date() == now_in_user_tz.date():
            # Calculate time until midnight in user's timezone
            tomorrow = now_in_user_tz.date() + timedelta(days=1)
            midnight = datetime.combine(tomorrow, datetime.min.time()).replace(tzinfo=user_tz)
            time_until_reset = midnight - now_in_user_tz
            hours_left = int(time_until_reset.total_seconds() // 3600)
            minutes_left = int((time_until_reset.total_seconds() % 3600) // 60)
            
            raise HTTPException(
                status_code=429, 
                detail=f"Already interacted today. Resets in {hours_left}h {minutes_left}m"
            )
    
    previous_score = person.get('gravity_score', 0)
    previous_distance = person.get('distance_from_sun', 180)
    
    # Boost gravity score by 2% (max 100)
    new_score = min(100, previous_score + 2)
    
    # Calculate new distance: 0% gravity = 180px (farthest), 100% = 50px (closest)
    MAX_DISTANCE = 180
    MIN_DISTANCE = 50
    new_distance = MAX_DISTANCE - ((new_score / 100) * (MAX_DISTANCE - MIN_DISTANCE))
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.people.update_one(
        {"id": person_id},
        {"$set": {
            "gravity_score": new_score, 
            "last_interaction": now,
            "distance_from_sun": round(new_distance)
        }}
    )
    
    updated = await db.people.find_one({"id": person_id}, {"_id": 0})
    updated['orbit_zone'] = get_orbit_zone(updated.get('gravity_score', 0))
    updated['previous_score'] = previous_score
    updated['score_change'] = new_score - previous_score
    updated['previous_distance'] = previous_distance
    updated['distance_change'] = round(previous_distance - new_distance, 1)
    updated['interaction_locked_until_midnight'] = True
    return updated

@api_router.delete("/people/{person_id}")
async def archive_person(person_id: str):
    """Archive (soft delete) a person"""
    result = await db.people.update_one({"id": person_id}, {"$set": {"archived": True}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Person not found")
    return {"message": "Person archived", "id": person_id}

@api_router.post("/people/{person_id}/restore", response_model=Dict)
async def restore_person(person_id: str):
    """Restore an archived person back to active"""
    result = await db.people.update_one(
        {"id": person_id, "archived": True},
        {"$set": {"archived": False, "gravity_score": 50.0}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Archived person not found")
    
    person = await db.people.find_one({"id": person_id}, {"_id": 0})
    person['orbit_zone'] = get_orbit_zone(person.get('gravity_score', 0))
    
    return person

@api_router.delete("/people/{person_id}/permanent")
async def permanently_delete_person(person_id: str):
    """Permanently delete a person (no recovery)"""
    await db.meteors.delete_many({"person_id": person_id})
    await db.invites.delete_many({"person_id": person_id})
    
    result = await db.people.delete_one({"id": person_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Person not found")
    
    return {"message": "Person permanently deleted", "id": person_id}

# ---------- METEOR ROUTES ----------

@api_router.post("/meteors", response_model=Dict)
async def create_meteor(meteor_data: MeteorCreate, user_id: str):
    """Create a memory meteor"""
    # Verify person belongs to user
    person = await db.people.find_one({"id": meteor_data.person_id, "user_id": user_id})
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    
    meteor = Meteor(user_id=user_id, **meteor_data.model_dump())
    doc = meteor.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.meteors.insert_one(doc.copy())
    doc.pop('_id', None)
    return doc

@api_router.get("/meteors", response_model=List[Dict])
async def get_meteors(user_id: str, person_id: Optional[str] = None):
    """Get meteors for user, optionally filtered by person"""
    query = {"user_id": user_id, "archived": False}
    if person_id:
        query["person_id"] = person_id
    
    meteors = await db.meteors.find(query, {"_id": 0}).to_list(1000)
    return meteors

@api_router.patch("/meteors/{meteor_id}", response_model=Dict)
async def update_meteor(meteor_id: str, update_data: MeteorUpdate):
    """Update a meteor"""
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    if not update_dict:
        raise HTTPException(status_code=400, detail="No update data provided")
    
    result = await db.meteors.update_one({"id": meteor_id}, {"$set": update_dict})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Meteor not found")
    
    meteor = await db.meteors.find_one({"id": meteor_id}, {"_id": 0})
    return meteor

@api_router.delete("/meteors/{meteor_id}")
async def archive_meteor(meteor_id: str):
    """Archive a meteor"""
    result = await db.meteors.update_one({"id": meteor_id}, {"$set": {"archived": True}})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Meteor not found")
    return {"message": "Meteor archived", "id": meteor_id}

# ---------- BATTERY ROUTES ----------

@api_router.post("/battery", response_model=Dict)
async def log_battery(user_id: str, score: int):
    """Log daily social battery score"""
    if not 0 <= score <= 100:
        raise HTTPException(status_code=400, detail="Score must be between 0 and 100")
    
    # Update user's last battery
    now = datetime.now(timezone.utc)
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"last_battery": score, "last_battery_at": now.isoformat()}}
    )
    
    # Log to battery history
    battery_log = BatteryLog(user_id=user_id, score=score)
    doc = battery_log.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.battery_logs.insert_one(doc.copy())
    
    # Get suggestions
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    people = await db.people.find({"user_id": user_id, "archived": False}, {"_id": 0}).to_list(100)
    suggestions = get_suggestions(user, people, score)
    
    return {
        "score": score,
        "logged_at": now.isoformat(),
        "suggestions": suggestions
    }

@api_router.get("/battery/{user_id}", response_model=Dict)
async def get_battery_status(user_id: str):
    """Get current battery status and suggestions"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    last_battery = user.get('last_battery')
    last_battery_at = user.get('last_battery_at')
    
    # Check if battery was logged today
    needs_update = True
    if last_battery_at:
        if isinstance(last_battery_at, str):
            last_battery_at = datetime.fromisoformat(last_battery_at.replace('Z', '+00:00'))
        if last_battery_at.date() == datetime.now(timezone.utc).date():
            needs_update = False
    
    suggestions = []
    if last_battery is not None:
        people = await db.people.find({"user_id": user_id, "archived": False}, {"_id": 0}).to_list(100)
        suggestions = get_suggestions(user, people, last_battery)
    
    return {
        "score": last_battery,
        "logged_at": last_battery_at.isoformat() if last_battery_at else None,
        "needs_update": needs_update,
        "suggestions": suggestions
    }

# ---------- INVITE ROUTES ----------

@api_router.post("/invites", response_model=Dict)
async def create_invite(user_id: str, person_id: str):
    """Generate invite link for a person"""
    # Verify person belongs to user and isn't already connected
    person = await db.people.find_one({"id": person_id, "user_id": user_id}, {"_id": 0})
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    
    if person.get('connected'):
        raise HTTPException(status_code=400, detail="Person is already connected")
    
    # Generate unique token
    token = str(uuid.uuid4())[:12]
    
    invite = Invite(token=token, inviter_id=user_id, person_id=person_id)
    doc = invite.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['expires_at'] = doc['expires_at'].isoformat()
    
    await db.invites.insert_one(doc.copy())
    doc.pop('_id', None)
    
    # Generate invite link
    invite_link = f"https://t.me/Friendorbitbot?start=invite_{token}"
    
    return {
        "invite": doc,
        "link": invite_link,
        "message_template": f"Hey! I added you to my Friend Orbit. Accept to stay connected: {invite_link}"
    }

@api_router.post("/invites/{token}/accept", response_model=Dict)
async def accept_invite(token: str, telegram_id: str):
    """Accept an invite"""
    invite = await db.invites.find_one({"token": token, "status": "pending"}, {"_id": 0})
    if not invite:
        raise HTTPException(status_code=404, detail="Invite not found or expired")
    
    # Check expiry
    expires_at = invite.get('expires_at')
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
    
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invite has expired")
    
    # Update invite
    await db.invites.update_one(
        {"token": token},
        {"$set": {"status": "accepted", "invitee_telegram_id": telegram_id}}
    )
    
    # Update person as connected
    await db.people.update_one(
        {"id": invite['person_id']},
        {"$set": {"connected": True, "telegram_user_id": telegram_id}}
    )
    
    person = await db.people.find_one({"id": invite['person_id']}, {"_id": 0})
    
    return {
        "message": "Invite accepted",
        "person": person
    }

# ---------- TELEGRAM WEBHOOK ----------

@api_router.post("/telegram/webhook/{secret}")
async def telegram_webhook(secret: str, request: Request, background_tasks: BackgroundTasks):
    """Handle Telegram Bot webhook updates"""
    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Invalid webhook secret")
    
    try:
        update = await request.json()
        logger.info(f"Received Telegram update: {json.dumps(update)[:500]}")
        
        # Handle messages
        if 'message' in update:
            message = update['message']
            chat_id = str(message['chat']['id'])
            text = message.get('text', '')
            user = message.get('from', {})
            
            # Handle /start command
            if text.startswith('/start'):
                parts = text.split(' ')
                
                if len(parts) > 1 and parts[1].startswith('invite_'):
                    # Handle invite acceptance
                    token = parts[1].replace('invite_', '')
                    invite = await db.invites.find_one({"token": token, "status": "pending"})
                    
                    if invite:
                        inviter = await db.users.find_one({"id": invite['inviter_id']})
                        inviter_name = inviter.get('display_name', 'Someone') if inviter else 'Someone'
                        
                        reply_markup = {
                            "inline_keyboard": [[
                                {"text": "✅ Accept", "callback_data": f"accept_{token}"},
                                {"text": "❌ Decline", "callback_data": f"decline_{token}"}
                            ]]
                        }
                        
                        await send_telegram_message(
                            chat_id,
                            f"🌌 <b>{inviter_name}</b> invited you to connect on Friend Orbit!\n\nAccept to stay in their universe.",
                            reply_markup
                        )
                    else:
                        await send_telegram_message(chat_id, "This invite link has expired or is invalid.")
                else:
                    # Regular start - show welcome
                    # Add version parameter to force Telegram to reload fresh content
                    frontend_url = os.environ.get('REACT_APP_FRONTEND_URL', os.environ.get('REACT_APP_BACKEND_URL', 'https://gravity-hub-1.preview.emergentagent.com'))
                    # Append cache-busting version parameter
                    webapp_url = f"{frontend_url}?v=3.2"
                    reply_markup = {
                        "inline_keyboard": [[
                            {"text": "🌌 Open Friend Orbit", "web_app": {"url": webapp_url}}
                        ], [
                            {"text": "ℹ️ How it works", "callback_data": "how_it_works"},
                            {"text": "🔒 Privacy", "callback_data": "privacy"}
                        ]]
                    }
                    
                    await send_telegram_message(
                        chat_id,
                        "🌌 <b>Welcome to Friend Orbit</b>\n\nYour relationships as a universe. You're the sun — friends, family, and partners orbit around you based on how close you stay.\n\n<i>No guilt. Just gravity.</i>",
                        reply_markup
                    )
        
        # Handle callback queries
        elif 'callback_query' in update:
            callback = update['callback_query']
            chat_id = str(callback['message']['chat']['id'])
            callback_id = callback['id']
            data = callback.get('data', '')
            user = callback.get('from', {})
            
            if data.startswith('accept_'):
                token = data.replace('accept_', '')
                try:
                    await accept_invite(token, str(user['id']))
                    await send_telegram_message(chat_id, "✅ Connected! You're now in their orbit.")
                    
                    # Notify inviter
                    invite = await db.invites.find_one({"token": token})
                    if invite:
                        inviter = await db.users.find_one({"id": invite['inviter_id']})
                        if inviter:
                            person = await db.people.find_one({"id": invite['person_id']})
                            person_name = person.get('name', 'Someone') if person else 'Someone'
                            await send_telegram_message(
                                inviter['telegram_id'],
                                f"✅ <b>{person_name}</b> accepted your invite! They're now connected."
                            )
                except Exception as e:
                    await send_telegram_message(chat_id, f"Could not accept invite: {str(e)}")
            
            elif data.startswith('decline_'):
                token = data.replace('decline_', '')
                await db.invites.update_one({"token": token}, {"$set": {"status": "declined"}})
                await send_telegram_message(chat_id, "Invite declined.")
            
            elif data == 'how_it_works':
                await send_telegram_message(
                    chat_id,
                    "🪐 <b>How Friend Orbit works:</b>\n\n"
                    "1. <b>Add people</b> to your universe (friends, family, partner)\n"
                    "2. They appear as <b>planets</b> orbiting around you\n"
                    "3. <b>Gravity</b> = how close you are (recent chats = closer)\n"
                    "4. Without interaction, they <b>drift</b> outward\n"
                    "5. Daily <b>battery check</b> suggests who to reach out to\n\n"
                    "<i>No notifications to them. No guilt. Just awareness.</i>"
                )
            
            elif data == 'privacy':
                await send_telegram_message(
                    chat_id,
                    "🔒 <b>Privacy:</b>\n\n"
                    "• We only store names you enter\n"
                    "• Connected friends see they're in your orbit (nothing more)\n"
                    "• No message content is stored\n"
                    "• You can delete all data anytime"
                )
            
            # Answer callback to remove loading state
            async with httpx.AsyncClient() as http_client:
                await http_client.post(
                    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery",
                    json={"callback_query_id": callback_id}
                )
        
        return {"status": "ok"}
    
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return {"status": "error", "message": str(e)}

# ---------- TELEGRAM AUTH ----------

class AuthRequest(BaseModel):
    init_data: str = ""
    telegram_id: str = ""
    display_name: str = "User"

@api_router.post("/auth/telegram", response_model=Dict)
async def auth_telegram(auth_data: AuthRequest):
    """Authenticate user via Telegram Web App or create demo user"""
    init_data = auth_data.init_data
    telegram_id = auth_data.telegram_id
    display_name = auth_data.display_name
    
    # For demo/testing without Telegram
    if telegram_id and not init_data:
        user = await db.users.find_one({"telegram_id": telegram_id}, {"_id": 0})
        if user:
            return {"user": user, "is_new": False}
        
        # Create new user
        new_user = User(telegram_id=telegram_id, display_name=display_name)
        doc = new_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc.copy())
        doc.pop('_id', None)  # Remove _id if added by insert
        return {"user": doc, "is_new": True}
    
    # Validate Telegram init data
    if init_data:
        user_data = validate_telegram_init_data(init_data)
        if user_data:
            tg_id = str(user_data.get('id', ''))
            name = user_data.get('first_name', '') + ' ' + user_data.get('last_name', '')
            name = name.strip() or 'User'
            
            user = await db.users.find_one({"telegram_id": tg_id}, {"_id": 0})
            if user:
                return {"user": user, "is_new": False}
            
            new_user = User(telegram_id=tg_id, display_name=name)
            doc = new_user.model_dump()
            doc['created_at'] = doc['created_at'].isoformat()
            await db.users.insert_one(doc.copy())
            return {"user": doc, "is_new": True}
    
    raise HTTPException(status_code=401, detail="Invalid authentication")

# ============== STATS ROUTE ==============

@api_router.get("/stats/{user_id}", response_model=Dict)
async def get_user_stats(user_id: str):
    """Get user's orbit statistics"""
    people = await db.people.find({"user_id": user_id, "archived": False}, {"_id": 0}).to_list(1000)
    
    total = len(people)
    inner = sum(1 for p in people if get_orbit_zone(p.get('gravity_score', 0)) == 'inner')
    goldilocks = sum(1 for p in people if get_orbit_zone(p.get('gravity_score', 0)) == 'goldilocks')
    outer = sum(1 for p in people if get_orbit_zone(p.get('gravity_score', 0)) == 'outer')
    
    by_type = {}
    for p in people:
        t = p.get('relationship_type', 'friend')
        by_type[t] = by_type.get(t, 0) + 1
    
    drifting = [p for p in people if p.get('gravity_score', 100) < 40]
    
    return {
        "total_people": total,
        "inner_circle": inner,
        "goldilocks_zone": goldilocks,
        "outer_rim": outer,
        "by_type": by_type,
        "drifting_count": len(drifting),
        "drifting_names": [p['name'] for p in drifting[:5]]
    }

# ============== DELETE ALL USER DATA ==============

@api_router.delete("/users/{user_id}/data", response_model=Dict)
async def delete_all_user_data(user_id: str):
    """Delete all data for a user and reset to fresh start"""
    # Verify user exists
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Delete all people
    people_result = await db.people.delete_many({"user_id": user_id})
    
    # Delete all meteors
    meteors_result = await db.meteors.delete_many({"user_id": user_id})
    
    # Delete all battery logs
    battery_result = await db.battery_logs.delete_many({"user_id": user_id})
    
    # Delete all invites (both sent and received)
    invites_result = await db.invites.delete_many({"inviter_id": user_id})
    
    # Reset user to fresh state (not onboarded)
    await db.users.update_one(
        {"id": user_id},
        {"$set": {
            "onboarded": False,
            "last_battery": None,
            "last_battery_at": None,
            "inner_circle_size": 6,
            "drift_strictness": "normal"
        }}
    )
    
    logger.info(f"Deleted all data for user {user_id}: {people_result.deleted_count} people, {meteors_result.deleted_count} meteors, {battery_result.deleted_count} battery logs")
    
    return {
        "message": "All data deleted successfully",
        "deleted": {
            "people": people_result.deleted_count,
            "meteors": meteors_result.deleted_count,
            "battery_logs": battery_result.deleted_count,
            "invites": invites_result.deleted_count
        }
    }

# ============== EXPORT USER DATA ==============

@api_router.get("/users/{user_id}/export", response_model=Dict)
async def export_user_data(user_id: str):
    """Export all user data as JSON for backup"""
    # Verify user exists
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get all people (including archived)
    people = await db.people.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    
    # Get all meteors (including archived)
    meteors = await db.meteors.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    
    # Get battery logs
    battery_logs = await db.battery_logs.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    
    # Get invites
    invites = await db.invites.find({"inviter_id": user_id}, {"_id": 0}).to_list(1000)
    
    export_data = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "version": "1.0",
        "user": user,
        "people": people,
        "meteors": meteors,
        "battery_logs": battery_logs,
        "invites": invites,
        "stats": {
            "total_people": len(people),
            "active_people": len([p for p in people if not p.get('archived')]),
            "archived_people": len([p for p in people if p.get('archived')]),
            "total_meteors": len(meteors),
            "total_battery_logs": len(battery_logs)
        }
    }
    
    return export_data

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    """Start scheduler for cron jobs"""
    # Run gravity decay daily at midnight IST (6:30 PM UTC previous day)
    scheduler.add_job(run_gravity_decay, CronTrigger(hour=18, minute=30))
    scheduler.start()
    logger.info("Scheduler started - gravity decay job scheduled")

@app.on_event("shutdown")
async def shutdown():
    scheduler.shutdown()
    client.close()
