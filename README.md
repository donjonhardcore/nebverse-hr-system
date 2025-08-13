# �� Nebverse HR System

A comprehensive, production-ready HR Management System built with modern technologies and best practices.

## 🌟 Features

### 🐍 **Backend APIs (Python/FastAPI)**
- **Designation API** - Job title and position management
- **Department API** - Organizational structure management
- **Employee API** - Complete employee lifecycle management
- **RBAC API** - Role-based access control system
- **Auth API** - JWT authentication with MFA support
- **Company API** - Multi-tenant company management

### ⚛️ **Frontend (React/TypeScript)**
- **Modern UI** - Beautiful, responsive design
- **Authentication System** - Secure login with MFA
- **Role Management** - Comprehensive permission system
- **User Management** - Complete user administration
- **Company Setup** - Multi-tenant configuration
- **Dashboard** - Real-time analytics and insights

### 🗄️ **Database & Infrastructure**
- **PostgreSQL** - Robust relational database
- **Docker** - Containerized deployment
- **Multi-tenancy** - Company data isolation
- **Security** - JWT tokens, password hashing, MFA

## 🚀 Quick Start

### **Prerequisites**
- Docker Desktop
- Node.js 16+
- Python 3.8+

### **Option 1: One-Command Setup (Recommended)**
```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/nebverse-hr-system.git
cd nebverse-hr-system

# Run complete setup
chmod +x setup_complete.sh
./setup_complete.sh
```

### **Option 2: Manual Setup**
```bash
# 1. Start PostgreSQL
docker run -d --name nebverse-postgres \
  -e POSTGRES_DB=postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 postgres:15

# 2. Restore database
docker exec -i nebverse-postgres psql -U postgres -d postgres < database_backup.sql

# 3. Install dependencies
pip3 install -r requirements.txt
npm install

# 4. Start services
docker-compose up -d
```

## 📱 Access URLs

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:3000 | React application |
| **Designation API** | http://localhost:8000 | Job titles management |
| **Department API** | http://localhost:8001 | Department structure |
| **Employee API** | http://localhost:8002 | Employee management |
| **RBAC API** | http://localhost:8003 | Roles and permissions |
| **Auth API** | http://localhost:8004 | Authentication system |
| **Company API** | http://localhost:8005 | Multi-company management |
| **Database** | localhost:5432 | PostgreSQL database |

## 🔑 Default Credentials

| Role | Email | Password | Access |
|------|-------|----------|---------|
| **Super Admin** | admin@nebverse.com | admin123 | Full access to everything |
| **HR Manager** | hr@nebverse.com | hr1234 | HR functions and user management |

## 🛠️ Development

### **Backend Development**
```bash
cd backend
# Start individual APIs
uvicorn designation_main:app --host 0.0.0.0 --port 8000
uvicorn department_main:app --host 0.0.0.0 --port 8001
uvicorn employee:app --host 0.0.0.0 --port 8002
uvicorn rbac_api:app --host 0.0.0.0 --port 8003
uvicorn auth_api:app --host 0.0.0.0 --port 8004
uvicorn company_api:app --host 0.0.0.0 --port 8005
```

### **Frontend Development**
```bash
# Start React development server
npm start

# Build for production
npm run build
```

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React UI      │    │   FastAPI       │    │   PostgreSQL    │
│   (Frontend)    │◄──►│   (Backend)     │◄──►│   (Database)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Docker        │    │   JWT Auth      │    │   Multi-tenant  │
│   Containers    │    │   + MFA         │    │   Architecture  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🌐 Team Development

### **Branch Strategy**
```
main (production)
├── develop (staging)
├── feature/user-management
├── feature/company-setup
├── feature/role-permissions
└── hotfix/security-patch
```

### **Development Workflow**
```bash
# Get latest changes
git pull origin develop

# Create feature branch
git checkout -b feature/new-feature

# Make changes and commit
git add .
git commit -m "Add new feature"

# Push and create PR
git push origin feature/new-feature
```

## 🔧 Configuration

### **Environment Variables**
```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres

# JWT
JWT_SECRET_KEY=your-secret-key-change-in-production

# API URLs
REACT_APP_API_BASE_URL=http://localhost:8000
REACT_APP_AUTH_API_URL=http://localhost:8004
```

### **Docker Services**
- **Frontend:** React development server
- **Backend APIs:** 6 FastAPI services
- **Database:** PostgreSQL with custom config
- **Network:** Inter-service communication

## 📊 What You Can Do

1. **🏢 Company Management** - Create and manage multiple companies
2. **👥 User Management** - Add, edit, and manage users
3. **🔐 Role Management** - Create custom roles with granular permissions
4. **📊 Employee Management** - Manage employee data and records
5. **🏗️ Department Structure** - Organize company departments
6. **💼 Job Titles** - Manage job designations and hierarchies
7. **🔒 Security** - JWT authentication with MFA support
8. **📈 Analytics** - Dashboard with real-time insights

## 🚀 Deployment

### **Production Deployment**
```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Deploy to production
docker-compose -f docker-compose.prod.yml up -d
```

### **Environment Variables for Production**
```bash
# Set production environment variables
export NODE_ENV=production
export DATABASE_URL=your-production-db-url
export JWT_SECRET_KEY=your-production-secret
```

## 🔒 Security Features

- **JWT Authentication** - Secure token-based auth
- **Multi-Factor Authentication** - TOTP support with QR codes
- **Password Hashing** - bcrypt encryption
- **Role-Based Access Control** - Granular permissions
- **Company Isolation** - Multi-tenant data separation
- **HTTPS Ready** - SSL certificate support

## 🧪 Testing

### **API Testing**
```bash
# Test all APIs
curl http://localhost:8000/designation/
curl http://localhost:8001/department/
curl http://localhost:8002/employee/
curl http://localhost:8003/role/
curl http://localhost:8004/auth/health
curl http://localhost:8005/companies/
```

### **Frontend Testing**
```bash
# Run tests
npm test

# Run with coverage
npm run test:coverage
```

## 📚 Documentation

- **API Docs:** Available at `/docs` endpoint for each API
- **Setup Guide:** See `QUICK_START_GUIDE.md`
- **Package Summary:** See `PACKAGE_SUMMARY.md`
- **Team Access:** See `TEAM_ACCESS_GUIDE.md`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Issues:** Create an issue on GitHub
- **Documentation:** Check the docs folder
- **Team:** Contact your development team

## 🎯 Roadmap

- [ ] **Phase 1:** Core HR functionality ✅
- [ ] **Phase 2:** Advanced reporting and analytics
- [ ] **Phase 3:** Mobile application
- [ ] **Phase 4:** AI-powered insights
- [ ] **Phase 5:** Enterprise integrations

---

**Built with ❤️ by the Nebverse Team**

*Ready to revolutionize your HR management? Get started today!* 🚀✨