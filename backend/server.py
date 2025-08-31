from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import asyncio
import json
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import uuid
from datetime import datetime, timezone, timedelta
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                # Remove broken connections
                self.active_connections.remove(connection)

manager = ConnectionManager()

# Enums
class SentimentResult(str, Enum):
    POSITIVE = "Positive"
    NEGATIVE = "Negative"
    NEUTRAL = "Neutral"

# Database Models
class Country(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    country_name: str
    country_code: str  # ISO country code
    latitude: float
    longitude: float

class CountryCreate(BaseModel):
    country_name: str
    country_code: str
    latitude: float
    longitude: float

class Hashtag(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    hashtag: str
    country_id: str

class HashtagCreate(BaseModel):
    hashtag: str
    country_id: str

class Post(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hashtag_id: str
    country_id: str
    target_country_id: Optional[str] = None  # Hedef ülke
    username: str
    post_content: str
    user_image_url: Optional[str] = None
    post_url: Optional[str] = None

class PostCreate(BaseModel):
    hashtag_id: str
    country_id: str
    target_country_id: Optional[str] = None  # Hedef ülke
    username: str
    post_content: str
    user_image_url: Optional[str] = None
    post_url: Optional[str] = None

class FollowedUser(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str

class FollowedUserCreate(BaseModel):
    username: str

class KeywordToAnalyze(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    keyword: str

class KeywordToAnalyzeCreate(BaseModel):
    keyword: str

class SentimentAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    post_id: str
    result: SentimentResult
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SentimentAnalysisCreate(BaseModel):
    post_id: str
    result: SentimentResult

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"Message received: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Global Post & Sentiment Analysis Platform API"}

# Countries
@api_router.post("/countries", response_model=Country)
async def create_country(country_data: CountryCreate):
    country_dict = country_data.dict()
    country_obj = Country(**country_dict)
    await db.countries.insert_one(country_obj.dict())
    return country_obj

@api_router.get("/countries", response_model=List[Country])
async def get_countries():
    countries = await db.countries.find().to_list(length=None)
    return [Country(**country) for country in countries]

@api_router.get("/countries/{country_id}", response_model=Country)
async def get_country(country_id: str):
    country = await db.countries.find_one({"id": country_id})
    if country:
        return Country(**country)
    return JSONResponse(status_code=404, content={"message": "Country not found"})

# Hashtags
@api_router.post("/hashtags", response_model=Hashtag)
async def create_hashtag(hashtag_data: HashtagCreate):
    hashtag_dict = hashtag_data.dict()
    hashtag_obj = Hashtag(**hashtag_dict)
    await db.hashtags.insert_one(hashtag_obj.dict())
    return hashtag_obj

@api_router.get("/hashtags", response_model=List[Hashtag])
async def get_hashtags():
    hashtags = await db.hashtags.find().to_list(length=None)
    return [Hashtag(**hashtag) for hashtag in hashtags]

# Posts
@api_router.post("/posts", response_model=Post)
async def create_post(post_data: PostCreate):
    post_dict = post_data.dict()
    post_obj = Post(**post_dict)
    
    # Store in database
    await db.posts.insert_one(post_obj.dict())
    
    # Get country info for real-time broadcast
    country = await db.countries.find_one({"id": post_obj.country_id})
    hashtag = await db.hashtags.find_one({"id": post_obj.hashtag_id})
    
    # Get target country info if exists
    target_country = None
    if post_obj.target_country_id:
        target_country = await db.countries.find_one({"id": post_obj.target_country_id})
    
    # Broadcast to all connected clients
    broadcast_data = {
        "type": "new_post",
        "post": post_obj.dict(),
        "country": country,
        "target_country": target_country,
        "hashtag": hashtag
    }
    await manager.broadcast(json.dumps(broadcast_data, default=str))
    
    return post_obj

@api_router.get("/posts", response_model=List[Post])
async def get_posts(limit: int = 100):
    posts = await db.posts.find().sort("date", -1).limit(limit).to_list(length=None)
    return [Post(**post) for post in posts]

@api_router.delete("/posts/{post_id}")
async def delete_post(post_id: str):
    result = await db.posts.delete_one({"id": post_id})
    if result.deleted_count:
        return {"message": "Post deleted successfully"}
    return JSONResponse(status_code=404, content={"message": "Post not found"})

# Followed Users
@api_router.post("/followed-users", response_model=FollowedUser)
async def create_followed_user(user_data: FollowedUserCreate):
    user_dict = user_data.dict()
    user_obj = FollowedUser(**user_dict)
    await db.followed_users.insert_one(user_obj.dict())
    return user_obj

@api_router.get("/followed-users", response_model=List[FollowedUser])
async def get_followed_users():
    users = await db.followed_users.find().to_list(length=None)
    return [FollowedUser(**user) for user in users]

# Keywords to Analyze
@api_router.post("/keywords", response_model=KeywordToAnalyze)
async def create_keyword(keyword_data: KeywordToAnalyzeCreate):
    keyword_dict = keyword_data.dict()
    keyword_obj = KeywordToAnalyze(**keyword_dict)
    await db.keywords_to_analyze.insert_one(keyword_obj.dict())
    return keyword_obj

@api_router.get("/keywords", response_model=List[KeywordToAnalyze])
async def get_keywords():
    keywords = await db.keywords_to_analyze.find().to_list(length=None)
    return [KeywordToAnalyze(**keyword) for keyword in keywords]

# Sentiment Analysis
@api_router.post("/sentiment-analysis", response_model=SentimentAnalysis)
async def create_sentiment_analysis(sentiment_data: SentimentAnalysisCreate):
    sentiment_dict = sentiment_data.dict()
    sentiment_obj = SentimentAnalysis(**sentiment_dict)
    await db.sentiment_analysis.insert_one(sentiment_obj.dict())
    return sentiment_obj

@api_router.get("/sentiment-analysis", response_model=List[SentimentAnalysis])
async def get_sentiment_analysis():
    analysis = await db.sentiment_analysis.find().to_list(length=None)
    return [SentimentAnalysis(**item) for item in analysis]

# Analytics endpoints
@api_router.get("/analytics/posts-by-country")
async def get_posts_by_country():
    pipeline = [
        {
            "$group": {
                "_id": "$country_id",
                "count": {"$sum": 1}
            }
        },
        {
            "$lookup": {
                "from": "countries",
                "localField": "_id",
                "foreignField": "id",
                "as": "country"
            }
        }
    ]
    result = await db.posts.aggregate(pipeline).to_list(length=None)
    return result

@api_router.get("/analytics/sentiment-summary")
async def get_sentiment_summary():
    pipeline = [
        {
            "$group": {
                "_id": "$result",
                "count": {"$sum": 1}
            }
        }
    ]
    result = await db.sentiment_analysis.aggregate(pipeline).to_list(length=None)
    return result

# Cleanup old posts (older than 5 days)
@api_router.delete("/posts/cleanup")
async def cleanup_old_posts():
    five_days_ago = datetime.now(timezone.utc) - timedelta(days=5)
    result = await db.posts.delete_many({"date": {"$lt": five_days_ago}})
    return {"message": f"Deleted {result.deleted_count} old posts"}

# Initialize sample countries if none exist
@api_router.post("/initialize-data")
async def initialize_sample_data():
    # Check if countries already exist
    country_count = await db.countries.count_documents({})
    if country_count > 0:
        return {"message": "Data already initialized"}
    
    # Sample countries with coordinates
    sample_countries = [
        {"country_name": "United States", "country_code": "US", "latitude": 39.8283, "longitude": -98.5795},
        {"country_name": "United Kingdom", "country_code": "GB", "latitude": 55.3781, "longitude": -3.4360},
        {"country_name": "Germany", "country_code": "DE", "latitude": 51.1657, "longitude": 10.4515},
        {"country_name": "France", "country_code": "FR", "latitude": 46.2276, "longitude": 2.2137},
        {"country_name": "Japan", "country_code": "JP", "latitude": 36.2048, "longitude": 138.2529},
        {"country_name": "Turkey", "country_code": "TR", "latitude": 38.9637, "longitude": 35.2433},
        {"country_name": "Brazil", "country_code": "BR", "latitude": -14.2350, "longitude": -51.9253},
        {"country_name": "India", "country_code": "IN", "latitude": 20.5937, "longitude": 78.9629},
        {"country_name": "Australia", "country_code": "AU", "latitude": -25.2744, "longitude": 133.7751},
        {"country_name": "Canada", "country_code": "CA", "latitude": 56.1304, "longitude": -106.3468}
    ]
    
    # Insert countries
    for country_data in sample_countries:
        country_obj = Country(**country_data)
        await db.countries.insert_one(country_obj.dict())
    
    # Sample hashtags
    hashtags = ["#technology", "#news", "#sports", "#entertainment", "#politics", 
                "#business", "#health", "#education", "#travel", "#food"]
    
    countries = await db.countries.find().to_list(length=None)
    
    for hashtag_text in hashtags:
        for country in countries[:3]:  # Add to first 3 countries
            hashtag_obj = Hashtag(hashtag=hashtag_text, country_id=country["id"])
            await db.hashtags.insert_one(hashtag_obj.dict())
    
    # Sample keywords
    keywords = ["innovation", "breakthrough", "success", "challenge", "opportunity", 
                "growth", "development", "change", "future", "progress"]
    
    for keyword_text in keywords:
        keyword_obj = KeywordToAnalyze(keyword=keyword_text)
        await db.keywords_to_analyze.insert_one(keyword_obj.dict())
    
    return {"message": "Sample data initialized successfully"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()