import React, { useState } from 'react';
import {
  Card,
  CardBody,
  CardHeader,
  Nav,
  NavItem,
  NavLink,
  TabContent,
  TabPane,
  Row,
  Col,
  Alert,
  Button,
} from 'reactstrap';
import { toast } from 'react-toastify';
import RolesAndPermissions from './RolesAndPermissions';
import UserManagement from './UserManagement';

const Settings: React.FC = () => {
  const [activeTab, setActiveTab] = useState('1');

  const toggleTab = (tab: string) => {
    if (activeTab !== tab) {
      setActiveTab(tab);
    }
  };

  return (
    <div>
      <div className="mb-4">
        <h2 className="mb-2">⚙️ System Settings</h2>
        <p className="text-muted">
          Manage system configuration, roles, permissions, and user access controls.
        </p>
      </div>

      <Row>
        <Col md={12}>
          <Card>
            <CardHeader>
              <Nav tabs>
                <NavItem>
                  <NavLink
                    className={activeTab === '1' ? 'active' : ''}
                    onClick={() => toggleTab('1')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-shield-alt me-2"></i>
                    Roles & Permissions
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '2' ? 'active' : ''}
                    onClick={() => toggleTab('2')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-users me-2"></i>
                    User Management
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '3' ? 'active' : ''}
                    onClick={() => toggleTab('3')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-cog me-2"></i>
                    System Configuration
                  </NavLink>
                </NavItem>
              </Nav>
            </CardHeader>
            <CardBody>
              <TabContent activeTab={activeTab}>
                <TabPane tabId="1">
                  <div className="mb-3">
                    <Alert color="info">
                      <h5 className="alert-heading">
                        <i className="fas fa-info-circle me-2"></i>
                        Roles & Permissions
                      </h5>
                      <p className="mb-0">
                        Comprehensive role management with granular permissions control. Manage system roles, assign permissions, and control user access levels.
                      </p>
                    </Alert>
                  </div>
                  <RolesAndPermissions />
                </TabPane>

                <TabPane tabId="2">
                  <div className="mb-3">
                    <Alert color="success">
                      <h5 className="alert-heading">
                        <i className="fas fa-check-circle me-2"></i>
                        User Management
                      </h5>
                      <p className="mb-0">
                        Create, edit, and manage system users. Assign roles, control access, and manage user accounts.
                      </p>
                    </Alert>
                  </div>
                  <UserManagement />
                </TabPane>

                <TabPane tabId="3">
                  <div className="mb-3">
                    <Alert color="warning">
                      <h5 className="alert-heading">
                        <i className="fas fa-exclamation-triangle me-2"></i>
                        System Configuration
                      </h5>
                      <p className="mb-0">
                        Advanced system settings and configuration options. This section is under development.
                      </p>
                    </Alert>
                  </div>
                  
                  <Row>
                    <Col md={6}>
                      <Card className="border-primary">
                        <CardHeader className="bg-primary text-white">
                          <h6 className="mb-0">
                            <i className="fas fa-database me-2"></i>
                            Database Settings
                          </h6>
                        </CardHeader>
                        <CardBody>
                          <p className="text-muted">
                            Database connection settings and configuration options.
                          </p>
                          <Button color="outline-primary" size="sm" disabled>
                            Configure Database
                          </Button>
                        </CardBody>
                      </Card>
                    </Col>

                    <Col md={6}>
                      <Card className="border-success">
                        <CardHeader className="bg-success text-white">
                          <h6 className="mb-0">
                            <i className="fas fa-lock me-2"></i>
                            Security Settings
                          </h6>
                        </CardHeader>
                        <CardBody>
                          <p className="text-muted">
                            Security policies, password requirements, and authentication settings.
                          </p>
                          <Button color="outline-success" size="sm" disabled>
                            Configure Security
                          </Button>
                        </CardBody>
                      </Card>
                    </Col>
                  </Row>

                  <Row className="mt-3">
                    <Col md={6}>
                      <Card className="border-info">
                        <CardHeader className="bg-info text-white">
                          <h6 className="mb-0">
                            <i className="fas fa-bell me-2"></i>
                            Notification Settings
                          </h6>
                        </CardHeader>
                        <CardBody>
                          <p className="text-muted">
                            Email notifications, alerts, and system message preferences.
                          </p>
                          <Button color="outline-info" size="sm" disabled>
                            Configure Notifications
                          </Button>
                        </CardBody>
                      </Card>
                    </Col>

                    <Col md={6}>
                      <Card className="border-warning">
                        <CardHeader className="bg-warning text-white">
                          <h6 className="mb-0">
                            <i className="fas fa-chart-line me-2"></i>
                            Performance Settings
                          </h6>
                        </CardHeader>
                        <CardBody>
                          <p className="text-muted">
                            Performance tuning, caching, and optimization settings.
                          </p>
                          <Button color="outline-warning" size="sm" disabled>
                            Configure Performance
                          </Button>
                        </CardBody>
                      </Card>
                    </Col>
                  </Row>
                </TabPane>
              </TabContent>
            </CardBody>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Settings;
