from typing import List, Optional, Set
from sqlalchemy.orm import Session
from .rbac_models import User, Role, Permission, SessionLocal
import logging

logger = logging.getLogger(__name__)

class RBACService:
    """Service for handling Role-Based Access Control"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_user_permissions(self, user_id: int, tenant_id: int) -> Set[str]:
        """Get all permissions for a user within a tenant"""
        try:
            user = self.db.query(User).filter(
                User.id == user_id,
                User.tenant_id == tenant_id,
                User.is_active == True
            ).first()
            
            if not user:
                return set()
            
            # Super users have all permissions
            if user.is_superuser:
                return self._get_all_permissions(tenant_id)
            
            # Get permissions from user's roles
            permissions = set()
            for role in user.roles:
                if role.is_active:
                    for permission in role.permissions:
                        if permission.is_active:
                            permissions.add(f"{permission.resource}.{permission.action}")
            
            return permissions
            
        except Exception as e:
            logger.error(f"Error getting user permissions: {e}")
            return set()
    
    def _get_all_permissions(self, tenant_id: int) -> Set[str]:
        """Get all available permissions for a tenant"""
        try:
            permissions = self.db.query(Permission).filter(
                Permission.tenant_id == tenant_id,
                Permission.is_active == True
            ).all()
            
            return {f"{p.resource}.{p.action}" for p in permissions}
        except Exception as e:
            logger.error(f"Error getting all permissions: {e}")
            return set()
    
    def check_permission(self, user_id: int, tenant_id: int, resource: str, action: str) -> bool:
        """Check if a user has permission for a specific resource and action"""
        try:
            user = self.db.query(User).filter(
                User.id == user_id,
                User.tenant_id == tenant_id,
                User.is_active == True
            ).first()
            
            if not user:
                return False
            
            # Super users have all permissions
            if user.is_superuser:
                return True
            
            # Check specific permission
            permission_name = f"{resource}.{action}"
            user_permissions = self.get_user_permissions(user_id, tenant_id)
            
            return permission_name in user_permissions
            
        except Exception as e:
            logger.error(f"Error checking permission: {e}")
            return False
    
    def check_multiple_permissions(self, user_id: int, tenant_id: int, permissions: List[tuple]) -> bool:
        """Check if a user has multiple permissions (AND logic)"""
        return all(
            self.check_permission(user_id, tenant_id, resource, action)
            for resource, action in permissions
        )
    
    def check_any_permission(self, user_id: int, tenant_id: int, permissions: List[tuple]) -> bool:
        """Check if a user has any of the specified permissions (OR logic)"""
        return any(
            self.check_permission(user_id, tenant_id, resource, action)
            for resource, action in permissions
        )
    
    def get_user_roles(self, user_id: int, tenant_id: int) -> List[Role]:
        """Get all roles assigned to a user within a tenant"""
        try:
            user = self.db.query(User).filter(
                User.id == user_id,
                User.tenant_id == tenant_id,
                User.is_active == True
            ).first()
            
            if not user:
                return []
            
            return [role for role in user.roles if role.is_active]
            
        except Exception as e:
            logger.error(f"Error getting user roles: {e}")
            return []
    
    def assign_role_to_user(self, user_id: int, role_id: int, tenant_id: int) -> bool:
        """Assign a role to a user within a tenant"""
        try:
            # Verify user and role exist in the same tenant
            user = self.db.query(User).filter(
                User.id == user_id,
                User.tenant_id == tenant_id
            ).first()
            
            role = self.db.query(Role).filter(
                Role.id == role_id,
                Role.tenant_id == tenant_id
            ).first()
            
            if not user or not role:
                return False
            
            # Check if role is already assigned
            if role in user.roles:
                return True
            
            user.roles.append(role)
            self.db.commit()
            return True
            
        except Exception as e:
            logger.error(f"Error assigning role to user: {e}")
            self.db.rollback()
            return False
    
    def remove_role_from_user(self, user_id: int, role_id: int, tenant_id: int) -> bool:
        """Remove a role from a user within a tenant"""
        try:
            user = self.db.query(User).filter(
                User.id == user_id,
                User.tenant_id == tenant_id
            ).first()
            
            role = self.db.query(Role).filter(
                Role.id == role_id,
                Role.tenant_id == tenant_id
            ).first()
            
            if not user or not role:
                return False
            
            if role in user.roles:
                user.roles.remove(role)
                self.db.commit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error removing role from user: {e}")
            self.db.rollback()
            return False

# Permission decorator for API endpoints
def require_permission(resource: str, action: str):
    """Decorator to require specific permission for API endpoints"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # This will be implemented in the API layer
            # For now, just pass through
            return func(*args, **kwargs)
        return wrapper
    return decorator

# Common permission checks
class PermissionChecks:
    """Common permission check methods"""
    
    @staticmethod
    def can_manage_employees(user_id: int, tenant_id: int, rbac_service: RBACService) -> bool:
        """Check if user can manage employees"""
        return rbac_service.check_permission(user_id, tenant_id, "employee", "manage")
    
    @staticmethod
    def can_view_employees(user_id: int, tenant_id: int, rbac_service: RBACService) -> bool:
        """Check if user can view employees"""
        return rbac_service.check_permission(user_id, tenant_id, "employee", "read")
    
    @staticmethod
    def can_manage_designations(user_id: int, tenant_id: int, rbac_service: RBACService) -> bool:
        """Check if user can manage designations"""
        return rbac_service.check_permission(user_id, tenant_id, "designation", "manage")
    
    @staticmethod
    def can_manage_departments(user_id: int, tenant_id: int, rbac_service: RBACService) -> bool:
        """Check if user can manage departments"""
        return rbac_service.check_permission(user_id, tenant_id, "department", "manage")
    
    @staticmethod
    def can_manage_users(user_id: int, tenant_id: int, rbac_service: RBACService) -> bool:
        """Check if user can manage users and roles"""
        return rbac_service.check_permission(user_id, tenant_id, "user", "manage")
    
    @staticmethod
    def can_manage_roles(user_id: int, tenant_id: int, rbac_service: RBACService) -> bool:
        """Check if user can manage roles and permissions"""
        return rbac_service.check_permission(user_id, tenant_id, "role", "manage")
