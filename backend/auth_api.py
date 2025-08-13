from fastapi import FastAPI, HTTPException, Depends, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_
import jwt
import bcrypt
import secrets
import qrcode
import io
import base64
from datetime import datetime, timedelta
import os
from .rbac_models import SessionLocal, User, Role, Permission
from .rbac_service import RBACService
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Nebverse HR Authentication API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7
MFA_TOKEN_EXPIRE_MINUTES = 5

# Security scheme
security = HTTPBearer()

# Pydantic models
class UserLogin(BaseModel):
    email: EmailStr
    password: str
    tenant_id: int = 1

class UserRegister(BaseModel):
    tenant_id: int = 1
    username: str
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    role_id: Optional[int] = None

class MFAVerify(BaseModel):
    token: str
    mfa_code: str

class RefreshToken(BaseModel):
    refresh_token: str

class PasswordReset(BaseModel):
    email: EmailStr
    tenant_id: int = 1

class PasswordChange(BaseModel):
    current_password: str
    new_password: str

class MFASetup(BaseModel):
    enable: bool

class CompanyProfile(BaseModel):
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

class SubscriptionPlan(BaseModel):
    plan_name: str
    plan_type: str
    monthly_price: float
    yearly_price: float
    features: list
    user_limit: int
    storage_limit_gb: int
    auto_renew: bool

class TenantSettings(BaseModel):
    timezone: str
    date_format: str
    currency: str
    language: str
    business_hours: dict
    security_settings: dict
    notification_settings: dict

# Session storage (use Redis in production)
active_sessions: Dict[str, Dict[str, Any]] = {}
mfa_tokens: Dict[str, Dict[str, Any]] = {}

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# JWT token functions
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def create_mfa_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=MFA_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "mfa"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str, token_type: str = "access"):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if payload.get("type") != token_type:
            raise HTTPException(status_code=401, detail="Invalid token type")
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    token = credentials.credentials
    payload = verify_token(token, "access")
    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")
    
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = db.query(User).filter(
        and_(User.id == user_id, User.tenant_id == tenant_id, User.is_active == True)
    ).first()
    
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

# MFA functions
def generate_mfa_secret():
    """Generate a random MFA secret"""
    return secrets.token_hex(16)

def generate_mfa_qr_code(secret: str, email: str):
    """Generate QR code for MFA setup"""
    totp_uri = f"otpauth://totp/NebverseHR:{email}?secret={secret}&issuer=NebverseHR"
    
    # Create QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(totp_uri)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    img_str = base64.b64encode(buffer.getvalue()).decode()
    
    return f"data:image/png;base64,{img_str}"

def verify_mfa_code(secret: str, code: str):
    """Verify MFA code (simplified - use pyotp in production)"""
    # This is a simplified verification - in production use pyotp library
    # For now, we'll accept any 6-digit code for testing
    return len(code) == 6 and code.isdigit()

