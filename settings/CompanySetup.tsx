import React, { useState, useEffect } from 'react';
import {
  Card,
  CardBody,
  CardHeader,
  Button,
  Table,
  Badge,
  Modal,
  ModalHeader,
  ModalBody,
  ModalFooter,
  Form,
  FormGroup,
  Label,
  Input,
  Row,
  Col,
  Alert,
  Spinner,
  UncontrolledDropdown,
  DropdownToggle,
  DropdownMenu,
  DropdownItem,
  Nav,
  NavItem,
  NavLink,
  TabContent,
  TabPane,
  Progress,
} from 'reactstrap';
import { toast } from 'react-toastify';
import AuthContext from '../../../contexts/authContext';
import { useContext } from 'react';

interface CompanyProfile {
  id: number;
  tenant_id: number;
  company_name: string;
  company_email: string;
  company_phone: string;
  company_website: string;
  company_address: string;
  company_city: string;
  company_state: string;
  company_country: string;
  company_postal_code: string;
  company_logo: string;
  industry: string;
  company_size: string;
  founded_year: number;
  tax_id: string;
  registration_number: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface SubscriptionPlan {
  id: number;
  tenant_id: number;
  plan_name: string;
  plan_type: 'free' | 'basic' | 'professional' | 'enterprise';
  monthly_price: number;
  yearly_price: number;
  features: string[];
  user_limit: number;
  storage_limit_gb: number;
  is_active: boolean;
  start_date: string;
  end_date: string;
  auto_renew: boolean;
}

interface TenantSettings {
  id: number;
  tenant_id: number;
  timezone: string;
  date_format: string;
  currency: string;
  language: string;
  business_hours: {
    monday: { start: string; end: string; closed: boolean };
    tuesday: { start: string; end: string; closed: boolean };
    wednesday: { start: string; end: string; closed: boolean };
    thursday: { start: string; end: string; closed: boolean };
    friday: { start: string; end: string; closed: boolean };
    saturday: { start: string; end: string; closed: boolean };
    sunday: { start: string; end: string; closed: boolean };
  };
  security_settings: {
    password_min_length: number;
    require_special_chars: boolean;
    require_numbers: boolean;
    require_uppercase: boolean;
    session_timeout_minutes: number;
    mfa_required: boolean;
    ip_whitelist: string[];
  };
  notification_settings: {
    email_notifications: boolean;
    sms_notifications: boolean;
    push_notifications: boolean;
    notification_frequency: 'immediate' | 'daily' | 'weekly';
  };
}

const CompanySetup: React.FC = () => {
  const { checkPermission, user } = useContext(AuthContext);
  const [activeTab, setActiveTab] = useState('1');
  const [companyProfile, setCompanyProfile] = useState<CompanyProfile | null>(null);
  const [subscriptionPlan, setSubscriptionPlan] = useState<SubscriptionPlan | null>(null);
  const [tenantSettings, setTenantSettings] = useState<TenantSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingSection, setEditingSection] = useState<string>('');
  const [formData, setFormData] = useState<Record<string, any>>({});

  // Check permissions
  const canManageCompany = checkPermission('company', 'manage');
  const canViewCompany = checkPermission('company', 'read');

  useEffect(() => {
    if (canViewCompany) {
      fetchCompanyData();
    }
  }, [canViewCompany]);

