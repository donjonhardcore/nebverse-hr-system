from sqlalchemy import create_engine, Column, Integer, String, Boolean, Table, ForeignKey, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func
import os
from datetime import datetime

# Database URL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:5432/postgres"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Association tables for many-to-many relationships
role_permission = Table(
    'role_permission',
    Base.metadata,
    Column('role_id', Integer, ForeignKey('role.id'), primary_key=True),
    Column('permission_id', Integer, ForeignKey('permission.id'), primary_key=True)
)

user_role = Table(
    'user_role',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('user.id'), primary_key=True),
    Column('role_id', Integer, ForeignKey('role.id'), primary_key=True)
)

class Permission(Base):
    """Permissions that can be assigned to roles"""
    __tablename__ = "permission"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, nullable=False, index=True)  # Multi-tenancy
    name = Column(String(100), nullable=False)  # e.g., "employee.create", "employee.read"
    description = Column(Text, nullable=True)
    resource = Column(String(50), nullable=False)  # e.g., "employee", "designation", "department"
    action = Column(String(50), nullable=False)    # e.g., "create", "read", "update", "delete"
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    roles = relationship("Role", secondary=role_permission, back_populates="permissions")
    
    def to_dict(self):
        """Convert to dictionary with proper datetime handling"""
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'name': self.name,
            'description': self.description,
            'resource': self.resource,
            'action': self.action,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class Role(Base):
    """Roles that can be assigned to users"""
    __tablename__ = "role"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, nullable=False, index=True)  # Multi-tenancy
    name = Column(String(100), nullable=False)  # e.g., "Admin", "Manager", "Employee"
    description = Column(Text, nullable=True)
    is_system_role = Column(Boolean, default=False)  # System roles cannot be deleted
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    permissions = relationship("Permission", secondary=role_permission, back_populates="roles")
    users = relationship("User", secondary=user_role, back_populates="roles")
    
    def to_dict(self):
        """Convert to dictionary with proper datetime handling"""
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'name': self.name,
            'description': self.description,
            'is_system_role': self.is_system_role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'permissions': [p.to_dict() for p in self.permissions]
        }

class User(Base):
    """Users with authentication and role assignments"""
    __tablename__ = "user"
    
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, nullable=False, index=True)  # Multi-tenancy
    username = Column(String(50), nullable=False, index=True)
    email = Column(String(100), nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)  # Super users bypass all permissions
    mfa_secret = Column(String(255), nullable=True)  # MFA secret for TOTP
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    roles = relationship("Role", secondary=user_role, back_populates="users")
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def to_dict(self):
        """Convert to dictionary with proper datetime handling"""
        return {
            'id': self.id,
            'tenant_id': self.tenant_id,
            'username': self.username,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'is_active': self.is_active,
            'is_superuser': self.is_superuser,
            'mfa_enabled': bool(self.mfa_secret),
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'roles': [r.to_dict() for r in self.roles]
        }

# Create tables
Base.metadata.create_all(bind=engine)

# Helper function to ensure tenant_id columns exist
def ensure_tenant_columns():
    try:
        with engine.connect() as conn:
            # Check if tables exist and have tenant_id columns
            tables = ['permission', 'role', 'user']
            for table in tables:
                result = conn.execute(f"""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = '{table}' AND column_name = 'tenant_id'
                """)
                
                if not result.fetchone():
                    # Add tenant_id column if it doesn't exist
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN tenant_id INTEGER NOT NULL DEFAULT 1")
                    conn.execute(f"CREATE INDEX IF NOT EXISTS ix_{table}_tenant_id ON {table}(tenant_id)")
                    print(f"Added tenant_id column to {table} table")
                else:
                    print(f"tenant_id column already exists in {table} table")
            
            conn.commit()
    except Exception as e:
        print(f"Error ensuring tenant columns: {e}")

# Ensure tenant_id columns exist
ensure_tenant_columns()
