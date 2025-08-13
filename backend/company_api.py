#!/usr/bin/env python3
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime
import os
import sys

# Add the current directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from rbac_models import SessionLocal, User, Role, Permission
# Simplified import for now - we'll implement basic company management without complex auth dependencies
# from .auth_api import get_current_user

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

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic models
class CompanyCreate(BaseModel):
    company_name: str
    company_email: EmailStr
    company_phone: str
    company_website: str
    company_address: str
    company_city: str
    company_state: str
    company_country: str
    company_postal_code: str
    industry: str
    company_size: str
    founded_year: int
    tax_id: str
    registration_number: str
    subscription_plan: str = "basic"
    max_users: int = 10
    max_storage_gb: int = 100

class CompanyUpdate(BaseModel):
    company_name: Optional[str] = None
    company_email: Optional[EmailStr] = None
    company_phone: Optional[str] = None
    company_website: Optional[str] = None
    company_address: Optional[str] = None
    company_city: Optional[str] = None
    company_state: Optional[str] = None
    company_country: Optional[str] = None
    company_postal_code: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    founded_year: Optional[int] = None
    tax_id: Optional[str] = None
    registration_number: Optional[str] = None
    subscription_plan: Optional[str] = None
    max_users: Optional[int] = None
    max_storage_gb: Optional[int] = None

class CompanyResponse(BaseModel):
    id: int
    tenant_id: int
    company_name: str
    company_email: str
    company_phone: str
    company_website: str
    company_address: str
    company_city: str
    company_state: str
    company_country: str
    company_postal_code: str
    industry: str
    company_size: str
    founded_year: int
    tax_id: str
    registration_number: str
    subscription_plan: str
    max_users: int
    max_storage_gb: int
    is_active: bool
    created_at: str
    updated_at: str

# In-memory storage for companies (use database in production)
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
        "company_address": "123 Business St, Suite 100",
        "company_city": "Business City",
        "company_state": "BC",
        "company_country": "Business Country",
        "company_postal_code": "12345",
        "industry": "Technology",
        "company_size": "50-100 employees",
        "founded_year": 2020,
        "tax_id": "TAX0001",
        "registration_number": "REG0001",
        "subscription_plan": "professional",
        "max_users": 100,
        "max_storage_gb": 1000,
        "is_active": True,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    companies_db[next_tenant_id] = default_company
    next_tenant_id += 1
    logger.info(f"Initialized default company: {default_company['company_name']}")

# Initialize default company
initialize_default_company()

# Simple health check endpoint
@app.get("/")
async def root():
    return {"message": "Company Management API is running!"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "company-management"}

@app.get("/companies", response_model=List[CompanyResponse])
async def list_companies(
    db: Session = Depends(get_db)
):
    """List all companies"""
    companies = []
    for tenant_id, company in companies_db.items():
        companies.append(CompanyResponse(**company))
    
    return companies

@app.get("/companies/{tenant_id}", response_model=CompanyResponse)
async def get_company(
    tenant_id: int,
    db: Session = Depends(get_db)
):
    """Get company by tenant ID"""
    if tenant_id not in companies_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    return CompanyResponse(**companies_db[tenant_id])

@app.post("/companies", response_model=CompanyResponse)
async def create_company(
    company_data: CompanyCreate,
    db: Session = Depends(get_db)
):
    """Create a new company"""
    global next_tenant_id
    
    # Create new company
    new_company = {
        "id": len(companies_db) + 1,
        "tenant_id": next_tenant_id,
        **company_data.dict(),
        "is_active": True,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat()
    }
    
    companies_db[next_tenant_id] = new_company
    
    # Create default roles for the new company
    await create_default_roles_for_company(next_tenant_id, db)
    
    logger.info(f"Created new company: {new_company['company_name']} with tenant_id: {next_tenant_id}")
    next_tenant_id += 1
    
    return CompanyResponse(**new_company)

@app.put("/companies/{tenant_id}", response_model=CompanyResponse)
async def update_company(
    tenant_id: int,
    company_data: CompanyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update company information"""
    # Check if user has access to this company
    if current_user.tenant_id != tenant_id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this company"
        )
    
    if tenant_id not in companies_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    # Update company data
    company = companies_db[tenant_id]
    update_data = company_data.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        company[field] = value
    
    company["updated_at"] = datetime.now().isoformat()
    
    logger.info(f"Updated company: {company['company_name']}")
    return CompanyResponse(**company)

@app.delete("/companies/{tenant_id}")
async def delete_company(
    tenant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a company (admin only)"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only super users can delete companies"
        )
    
    if tenant_id not in companies_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    company_name = companies_db[tenant_id]["company_name"]
    del companies_db[tenant_id]
    
    logger.info(f"Deleted company: {company_name}")
    return {"message": f"Company {company_name} deleted successfully"}

async def create_default_roles_for_company(tenant_id: int, db: Session):
    """Create default roles for a new company"""
    try:
        # Create Company Admin role
        company_admin_role = Role(
            tenant_id=tenant_id,
            name="Company Admin",
            description="Company administrator with full access",
            is_system_role=True,
            is_active=True
        )
        db.add(company_admin_role)
        db.commit()
        db.refresh(company_admin_role)
        
        # Create HR Manager role
        hr_manager_role = Role(
            tenant_id=tenant_id,
            name="HR Manager",
            description="HR manager with employee management access",
            is_system_role=True,
            is_active=True
        )
        db.add(hr_manager_role)
        db.commit()
        db.refresh(hr_manager_role)
        
        # Create Employee role
        employee_role = Role(
            tenant_id=tenant_id,
            name="Employee",
            description="Basic employee role",
            is_system_role=True,
            is_active=True
        )
        db.add(employee_role)
        db.commit()
        db.refresh(employee_role)
        
        logger.info(f"Created default roles for company {tenant_id}")
        
    except Exception as e:
        logger.error(f"Error creating default roles for company {tenant_id}: {e}")
        db.rollback()

@app.get("/companies/{tenant_id}/stats")
async def get_company_stats(
    tenant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get company statistics"""
    # Check if user has access to this company
    if current_user.tenant_id != tenant_id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this company"
        )
    
    if tenant_id not in companies_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found"
        )
    
    # Get user count for this company
    user_count = db.query(User).filter(User.tenant_id == tenant_id).count()
    
    # Get role count for this company
    role_count = db.query(Role).filter(Role.tenant_id == tenant_id).count()
    
    # Mock data for demonstration
    stats = {
        "tenant_id": tenant_id,
        "company_name": companies_db[tenant_id]["company_name"],
        "total_users": user_count,
        "total_roles": role_count,
        "active_users": user_count,
        "storage_used_gb": 2.5,
        "storage_limit_gb": companies_db[tenant_id]["max_storage_gb"],
        "user_limit": companies_db[tenant_id]["max_users"],
        "subscription_plan": companies_db[tenant_id]["subscription_plan"],
        "company_status": "Active" if companies_db[tenant_id]["is_active"] else "Inactive"
    }
    
    return stats

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
