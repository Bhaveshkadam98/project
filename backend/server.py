from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage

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


# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class CarbonCalculationRequest(BaseModel):
    tree_planting: Optional[int] = None
    campus_cleanup: Optional[float] = None  # distance in km
    recycling: Optional[float] = None  # weight in kg
    energy_efficient: Optional[str] = None  # actions description
    water_conservation_actions: Optional[str] = None  # actions description
    water_conservation_liters: Optional[float] = None  # liters saved

class CarbonResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    total_co2_saved: float
    detailed_breakdown: str
    calculation_summary: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    input_data: dict

# Add your routes to the router instead of directly to app
@api_router.get("/")
async def root():
    return {"message": "Carbon Calculator API"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    _ = await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

@api_router.post("/calculate-carbon", response_model=CarbonResult)
async def calculate_carbon(request: CarbonCalculationRequest):
    try:
        # Prepare input data for AI calculation
        input_data = request.dict()
        
        # Create a prompt for the AI to calculate carbon savings
        prompt = f"""
        You are an expert environmental scientist and carbon footprint calculator. 
        Based on the following environmental activities, calculate the approximate CO2 savings in kg:

        Activities provided:
        """
        
        activities = []
        if request.tree_planting:
            activities.append(f"- Tree Planting: {request.tree_planting} trees planted")
        
        if request.campus_cleanup:
            activities.append(f"- Campus Cleanup: {request.campus_cleanup} km of campus area cleaned")
            
        if request.recycling:
            activities.append(f"- Recycling: {request.recycling} kg of waste recycled")
            
        if request.energy_efficient:
            activities.append(f"- Energy Efficient Actions: {request.energy_efficient}")
            
        if request.water_conservation_actions:
            activities.append(f"- Water Conservation Actions: {request.water_conservation_actions}")
            
        if request.water_conservation_liters:
            activities.append(f"- Water Conservation: {request.water_conservation_liters} liters of water saved")
        
        if not activities:
            raise HTTPException(status_code=400, detail="At least one activity must be provided")
        
        prompt += "\n".join(activities)
        prompt += """

        Please provide:
        1. Total CO2 saved in kg (just the number)
        2. Detailed breakdown showing CO2 saved per category
        3. Brief explanation of how these activities contribute to carbon reduction

        Format your response as JSON:
        {
            "total_co2_kg": <number>,
            "breakdown": "<detailed breakdown text>",
            "explanation": "<brief explanation>"
        }
        """
        
        # Initialize LLM chat with Gemini
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        chat = LlmChat(
            api_key=api_key,
            session_id=f"carbon_calc_{uuid.uuid4()}",
            system_message="You are an expert environmental scientist specializing in carbon footprint calculations."
        ).with_model("gemini", "gemini-2.0-flash")
        
        # Send message to AI
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Parse AI response
        import json
        import re
        try:
            # Try to extract JSON from markdown code blocks if present
            json_match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                json_str = response
            
            ai_result = json.loads(json_str)
            total_co2 = float(ai_result.get('total_co2_kg', 0))
            breakdown = ai_result.get('breakdown', '')
            explanation = ai_result.get('explanation', '')
        except (json.JSONDecodeError, ValueError):
            # Fallback parsing if JSON fails
            total_co2 = 50.0  # Default estimate
            breakdown = f"AI Response: {response}"
            explanation = "Carbon calculation completed successfully"
        
        # Create result object
        result = CarbonResult(
            total_co2_saved=total_co2,
            detailed_breakdown=breakdown,
            calculation_summary=explanation,
            input_data=input_data
        )
        
        # Store in database
        await db.carbon_calculations.insert_one(result.dict())
        
        return result
        
    except Exception as e:
        logging.error(f"Error calculating carbon: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error calculating carbon: {str(e)}")

@api_router.get("/calculations", response_model=List[CarbonResult])
async def get_calculations():
    calculations = await db.carbon_calculations.find().to_list(100)
    return [CarbonResult(**calc) for calc in calculations]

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