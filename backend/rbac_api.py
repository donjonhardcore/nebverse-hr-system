from fastapi import FastAPI, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy.orm import Session
from .rbac_models import SessionLocal, User, Role, Permission
from .rbac_service import RBACService
import logging

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="RBAC Management API")

# CORS middleware
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Pydantic models
class PermissionCreate(BaseModel):
    name: str
    description: Optional[str] = None
    resource: str
    action: str

class PermissionResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    description: Optional[str] = None
    resource: str
    action: str
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True

class RoleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    permission_ids: List[int] = []

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permission_ids: Optional[List[int]] = None
    is_active: Optional[bool] = None

class RoleResponse(BaseModel):
    id: int
    tenant_id: int
    name: str
    description: Optional[str] = None
    is_system_role: bool
    is_active: bool
    created_at: str
    updated_at: Optional[str] = None
    permissions: List[PermissionResponse] = []

    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    first_name: str
    last_name: str
    role_ids: List[int] = []

class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    is_active: Optional[bool] = None
    role_ids: Optional[List[int]] = None

class UserResponse(BaseModel):
    id: int
    tenant_id: int
    username: str
    email: str
    first_name: str
    last_name: str
    is_active: bool
    is_superuser: bool
    last_login: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None
    roles: List[RoleResponse] = []

    class Config:
        from_attributes = True

