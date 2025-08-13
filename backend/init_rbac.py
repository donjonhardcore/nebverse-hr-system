import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.rbac_models import SessionLocal, User, Role, Permission
from backend.rbac_service import RBACService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_default_permissions(tenant_id: int, db):
    """Initialize default permissions for a tenant"""
    default_permissions = [
        # Employee permissions
        {"name": "employee.create", "description": "Create employees", "resource": "employee", "action": "create"},
        {"name": "employee.read", "description": "View employees", "resource": "employee", "action": "read"},
        {"name": "employee.update", "description": "Update employees", "resource": "employee", "action": "update"},
        {"name": "employee.delete", "description": "Delete employees", "resource": "employee", "action": "delete"},
        {"name": "employee.manage", "description": "Full employee management", "resource": "employee", "action": "manage"},
        
        # Designation permissions
        {"name": "designation.create", "description": "Create designations", "resource": "designation", "action": "create"},
        {"name": "designation.read", "description": "View designations", "resource": "designation", "action": "read"},
        {"name": "designation.update", "description": "Update designations", "resource": "designation", "action": "update"},
        {"name": "designation.delete", "description": "Delete designations", "resource": "designation", "action": "delete"},
        {"name": "designation.manage", "description": "Full designation management", "resource": "designation", "action": "manage"},
        
        # Department permissions
        {"name": "department.create", "description": "Create departments", "resource": "department", "action": "create"},
        {"name": "department.read", "description": "View departments", "resource": "department", "action": "read"},
        {"name": "department.update", "description": "Update departments", "resource": "department", "action": "update"},
        {"name": "department.delete", "description": "Delete departments", "resource": "department", "action": "delete"},
        {"name": "department.manage", "description": "Full department management", "resource": "department", "action": "manage"},
        
        # User management permissions
        {"name": "user.create", "description": "Create users", "resource": "user", "action": "create"},
        {"name": "user.read", "description": "View users", "resource": "user", "action": "read"},
        {"name": "user.update", "description": "Update users", "resource": "user", "action": "update"},
        {"name": "user.delete", "description": "Delete users", "resource": "user", "action": "delete"},
        {"name": "user.manage", "description": "Full user management", "resource": "user", "action": "manage"},
        
        # Role management permissions
        {"name": "role.create", "description": "Create roles", "resource": "role", "action": "create"},
        {"name": "role.read", "description": "View roles", "resource": "role", "action": "read"},
        {"name": "role.update", "description": "Update roles", "resource": "role", "action": "update"},
        {"name": "role.delete", "description": "Delete roles", "resource": "role", "action": "delete"},
        {"name": "role.manage", "description": "Full role management", "resource": "role", "action": "manage"},
        
        # Permission management
        {"name": "permission.create", "description": "Create permissions", "resource": "permission", "action": "create"},
        {"name": "permission.read", "description": "View permissions", "resource": "permission", "action": "read"},
        {"name": "permission.update", "description": "Update permissions", "resource": "permission", "action": "update"},
        {"name": "permission.delete", "description": "Delete permissions", "resource": "permission", "action": "delete"},
        {"name": "permission.manage", "description": "Full permission management", "resource": "permission", "action": "manage"},
    ]
    
    created_permissions = []
    for perm_data in default_permissions:
        # Check if permission already exists
        existing = db.query(Permission).filter(
            Permission.name == perm_data["name"],
            Permission.tenant_id == tenant_id
        ).first()
        
        if not existing:
            permission = Permission(
                tenant_id=tenant_id,
                name=perm_data["name"],
                description=perm_data["description"],
                resource=perm_data["resource"],
                action=perm_data["action"]
            )
            db.add(permission)
            created_permissions.append(permission)
    
    db.commit()
    logger.info(f"Created {len(created_permissions)} permissions for tenant {tenant_id}")
    return created_permissions

