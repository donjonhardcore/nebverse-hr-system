#!/usr/bin/env python3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Company Management API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class CompanyCreate(BaseModel):
    company_name: str
    company_email: EmailStr
    company_phone: str
    company_website: str
    industry: str
    company_size: str
    subscription_plan: str = "basic"
    max_users: int = 10

class CompanyResponse(BaseModel):
    id: int
    tenant_id: int
    company_name: str
    company_email: str
    company_phone: str
    company_website: str
    industry: str
    company_size: str
    subscription_plan: str
    max_users: int
    is_active: bool
    created_at: str

# In-memory storage for companies
companies_db: Dict[int, Dict[str, Any]] = {}
next_tenant_id = 1

# Initialize with a default company
def initialize_default_company():
    global next_tenant_id
    default_company = {
        "id": 1,
        "tenant_id": next_tenant_id,
        "company_name": "NebVerse HR",
        "company_email": "admin@nebverse.com",
        "company_phone": "+1-555-0123",
        "company_website": "https://nebverse.com",
        "industry": "Technology",
        "company_size": "50-100 employees",
        "subscription_plan": "professional",
        "max_users": 100,
        "is_active": True,
        "created_at": datetime.now().isoformat()
    }
    companies_db[next_tenant_id] = default_company
    next_tenant_id += 1
    logger.info(f"Initialized default company: {default_company['company_name']}")

# Initialize default company
initialize_default_company()

# Health check endpoints
@app.get("/")
async def root():
    return {"message": "Company Management API is running!"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "company-management"}

# Company endpoints
@app.get("/companies", response_model=List[CompanyResponse])
async def list_companies():
    """List all companies"""
    companies = []
    for tenant_id, company in companies_db.items():
        companies.append(CompanyResponse(**company))
    return companies

@app.get("/companies/{tenant_id}", response_model=CompanyResponse)
async def get_company(tenant_id: int):
    """Get company by tenant ID"""
    if tenant_id not in companies_db:
        raise HTTPException(status_code=404, detail="Company not found")
    return CompanyResponse(**companies_db[tenant_id])

@app.post("/companies", response_model=CompanyResponse)
async def create_company(company_data: CompanyCreate):
    """Create a new company"""
    global next_tenant_id
    
    new_company = {
        "id": len(companies_db) + 1,
        "tenant_id": next_tenant_id,
        "company_name": company_data.company_name,
        "company_email": company_data.company_email,
        "company_phone": company_data.company_phone,
        "company_website": company_data.company_website,
        "industry": company_data.industry,
        "company_size": company_data.company_size,
        "subscription_plan": company_data.subscription_plan,
        "max_users": company_data.max_users,
        "is_active": True,
        "created_at": datetime.now().isoformat()
    }
    
    companies_db[next_tenant_id] = new_company
    logger.info(f"Created new company: {new_company['company_name']} with tenant_id: {next_tenant_id}")
    next_tenant_id += 1
    
    return CompanyResponse(**new_company)

@app.get("/companies/{tenant_id}/stats")
async def get_company_stats(tenant_id: int):
    """Get company statistics"""
    if tenant_id not in companies_db:
        raise HTTPException(status_code=404, detail="Company not found")
    
    company = companies_db[tenant_id]
    
    # Mock statistics
    stats = {
        "tenant_id": tenant_id,
        "company_name": company["company_name"],
        "total_users": 5,  # Mock data
        "total_roles": 3,  # Mock data
        "active_users": 5,
        "storage_used_gb": 2.5,
        "storage_limit_gb": 100,
        "user_limit": company["max_users"],
        "subscription_plan": company["subscription_plan"],
        "company_status": "Active" if company["is_active"] else "Inactive"
    }
    
    return stats

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005, reload=True)