# Permission Management Endpoints
@app.post("/permission/", response_model=PermissionResponse)
async def create_permission(
    permission: PermissionCreate,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Create a new permission"""
    try:
        # Check if permission already exists
        existing = db.query(Permission).filter(
            Permission.name == permission.name,
            Permission.tenant_id == tenant_id
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Permission already exists")
        
        db_permission = Permission(
            tenant_id=tenant_id,
            name=permission.name,
            description=permission.description,
            resource=permission.resource,
            action=permission.action
        )
        
        db.add(db_permission)
        db.commit()
        db.refresh(db_permission)
        
        logger.info(f"Permission created: {db_permission.name} for tenant {tenant_id}")
        return db_permission.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating permission: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/permission/", response_model=List[PermissionResponse])
async def get_permissions(
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Get all permissions for a tenant"""
    try:
        permissions = db.query(Permission).filter(
            Permission.tenant_id == tenant_id,
            Permission.is_active == True
        ).all()
        return [p.to_dict() for p in permissions]
    except Exception as e:
        logger.error(f"Error fetching permissions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Role Management Endpoints
@app.post("/role/", response_model=RoleResponse)
async def create_role(
    role: RoleCreate,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Create a new role"""
    try:
        # Check if role already exists
        existing = db.query(Role).filter(
            Role.name == role.name,
            Role.tenant_id == tenant_id
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Role already exists")
        
        # Get permissions
        permissions = db.query(Permission).filter(
            Permission.id.in_(role.permission_ids),
            Permission.tenant_id == tenant_id
        ).all()
        
        db_role = Role(
            tenant_id=tenant_id,
            name=role.name,
            description=role.description,
            permissions=permissions
        )
        
        db.add(db_role)
        db.commit()
        db.refresh(db_role)
        
        logger.info(f"Role created: {db_role.name} for tenant {tenant_id}")
        return db_role.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/role/", response_model=List[RoleResponse])
async def get_roles(
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Get all roles for a tenant"""
    try:
        roles = db.query(Role).filter(
            Role.tenant_id == tenant_id,
            Role.is_active == True
        ).all()
        return [r.to_dict() for r in roles]
    except Exception as e:
        logger.error(f"Error fetching roles: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/role/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: int,
    role_update: RoleUpdate,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Update a role"""
    try:
        db_role = db.query(Role).filter(
            Role.id == role_id,
            Role.tenant_id == tenant_id
        ).first()
        
        if not db_role:
            raise HTTPException(status_code=404, detail="Role not found")
        
        if db_role.is_system_role:
            raise HTTPException(status_code=400, detail="Cannot modify system roles")
        
        # Update fields
        if role_update.name is not None:
            db_role.name = role_update.name
        if role_update.description is not None:
            db_role.description = role_update.description
        if role_update.is_active is not None:
            db_role.is_active = role_update.is_active
        
        # Update permissions if provided
        if role_update.permission_ids is not None:
            permissions = db.query(Permission).filter(
                Permission.id.in_(role_update.permission_ids),
                Permission.tenant_id == tenant_id
            ).all()
            db_role.permissions = permissions
        
        db.commit()
        db.refresh(db_role)
        
        logger.info(f"Role updated: {db_role.name} for tenant {tenant_id}")
        return db_role.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating role: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# User Management Endpoints
@app.post("/user/", response_model=UserResponse)
async def create_user(
    user: UserCreate,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Create a new user"""
    try:
        # Check if username or email already exists in the same tenant
        existing_username = db.query(User).filter(
            User.username == user.username,
            User.tenant_id == tenant_id
        ).first()
        
        if existing_username:
            raise HTTPException(status_code=400, detail="Username already exists in this tenant")
        
        existing_email = db.query(User).filter(
            User.email == user.email,
            User.tenant_id == tenant_id
        ).first()
        
        if existing_email:
            raise HTTPException(status_code=400, detail="Email already exists in this tenant")
        
        # Hash password (in production, use proper hashing)
        password_hash = f"hashed_{user.password}"  # Placeholder
        
        # Get roles
        roles = db.query(Role).filter(
            Role.id.in_(user.role_ids),
            Role.tenant_id == tenant_id
        ).all()
        
        db_user = User(
            tenant_id=tenant_id,
            username=user.username,
            email=user.email,
            password_hash=password_hash,
            first_name=user.first_name,
            last_name=user.last_name,
            roles=roles
        )
        
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        logger.info(f"User created: {db_user.username} for tenant {tenant_id}")
        return db_user.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/user/", response_model=List[UserResponse])
async def get_users(
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Get all users for a tenant"""
    try:
        users = db.query(User).filter(
            User.tenant_id == tenant_id,
            User.is_active == True
        ).all()
        return [u.to_dict() for u in users]
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/user/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Update a user"""
    try:
        db_user = db.query(User).filter(
            User.id == user_id,
            User.tenant_id == tenant_id
        ).first()
        
        if not db_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Update fields
        if user_update.first_name is not None:
            db_user.first_name = user_update.first_name
        if user_update.last_name is not None:
            db_user.last_name = user_update.last_name
        if user_update.email is not None:
            db_user.email = user_update.email
        if user_update.is_active is not None:
            db_user.is_active = user_update.is_active
        
        # Update roles if provided
        if user_update.role_ids is not None:
            roles = db.query(Role).filter(
                Role.id.in_(user_update.role_ids),
                Role.tenant_id == tenant_id
            ).all()
            db_user.roles = roles
        
        db.commit()
        db.refresh(db_user)
        
        logger.info(f"User updated: {db_user.username} for tenant {tenant_id}")
        return db_user.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Permission Check Endpoints
@app.get("/user/{user_id}/permissions")
async def get_user_permissions(
    user_id: int,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Get all permissions for a specific user"""
    try:
        rbac_service = RBACService(db)
        permissions = rbac_service.get_user_permissions(user_id, tenant_id)
        return {"user_id": user_id, "tenant_id": tenant_id, "permissions": list(permissions)}
    except Exception as e:
        logger.error(f"Error getting user permissions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/check-permission")
async def check_permission(
    user_id: int,
    resource: str,
    action: str,
    tenant_id: int = Query(1, description="Tenant ID"),
    db: Session = Depends(get_db)
):
    """Check if a user has a specific permission"""
    try:
        rbac_service = RBACService(db)
        has_permission = rbac_service.check_permission(user_id, tenant_id, resource, action)
        return {
            "user_id": user_id,
            "tenant_id": tenant_id,
            "resource": resource,
            "action": action,
            "has_permission": has_permission
        }
    except Exception as e:
        logger.error(f"Error checking permission: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
