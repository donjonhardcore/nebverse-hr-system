#!/usr/bin/env python3
"""
Initialize the Nebverse HR Authentication System
Creates default users, roles, and permissions for the system
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.rbac_models import SessionLocal, User, Role, Permission
from backend.rbac_service import RBACService
import bcrypt
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_default_permissions(tenant_id: int, db):
    """Create default permissions for a tenant"""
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
        
        # System permissions
        {"name": "system.admin", "description": "System administration", "resource": "system", "action": "admin"},
        {"name": "system.settings", "description": "System settings management", "resource": "system", "action": "settings"},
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

def create_default_roles(tenant_id: int, db):
    """Create default roles for a tenant"""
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
                permission_map.get("role.read"),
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
                permission_map.get("department.read"),
            ]
        },
        {
            "name": "Employee",
            "description": "Basic employee access",
            "is_system_role": False,
            "permissions": [
                permission_map.get("employee.read"),
                permission_map.get("designation.read"),
                permission_map.get("department.read"),
            ]
        },
        {
            "name": "System Admin",
            "description": "System administration and user management",
            "is_system_role": False,
            "permissions": [
                permission_map.get("user.manage"),
                permission_map.get("role.manage"),
                permission_map.get("permission.manage"),
                permission_map.get("system.admin"),
                permission_map.get("system.settings"),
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
            role = Role(
                tenant_id=tenant_id,
                name=role_data["name"],
                description=role_data["description"],
                is_system_role=role_data["is_system_role"]
            )
            
            # Add permissions
            if role_data["permissions"]:
                role.permissions = [p for p in role_data["permissions"] if p]
            
            db.add(role)
            created_roles.append(role)
    
    db.commit()
    logger.info(f"Created {len(created_roles)} roles for tenant {tenant_id}")
    return created_roles

def create_default_users(tenant_id: int, db):
    """Create default users for a tenant"""
    # Get roles
    super_admin_role = db.query(Role).filter(
        Role.name == "Super Admin",
        Role.tenant_id == tenant_id
    ).first()
    
    hr_manager_role = db.query(Role).filter(
        Role.name == "HR Manager",
        Role.tenant_id == tenant_id
    ).first()
    
    if not super_admin_role:
        logger.error("Super Admin role not found. Please create roles first.")
        return []
    
    default_users = [
        {
            "username": "admin",
            "email": "admin@nebverse.com",
            "password": "admin123",  # Change this in production!
            "first_name": "System",
            "last_name": "Administrator",
            "is_superuser": True,
            "roles": [super_admin_role]
        },
        {
            "username": "hr_manager",
            "email": "hr@nebverse.com",
            "password": "hr1234",  # Change this in production!
            "first_name": "HR",
            "last_name": "Manager",
            "is_superuser": False,
            "roles": [hr_manager_role] if hr_manager_role else []
        }
    ]
    
    created_users = []
    for user_data in default_users:
        # Check if user already exists
        existing = db.query(User).filter(
            User.email == user_data["email"],
            User.tenant_id == tenant_id
        ).first()
        
        if not existing:
            # Hash password
            password_hash = bcrypt.hashpw(user_data["password"].encode('utf-8'), bcrypt.gensalt())
            
            user = User(
                tenant_id=tenant_id,
                username=user_data["username"],
                email=user_data["email"],
                password_hash=password_hash.decode('utf-8'),
                first_name=user_data["first_name"],
                last_name=user_data["last_name"],
                is_superuser=user_data["is_superuser"]
            )
            
            # Add roles
            if user_data["roles"]:
                user.roles = user_data["roles"]
            
            db.add(user)
            created_users.append(user)
    
    db.commit()
    logger.info(f"Created {len(created_users)} users for tenant {tenant_id}")
    return created_users

def main():
    """Main initialization function"""
    logger.info("Starting Nebverse HR Authentication System initialization...")
    
    db = SessionLocal()
    try:
        tenant_id = 1  # Default tenant
        
        # Step 1: Create permissions
        logger.info("Step 1: Creating permissions...")
        permissions = create_default_permissions(tenant_id, db)
        
        # Step 2: Create roles
        logger.info("Step 2: Creating roles...")
        roles = create_default_roles(tenant_id, db)
        
        # Step 3: Create users
        logger.info("Step 3: Creating users...")
        users = create_default_users(tenant_id, db)
        
        logger.info("✅ Authentication system initialization completed successfully!")
        logger.info(f"📊 Summary:")
        logger.info(f"   - Permissions: {len(permissions)} created")
        logger.info(f"   - Roles: {len(roles)} created")
        logger.info(f"   - Users: {len(users)} created")
        logger.info("")
        logger.info("🔑 Default Login Credentials:")
        logger.info("   - Admin: admin@nebverse.com / admin123")
        logger.info("   - HR Manager: hr@nebverse.com / hr1234")
        logger.info("")
        logger.info("⚠️  IMPORTANT: Change these passwords in production!")
        
    except Exception as e:
        logger.error(f"❌ Initialization failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