def init_default_roles(tenant_id: int, db):
    """Initialize default roles for a tenant"""
    # Get all permissions
    permissions = db.query(Permission).filter(Permission.tenant_id == tenant_id).all()
    
    # Create permission maps
    permission_map = {f"{p.resource}.{p.action}": p for p in permissions}
    
    default_roles = [
        {
            "name": "Super Admin",
            "description": "Full system access with all permissions",
            "is_system_role": True,
            "permissions": [p for p in permissions]  # All permissions
        },
        {
            "name": "HR Manager",
            "description": "Can manage employees, designations, and departments",
            "is_system_role": False,
            "permissions": [
                permission_map.get("employee.manage"),
                permission_map.get("designation.manage"),
                permission_map.get("department.manage"),
                permission_map.get("user.read"),
                permission_map.get("role.read")
            ]
        },
        {
            "name": "HR Staff",
            "description": "Can view and update employee information",
            "is_system_role": False,
            "permissions": [
                permission_map.get("employee.read"),
                permission_map.get("employee.update"),
                permission_map.get("designation.read"),
                permission_map.get("department.read")
            ]
        },
        {
            "name": "Employee",
            "description": "Basic access to view own information",
            "is_system_role": False,
            "permissions": [
                permission_map.get("employee.read")
            ]
        },
        {
            "name": "System Admin",
            "description": "Can manage users, roles, and permissions",
            "is_system_role": False,
            "permissions": [
                permission_map.get("user.manage"),
                permission_map.get("role.manage"),
                permission_map.get("permission.manage"),
                permission_map.get("employee.read"),
                permission_map.get("designation.read"),
                permission_map.get("department.read")
            ]
        }
    ]
    
    created_roles = []
    for role_data in default_roles:
        # Check if role already exists
        existing = db.query(Role).filter(
            Role.name == role_data["name"],
            Role.tenant_id == tenant_id
        ).first()
        
        if not existing:
            # Filter out None permissions
            valid_permissions = [p for p in role_data["permissions"] if p is not None]
            
            role = Role(
                tenant_id=tenant_id,
                name=role_data["name"],
                description=role_data["description"],
                is_system_role=role_data["is_system_role"],
                permissions=valid_permissions
            )
            db.add(role)
            created_roles.append(role)
    
    db.commit()
    logger.info(f"Created {len(created_roles)} roles for tenant {tenant_id}")
    return created_roles

def init_default_users(tenant_id: int, db):
    """Initialize default users for a tenant"""
    # Get Super Admin role
    super_admin_role = db.query(Role).filter(
        Role.name == "Super Admin",
        Role.tenant_id == tenant_id
    ).first()
    
    if not super_admin_role:
        logger.error("Super Admin role not found")
        return []
    
    # Create default super admin user
    existing_user = db.query(User).filter(
        User.username == "admin",
        User.tenant_id == tenant_id
    ).first()
    
    if not existing_user:
        admin_user = User(
            tenant_id=tenant_id,
            username="admin",
            email=f"admin@tenant{tenant_id}.com",
            password_hash="hashed_admin123",  # In production, use proper hashing
            first_name="System",
            last_name="Administrator",
            is_superuser=True,
            roles=[super_admin_role]
        )
        db.add(admin_user)
        db.commit()
        logger.info(f"Created admin user for tenant {tenant_id}")
        return [admin_user]
    else:
        logger.info(f"Admin user already exists for tenant {tenant_id}")
        return []

def initialize_tenant_rbac(tenant_id: int):
    """Initialize complete RBAC system for a tenant"""
    db = SessionLocal()
    try:
        logger.info(f"Initializing RBAC for tenant {tenant_id}")
        
        # Initialize permissions
        permissions = init_default_permissions(tenant_id, db)
        
        # Initialize roles
        roles = init_default_roles(tenant_id, db)
        
        # Initialize users
        users = init_default_users(tenant_id, db)
        
        logger.info(f"RBAC initialization completed for tenant {tenant_id}")
        logger.info(f"  - Permissions: {len(permissions)}")
        logger.info(f"  - Roles: {len(roles)}")
        logger.info(f"  - Users: {len(users)}")
        
        return True
        
    except Exception as e:
        logger.error(f"Error initializing RBAC for tenant {tenant_id}: {e}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    # Initialize RBAC for tenant 1
    initialize_tenant_rbac(1)
    
    # Initialize RBAC for tenant 2
    initialize_tenant_rbac(2)