  const fetchCompanyData = async () => {
    try {
      // Fetch company profile
      const profileResponse = await fetch(`http://localhost:8004/auth/company/profile?tenant_id=${user?.tenant_id || 1}`);
      if (profileResponse.ok) {
        const profileData = await profileResponse.json();
        setCompanyProfile(profileData);
      }

      // Fetch subscription plan
      const subscriptionResponse = await fetch(`http://localhost:8004/auth/company/subscription?tenant_id=${user?.tenant_id || 1}`);
      if (subscriptionResponse.ok) {
        const subscriptionData = await subscriptionResponse.json();
        setSubscriptionPlan(subscriptionData);
      }

      // Fetch tenant settings
      const settingsResponse = await fetch(`http://localhost:8004/auth/company/settings?tenant_id=${user?.tenant_id || 1}`);
      if (settingsResponse.ok) {
        const settingsData = await settingsResponse.json();
        setTenantSettings(settingsData);
      }
    } catch (error) {
      toast.error('Failed to fetch company data');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!canManageCompany) {
      toast.error('You do not have permission to manage company settings');
      return;
    }
    
    try {
      const endpoint = editingSection === 'profile' ? 'company/profile' : 
                      editingSection === 'subscription' ? 'company/subscription' : 'company/settings';
      
      const response = await fetch(`http://localhost:8004/auth/${endpoint}?tenant_id=${user?.tenant_id || 1}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        toast.success('Company settings updated successfully!');
        setModalOpen(false);
        fetchCompanyData();
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Operation failed');
      }
    } catch (error) {
      toast.error('Failed to update company settings');
    }
  };

  const openModal = (section: string, data?: any) => {
    setEditingSection(section);
    setFormData(data || {});
    setModalOpen(true);
  };

  const getPlanColor = (planType: string) => {
    switch (planType) {
      case 'free': return 'secondary';
      case 'basic': return 'info';
      case 'professional': return 'primary';
      case 'enterprise': return 'success';
      default: return 'secondary';
    }
  };

  const getPlanIcon = (planType: string) => {
    switch (planType) {
      case 'free': return 'fas fa-gift';
      case 'basic': return 'fas fa-star';
      case 'professional': return 'fas fa-crown';
      case 'enterprise': return 'fas fa-rocket';
      default: return 'fas fa-gift';
    }
  };

  if (!canViewCompany) {
    return (
      <Alert color="danger">
        <h4>Access Denied</h4>
        <p>You do not have permission to view company settings.</p>
      </Alert>
    );
  }

  if (loading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ height: '400px' }}>
        <Spinner color="primary" />
      </div>
    );
  }

  return (
    <div>
      <div className="mb-4">
        <h2 className="mb-2">🏢 Company Setup & Configuration</h2>
        <p className="text-muted">
          Manage your company profile, subscription plans, and tenant-specific settings. 
          All data is completely isolated from other companies.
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
                    onClick={() => setActiveTab('1')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-building me-2"></i>
                    Company Profile
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '2' ? 'active' : ''}
                    onClick={() => setActiveTab('2')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-credit-card me-2"></i>
                    Subscription Plan
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '3' ? 'active' : ''}
                    onClick={() => setActiveTab('3')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-cogs me-2"></i>
                    Tenant Settings
                  </NavLink>
                </NavItem>
              </Nav>
            </CardHeader>
            <CardBody>
              <TabContent activeTab={activeTab}>
                <TabPane tabId="1">
                  {/* Company Profile Tab */}
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4>Company Profile</h4>
                    {canManageCompany && (
                      <Button color="primary" onClick={() => openModal('profile', companyProfile)}>
                        <i className="fas fa-edit me-2"></i>
                        Edit Profile
                      </Button>
                    )}
                  </div>

                  {companyProfile && (
                    <Row>
                      <Col md={8}>
                        <Table responsive striped>
                          <tbody>
                            <tr>
                              <td><strong>Company Name</strong></td>
                              <td>{companyProfile.company_name}</td>
                            </tr>
                            <tr>
                              <td><strong>Email</strong></td>
                              <td>{companyProfile.company_email}</td>
                            </tr>
                            <tr>
                              <td><strong>Phone</strong></td>
                              <td>{companyProfile.company_phone}</td>
                            </tr>
                            <tr>
                              <td><strong>Website</strong></td>
                              <td>
                                <a href={companyProfile.company_website} target="_blank" rel="noopener noreferrer">
                                  {companyProfile.company_website}
                                </a>
                              </td>
                            </tr>
                            <tr>
                              <td><strong>Industry</strong></td>
                              <td>{companyProfile.industry}</td>
                            </tr>
                            <tr>
                              <td><strong>Company Size</strong></td>
                              <td>{companyProfile.company_size}</td>
                            </tr>
                            <tr>
                              <td><strong>Founded Year</strong></td>
                              <td>{companyProfile.founded_year}</td>
                            </tr>
                            <tr>
                              <td><strong>Status</strong></td>
                              <td>
                                <Badge color={companyProfile.is_active ? 'success' : 'danger'}>
                                  {companyProfile.is_active ? 'Active' : 'Inactive'}
                                </Badge>
                              </td>
                            </tr>
                          </tbody>
                        </Table>
                      </Col>
                      <Col md={4}>
                        <Card className="border-primary">
                          <CardHeader className="bg-primary text-white">
                            <h6 className="mb-0">
                              <i className="fas fa-map-marker-alt me-2"></i>
                              Address
                            </h6>
                          </CardHeader>
                          <CardBody>
                            <p className="mb-1">{companyProfile.company_address}</p>
                            <p className="mb-1">{companyProfile.company_city}, {companyProfile.company_state}</p>
                            <p className="mb-1">{companyProfile.company_country} {companyProfile.company_postal_code}</p>
                          </CardBody>
                        </Card>
                      </Col>
                    </Row>
                  )}
                </TabPane>

                <TabPane tabId="2">
                  {/* Subscription Plan Tab */}
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4>Subscription Plan</h4>
                    {canManageCompany && (
                      <Button color="primary" onClick={() => openModal('subscription', subscriptionPlan)}>
                        <i className="fas fa-edit me-2"></i>
                        Manage Subscription
                      </Button>
                    )}
                  </div>

                  {subscriptionPlan && (
                    <Row>
                      <Col md={8}>
                        <Card className={`border-${getPlanColor(subscriptionPlan.plan_type)}`}>
                          <CardHeader className={`bg-${getPlanColor(subscriptionPlan.plan_type)} text-white`}>
                            <h5 className="mb-0">
                              <i className={`${getPlanIcon(subscriptionPlan.plan_type)} me-2`}></i>
                              {subscriptionPlan.plan_name} Plan
                            </h5>
                          </CardHeader>
                          <CardBody>
                            <Row>
                              <Col md={6}>
                                <h6>Pricing</h6>
                                <p className="mb-1">
                                  <strong>Monthly:</strong> ${subscriptionPlan.monthly_price}
                                </p>
                                <p className="mb-1">
                                  <strong>Yearly:</strong> ${subscriptionPlan.yearly_price}
                                </p>
                              </Col>
                              <Col md={6}>
                                <h6>Limits</h6>
                                <p className="mb-1">
                                  <strong>Users:</strong> {subscriptionPlan.user_limit}
                                </p>
                                <p className="mb-1">
                                  <strong>Storage:</strong> {subscriptionPlan.storage_limit_gb} GB
                                </p>
                              </Col>
                            </Row>
                            
                            <div className="mt-3">
                              <h6>Features</h6>
                              <ul className="list-unstyled">
                                {subscriptionPlan.features.map((feature, index) => (
                                  <li key={index} className="mb-1">
                                    <i className="fas fa-check text-success me-2"></i>
                                    {feature}
                                  </li>
                                ))}
                              </ul>
                            </div>

                            <div className="mt-3">
                              <h6>Subscription Status</h6>
                              <p className="mb-1">
                                <strong>Start Date:</strong> {new Date(subscriptionPlan.start_date).toLocaleDateString()}
                              </p>
                              <p className="mb-1">
                                <strong>End Date:</strong> {new Date(subscriptionPlan.end_date).toLocaleDateString()}
                              </p>
                              <p className="mb-1">
                                <strong>Auto-Renew:</strong> 
                                <Badge color={subscriptionPlan.auto_renew ? 'success' : 'warning'} className="ms-2">
                                  {subscriptionPlan.auto_renew ? 'Enabled' : 'Disabled'}
                                </Badge>
                              </p>
                            </div>
                          </CardBody>
                        </Card>
                      </Col>
                      <Col md={4}>
                        <Card className="border-info">
                          <CardHeader className="bg-info text-white">
                            <h6 className="mb-0">
                              <i className="fas fa-chart-line me-2"></i>
                              Usage Statistics
                            </h6>
                          </CardHeader>
                          <CardBody>
                            <div className="mb-3">
                              <h6>User Usage</h6>
                              <Progress 
                                value={(5 / subscriptionPlan.user_limit) * 100} 
                                color="info"
                                className="mb-2"
                              >
                                {5}/{subscriptionPlan.user_limit} Users
                              </Progress>
                            </div>
                            
                            <div className="mb-3">
                              <h6>Storage Usage</h6>
                              <Progress 
                                value={(2.5 / subscriptionPlan.storage_limit_gb) * 100} 
                                color="warning"
                                className="mb-2"
                              >
                                {2.5}/{subscriptionPlan.storage_limit_gb} GB
                              </Progress>
                            </div>

                            <div className="text-center">
                              <Badge color="success" className="fs-6">
                                Plan Active
                              </Badge>
                            </div>
                          </CardBody>
                        </Card>
                      </Col>
                    </Row>
                  )}
                </TabPane>

                <TabPane tabId="3">
                  {/* Tenant Settings Tab */}
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4>Tenant Settings</h4>
                    {canManageCompany && (
                      <Button color="primary" onClick={() => openModal('settings', tenantSettings)}>
                        <i className="fas fa-edit me-2"></i>
                        Edit Settings
                      </Button>
                    )}
                  </div>

                  {tenantSettings && (
                    <>
                      <Row>
                        <Col md={6}>
                          <Card className="border-success">
                            <CardHeader className="bg-success text-white">
                              <h6 className="mb-0">
                                <i className="fas fa-globe me-2"></i>
                                General Settings
                              </h6>
                            </CardHeader>
                            <CardBody>
                              <Table responsive>
                                <tbody>
                                  <tr>
                                    <td><strong>Timezone</strong></td>
                                    <td>{tenantSettings.timezone}</td>
                                  </tr>
                                  <tr>
                                    <td><strong>Date Format</strong></td>
                                    <td>{tenantSettings.date_format}</td>
                                  </tr>
                                  <tr>
                                    <td><strong>Currency</strong></td>
                                    <td>{tenantSettings.currency}</td>
                                  </tr>
                                  <tr>
                                    <td><strong>Language</strong></td>
                                    <td>{tenantSettings.language}</td>
                                  </tr>
                                </tbody>
                              </Table>
                            </CardBody>
                          </Card>
                        </Col>
                        
                        <Col md={6}>
                          <Card className="border-warning">
                            <CardHeader className="bg-warning text-white">
                              <h6 className="mb-0">
                                <i className="fas fa-shield-alt me-2"></i>
                                Security Settings
                              </h6>
                            </CardHeader>
                            <CardBody>
                              <Table responsive>
                                <tbody>
                                  <tr>
                                    <td><strong>Password Min Length</strong></td>
                                    <td>{tenantSettings.security_settings.password_min_length}</td>
                                  </tr>
                                  <tr>
                                    <td><strong>Special Characters</strong></td>
                                    <td>
                                      <Badge color={tenantSettings.security_settings.require_special_chars ? 'success' : 'secondary'}>
                                        {tenantSettings.security_settings.require_special_chars ? 'Required' : 'Optional'}
                                      </Badge>
                                    </td>
                                  </tr>
                                  <tr>
                                    <td><strong>MFA Required</strong></td>
                                    <td>
                                      <Badge color={tenantSettings.security_settings.mfa_required ? 'success' : 'secondary'}>
                                        {tenantSettings.security_settings.mfa_required ? 'Required' : 'Optional'}
                                      </Badge>
                                    </td>
                                  </tr>
                                  <tr>
                                    <td><strong>Session Timeout</strong></td>
                                    <td>{tenantSettings.security_settings.session_timeout_minutes} minutes</td>
                                  </tr>
                                </tbody>
                              </Table>
                            </CardBody>
                          </Card>
                        </Col>
                      </Row>

                      <Row className="mt-3">
                        <Col md={12}>
                          <Card className="border-info">
                            <CardHeader className="bg-info text-white">
                              <h6 className="mb-0">
                                <i className="fas fa-clock me-2"></i>
                                Business Hours
                              </h6>
                            </CardHeader>
                            <CardBody>
                              <Row>
                                {Object.entries(tenantSettings.business_hours).map(([day, hours]) => (
                                  <Col md={6} key={day} className="mb-2">
                                    <div className="d-flex justify-content-between align-items-center">
                                      <strong className="text-capitalize">{day}:</strong>
                                      {hours.closed ? (
                                        <Badge color="danger">Closed</Badge>
                                      ) : (
                                        <span>{hours.start} - {hours.end}</span>
                                      )}
                                    </div>
                                  </Col>
                                ))}
                              </Row>
                            </CardBody>
                          </Card>
                        </Col>
                      </Row>
                    </>
                  )}
                </TabPane>
              </TabContent>
            </CardBody>
          </Card>
        </Col>
      </Row>

      {/* Edit Modal */}
      <Modal isOpen={modalOpen} toggle={() => setModalOpen(false)} size="lg">
        <ModalHeader toggle={() => setModalOpen(false)}>
          {editingSection === 'profile' ? 'Edit Company Profile' : 
           editingSection === 'subscription' ? 'Edit Subscription Plan' : 'Edit Tenant Settings'}
        </ModalHeader>
        <Form onSubmit={handleSubmit}>
          <ModalBody>
            {editingSection === 'profile' && (
              <Row>
                <Col md={6}>
                  <FormGroup>
                    <Label for="companyName">Company Name *</Label>
                    <Input
                      id="companyName"
                      type="text"
                      value={formData.company_name || ''}
                      onChange={(e) => setFormData(prev => ({ ...prev, company_name: e.target.value }))}
                      required
                    />
                  </FormGroup>
                </Col>
                <Col md={6}>
                  <FormGroup>
                    <Label for="companyEmail">Company Email *</Label>
                    <Input
                      id="companyEmail"
                      type="email"
                      value={formData.company_email || ''}
                      onChange={(e) => setFormData(prev => ({ ...prev, company_email: e.target.value }))}
                      required
                    />
                  </FormGroup>
                </Col>
              </Row>
            )}
            
            {/* Add more form fields based on editingSection */}
          </ModalBody>
          <ModalFooter>
            <Button color="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button color="primary" type="submit">
              Update Settings
            </Button>
          </ModalFooter>
        </Form>
      </Modal>
    </div>
  );
};

export default CompanySetup;