# Authentication endpoints
@app.post("/auth/login")
async def login(user_credentials: UserLogin, db: Session = Depends(get_db)):
    """User login with email and password"""
    try:
        # Find user by email and tenant
        user = db.query(User).filter(
            and_(User.email == user_credentials.email, User.tenant_id == user_credentials.tenant_id)
        ).first()
        
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Verify password
        if not bcrypt.checkpw(user_credentials.password.encode('utf-8'), user.password_hash.encode('utf-8')):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Check if MFA is enabled
        if user.mfa_secret:
            # Generate MFA token
            mfa_token = create_mfa_token({"sub": str(user.id), "tenant_id": user.tenant_id})
            mfa_tokens[mfa_token] = {
                "user_id": user.id,
                "tenant_id": user.tenant_id,
                "expires": datetime.utcnow() + timedelta(minutes=MFA_TOKEN_EXPIRE_MINUTES)
            }
            
            return {
                "message": "MFA required",
                "mfa_token": mfa_token,
                "mfa_required": True
            }
        
        # Generate tokens
        access_token = create_access_token({"sub": str(user.id), "tenant_id": user.tenant_id})
        refresh_token = create_refresh_token({"sub": str(user.id), "tenant_id": user.tenant_id})
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create session
        session_id = secrets.token_hex(32)
        active_sessions[session_id] = {
            "user_id": user.id,
            "tenant_id": user.tenant_id,
            "created_at": datetime.utcnow(),
            "last_activity": datetime.utcnow()
        }
        
        # Get user roles and permissions
        rbac_service = RBACService(db)
        user_permissions = rbac_service.get_user_permissions(user.id, user.tenant_id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "session_id": session_id,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_superuser": user.is_superuser,
                "tenant_id": user.tenant_id,
                "permissions": list(user_permissions)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/mfa-verify")
async def verify_mfa(mfa_data: MFAVerify, db: Session = Depends(get_db)):
    """Verify MFA code and complete login"""
    try:
        # Verify MFA token
        payload = verify_token(mfa_data.token, "mfa")
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        
        # Check if MFA token is still valid
        if mfa_data.token not in mfa_tokens:
            raise HTTPException(status_code=401, detail="Invalid MFA token")
        
        mfa_session = mfa_tokens[mfa_data.token]
        if mfa_session["expires"] < datetime.utcnow():
            del mfa_tokens[mfa_data.token]
            raise HTTPException(status_code=401, detail="MFA token expired")
        
        # Get user
        user = db.query(User).filter(
            and_(User.id == user_id, User.tenant_id == tenant_id)
        ).first()
        
        if not user or not user.mfa_secret:
            raise HTTPException(status_code=401, detail="User not found or MFA not enabled")
        
        # Verify MFA code
        if not verify_mfa_code(user.mfa_secret, mfa_data.code):
            raise HTTPException(status_code=401, detail="Invalid MFA code")
        
        # Clean up MFA token
        del mfa_tokens[mfa_data.token]
        
        # Generate access and refresh tokens
        access_token = create_access_token({"sub": str(user.id), "tenant_id": user.tenant_id})
        refresh_token = create_refresh_token({"sub": str(user.id), "tenant_id": user.tenant_id})
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.commit()
        
        # Create session
        session_id = secrets.token_hex(32)
        active_sessions[session_id] = {
            "user_id": user.id,
            "tenant_id": user.tenant_id,
            "created_at": datetime.utcnow(),
            "last_activity": datetime.utcnow()
        }
        
        # Get user permissions
        rbac_service = RBACService(db)
        user_permissions = rbac_service.get_user_permissions(user.id, user.tenant_id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "session_id": session_id,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "is_superuser": user.is_superuser,
                "tenant_id": user.tenant_id,
                "permissions": list(user_permissions)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"MFA verification error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/register")
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """User registration"""
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(
            and_(User.email == user_data.email, User.tenant_id == user_data.tenant_id)
        ).first()
        
        if existing_user:
            raise HTTPException(status_code=400, detail="User already exists")
        
        # Hash password
        password_hash = bcrypt.hashpw(user_data.password.encode('utf-8'), bcrypt.gensalt())
        
        # Create user
        user = User(
            tenant_id=user_data.tenant_id,
            username=user_data.username,
            email=user_data.email,
            password_hash=password_hash.decode('utf-8'),
            first_name=user_data.first_name,
            last_name=user_data.last_name
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # Assign default role if specified
        if user_data.role_id:
            # Add role assignment logic here
            pass
        
        return {"message": "User registered successfully", "user_id": user.id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/refresh")
async def refresh_token(refresh_data: RefreshToken):
    """Refresh access token"""
    try:
        payload = verify_token(refresh_data.refresh_token, "refresh")
        user_id = payload.get("sub")
        tenant_id = payload.get("tenant_id")
        
        # Generate new access token
        access_token = create_access_token({"sub": user_id, "tenant_id": tenant_id})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/logout")
async def logout(request: Request, current_user: User = Depends(get_current_user)):
    """User logout and session cleanup"""
    try:
        # Get session ID from request headers
        session_id = request.headers.get("X-Session-ID")
        if session_id and session_id in active_sessions:
            del active_sessions[session_id]
        
        return {"message": "Logged out successfully"}
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/mfa-setup")
async def setup_mfa(mfa_data: MFASetup, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Setup or disable MFA for user"""
    try:
        if mfa_data.enable:
            # Generate new MFA secret
            mfa_secret = generate_mfa_secret()
            qr_code = generate_mfa_qr_code(mfa_secret, current_user.email)
            
            # Store MFA secret (in production, encrypt this)
            current_user.mfa_secret = mfa_secret
            db.commit()
            
            return {
                "message": "MFA enabled",
                "qr_code": qr_code,
                "secret": mfa_secret  # Remove this in production
            }
        else:
            # Disable MFA
            current_user.mfa_secret = None
            db.commit()
            
            return {"message": "MFA disabled"}
            
    except Exception as e:
        logger.error(f"MFA setup error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/auth/profile")
async def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user profile"""
    try:
        # Get user roles and permissions
        rbac_service = RBACService(db)
        user_permissions = rbac_service.get_user_permissions(current_user.id, current_user.tenant_id)
        user_roles = rbac_service.get_user_roles(current_user.id, current_user.tenant_id)
        
        return {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "first_name": current_user.first_name,
            "last_name": current_user.last_name,
            "is_superuser": current_user.is_superuser,
            "mfa_enabled": bool(current_user.mfa_secret),
            "last_login": current_user.last_login.isoformat() if current_user.last_login else None,
            "permissions": list(user_permissions),
            "roles": [{"id": role.id, "name": role.name, "description": role.description} for role in user_roles]
        }
        
    except Exception as e:
        logger.error(f"Profile fetch error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/auth/change-password")
async def change_password(password_data: PasswordChange, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Change user password"""
    try:
        # Verify current password
        if not bcrypt.checkpw(password_data.current_password.encode('utf-8'), current_user.password_hash.encode('utf-8')):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        # Hash new password
        new_password_hash = bcrypt.hashpw(password_data.new_password.encode('utf-8'), bcrypt.gensalt())
        current_user.password_hash = new_password_hash.decode('utf-8')
        
        db.commit()
        
        return {"message": "Password changed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Password change error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/auth/sessions")
async def get_active_sessions(current_user: User = Depends(get_current_user)):
    """Get active sessions for current user"""
    try:
        user_sessions = []
        for session_id, session_data in active_sessions.items():
            if session_data["user_id"] == current_user.id:
                user_sessions.append({
                    "session_id": session_id,
                    "created_at": session_data["created_at"].isoformat(),
                    "last_activity": session_data["last_activity"].isoformat()
                })
        
        return {"sessions": user_sessions}
        
    except Exception as e:
        logger.error(f"Session fetch error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.delete("/auth/sessions/{session_id}")
async def revoke_session(session_id: str, current_user: User = Depends(get_current_user)):
    """Revoke a specific session"""
    try:
        if session_id in active_sessions:
            session_data = active_sessions[session_id]
            if session_data["user_id"] == current_user.id:
                del active_sessions[session_id]
                return {"message": "Session revoked successfully"}
            else:
                raise HTTPException(status_code=403, detail="Cannot revoke other user's session")
        else:
            raise HTTPException(status_code=404, detail="Session not found")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Session revocation error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Company Management Endpoints
@app.get("/auth/company/profile")
async def get_company_profile(tenant_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get company profile for a specific tenant"""
    try:
        # Mock company profile data - in production, this would come from a company table
        company_profile = {
            "id": 1,
            "tenant_id": tenant_id,
            "company_name": f"Company {tenant_id}",
            "company_email": f"admin@company{tenant_id}.com",
            "company_phone": "+1-555-0123",
            "company_website": f"https://company{tenant_id}.com",
            "company_address": f"123 Business St, Suite {tenant_id}",
            "company_city": "Business City",
            "company_state": "BC",
            "company_country": "Business Country",
            "company_postal_code": "12345",
            "company_logo": "",
            "industry": "Technology",
            "company_size": "50-100 employees",
            "founded_year": 2020,
            "tax_id": f"TAX{tenant_id:04d}",
            "registration_number": f"REG{tenant_id:04d}",
            "is_active": True,
            "created_at": "2024-01-01T00:00:00Z",
            "updated_at": "2024-01-01T00:00:00Z"
        }
        
        return company_profile
        
    except Exception as e:
        logger.error(f"Company profile fetch error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/auth/company/subscription")
async def get_company_subscription(tenant_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get subscription plan for a specific tenant"""
    try:
        # Mock subscription data - in production, this would come from a subscription table
        subscription_plan = {
            "id": 1,
            "tenant_id": tenant_id,
            "plan_name": "Professional Plan",
            "plan_type": "professional",
            "monthly_price": 99.99,
            "yearly_price": 999.99,
            "features": [
                "Unlimited Users",
                "Advanced Analytics",
                "Priority Support",
                "Custom Integrations",
                "Advanced Security"
            ],
            "user_limit": 100,
            "storage_limit_gb": 1000,
            "is_active": True,
            "start_date": "2024-01-01T00:00:00Z",
            "end_date": "2024-12-31T23:59:59Z",
            "auto_renew": True
        }
        
        return subscription_plan
        
    except Exception as e:
        logger.error(f"Subscription fetch error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/auth/company/settings")
async def get_company_settings(tenant_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get tenant settings for a specific company"""
    try:
        # Mock tenant settings - in production, this would come from a settings table
        tenant_settings = {
            "id": 1,
            "tenant_id": tenant_id,
            "timezone": "UTC",
            "date_format": "MM/DD/YYYY",
            "currency": "USD",
            "language": "en",
            "business_hours": {
                "monday": {"start": "09:00", "end": "17:00", "closed": False},
                "tuesday": {"start": "09:00", "end": "17:00", "closed": False},
                "wednesday": {"start": "09:00", "end": "17:00", "closed": False},
                "thursday": {"start": "09:00", "end": "17:00", "closed": False},
                "friday": {"start": "09:00", "end": "17:00", "closed": False},
                "saturday": {"start": "10:00", "end": "15:00", "closed": False},
                "sunday": {"start": "00:00", "end": "00:00", "closed": True}
            },
            "security_settings": {
                "password_min_length": 8,
                "require_special_chars": True,
                "require_numbers": True,
                "require_uppercase": True,
                "session_timeout_minutes": 30,
                "mfa_required": True,
                "ip_whitelist": []
            },
            "notification_settings": {
                "email_notifications": True,
                "sms_notifications": False,
                "push_notifications": True,
                "notification_frequency": "immediate"
            }
        }
        
        return tenant_settings
        
    except Exception as e:
        logger.error(f"Tenant settings fetch error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
