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
  Nav,
  NavItem,
  NavLink,
  TabContent,
  TabPane,
  Progress,
  UncontrolledDropdown,
  DropdownToggle,
  DropdownMenu,
  DropdownItem,
} from 'reactstrap';
import { toast } from 'react-toastify';
import AuthContext from '../../../contexts/authContext';
import { useContext } from 'react';

interface Company {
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
  industry: string;
  company_size: string;
  founded_year: number;
  tax_id: string;
  registration_number: string;
  subscription_plan: string;
  max_users: number;
  max_storage_gb: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface CompanyStats {
  tenant_id: number;
  company_name: string;
  total_users: number;
  total_roles: number;
  active_users: number;
  storage_used_gb: number;
  storage_limit_gb: number;
  user_limit: number;
  subscription_plan: string;
  company_status: string;
}

const CompanyManagement: React.FC = () => {
  const { checkPermission, user } = useContext(AuthContext);
  const [activeTab, setActiveTab] = useState('1');
  const [companies, setCompanies] = useState<Company[]>([]);
  const [companyStats, setCompanyStats] = useState<CompanyStats[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingCompany, setEditingCompany] = useState<Company | null>(null);
  const [formData, setFormData] = useState<Partial<Company>>({});
  const [selectedCompany, setSelectedCompany] = useState<Company | null>(null);

  // Check permissions
  const canManageCompanies = checkPermission('company', 'manage');
  const canViewCompanies = checkPermission('company', 'read');

  useEffect(() => {
    if (canViewCompanies) {
      fetchCompanies();
    }
  }, [canViewCompanies]);

  const fetchCompanies = async () => {
    try {
      setLoading(true);
      
      // Fetch companies list
      const companiesResponse = await fetch('http://localhost:8005/companies');
      if (companiesResponse.ok) {
        const companiesData = await companiesResponse.json();
        setCompanies(companiesData);
        
        // Fetch stats for each company
        const statsPromises = companiesData.map((company: Company) =>
          fetch(`http://localhost:8005/companies/${company.tenant_id}/stats`)
        );
        
        const statsResponses = await Promise.all(statsPromises);
        const statsData = await Promise.all(
          statsResponses.map(response => response.json())
        );
        setCompanyStats(statsData);
      }
    } catch (error) {
      toast.error('Failed to fetch companies');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!canManageCompanies) {
      toast.error('You do not have permission to manage companies');
      return;
    }
    
    try {
      if (editingCompany) {
        // Update existing company
        const response = await fetch(`http://localhost:8005/companies/${editingCompany.tenant_id}`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(formData),
        });

        if (response.ok) {
          toast.success('Company updated successfully!');
          setModalOpen(false);
          fetchCompanies();
        } else {
          const error = await response.json();
          toast.error(error.detail || 'Update failed');
        }
      } else {
        // Create new company
        const response = await fetch('http://localhost:8005/companies', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(formData),
        });

        if (response.ok) {
          toast.success('Company created successfully!');
          setModalOpen(false);
          fetchCompanies();
        } else {
          const error = await response.json();
          toast.error(error.detail || 'Creation failed');
        }
      }
    } catch (error) {
      toast.error('Failed to save company');
    }
  };

  const openModal = (company?: Company) => {
    if (company) {
      setEditingCompany(company);
      setFormData(company);
    } else {
      setEditingCompany(null);
      setFormData({});
    }
    setModalOpen(true);
  };

  const deleteCompany = async (company: Company) => {
    if (!canManageCompanies) {
      toast.error('You do not have permission to delete companies');
      return;
    }

    if (window.confirm(`Are you sure you want to delete ${company.company_name}?`)) {
      try {
        const response = await fetch(`http://localhost:8005/companies/${company.tenant_id}`, {
          method: 'DELETE',
        });

        if (response.ok) {
          toast.success('Company deleted successfully!');
          fetchCompanies();
        } else {
          const error = await response.json();
          toast.error(error.detail || 'Deletion failed');
        }
      } catch (error) {
        toast.error('Failed to delete company');
      }
    }
  };

  const getPlanColor = (plan: string) => {
    switch (plan) {
      case 'free': return 'secondary';
      case 'basic': return 'info';
      case 'professional': return 'primary';
      case 'enterprise': return 'success';
      default: return 'secondary';
    }
  };

  const getCompanyStats = (tenantId: number) => {
    return companyStats.find(stats => stats.tenant_id === tenantId);
  };

  if (!canViewCompanies) {
    return (
      <Alert color="danger">
        <h4>Access Denied</h4>
        <p>You do not have permission to view company management.</p>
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
        <h2 className="mb-2">🏢 Multi-Company Management</h2>
        <p className="text-muted">
          Manage multiple companies with complete data isolation. Each company has its own employees, 
          settings, and organizational structure.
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
                    Companies Overview
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '2' ? 'active' : ''}
                    onClick={() => setActiveTab('2')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-chart-bar me-2"></i>
                    Company Statistics
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '3' ? 'active' : ''}
                    onClick={() => setActiveTab('3')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-users me-2"></i>
                    Company Details
                  </NavLink>
                </NavItem>
              </Nav>
            </CardHeader>
            <CardBody>
              <TabContent activeTab={activeTab}>
                <TabPane tabId="1">
                  {/* Companies Overview Tab */}
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4>Companies Overview</h4>
                    {canManageCompanies && (
                      <Button color="primary" onClick={() => openModal()}>
                        <i className="fas fa-plus me-2"></i>
                        Create New Company
                      </Button>
                    )}
                  </div>

                  <Table responsive striped>
                    <thead>
                      <tr>
                        <th>Company Name</th>
                        <th>Industry</th>
                        <th>Size</th>
                        <th>Subscription</th>
                        <th>Users</th>
                        <th>Status</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {companies.map((company) => {
                        const stats = getCompanyStats(company.tenant_id);
                        return (
                          <tr key={company.tenant_id}>
                            <td>
                              <strong>{company.company_name}</strong>
                              <br />
                              <small className="text-muted">{company.company_email}</small>
                            </td>
                            <td>{company.industry}</td>
                            <td>{company.company_size}</td>
                            <td>
                              <Badge color={getPlanColor(company.subscription_plan)}>
                                {company.subscription_plan}
                              </Badge>
                            </td>
                            <td>
                              {stats ? `${stats.total_users}/${company.max_users}` : 'N/A'}
                            </td>
                            <td>
                              <Badge color={company.is_active ? 'success' : 'danger'}>
                                {company.is_active ? 'Active' : 'Inactive'}
                              </Badge>
                            </td>
                            <td>
                              <UncontrolledDropdown>
                                <DropdownToggle caret size="sm" color="secondary">
                                  Actions
                                </DropdownToggle>
                                <DropdownMenu>
                                  <DropdownItem onClick={() => setSelectedCompany(company)}>
                                    <i className="fas fa-eye me-2"></i>
                                    View Details
                                  </DropdownItem>
                                  {canManageCompanies && (
                                    <>
                                      <DropdownItem onClick={() => openModal(company)}>
                                        <i className="fas fa-edit me-2"></i>
                                        Edit
                                      </DropdownItem>
                                      <DropdownItem 
                                        onClick={() => deleteCompany(company)}
                                        className="text-danger"
                                      >
                                        <i className="fas fa-trash me-2"></i>
                                        Delete
                                      </DropdownItem>
                                    </>
                                  )}
                                </DropdownMenu>
                              </UncontrolledDropdown>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </Table>
                </TabPane>

                <TabPane tabId="2">
                  {/* Company Statistics Tab */}
                  <h4>Company Statistics & Usage</h4>
                  
                  <Row>
                    {companyStats.map((stats) => (
                      <Col md={6} lg={4} key={stats.tenant_id} className="mb-3">
                        <Card className="border-primary">
                          <CardHeader className="bg-primary text-white">
                            <h6 className="mb-0">
                              <i className="fas fa-chart-line me-2"></i>
                              {stats.company_name}
                            </h6>
                          </CardHeader>
                          <CardBody>
                            <div className="mb-3">
                              <h6>User Usage</h6>
                              <Progress 
                                value={(stats.total_users / stats.user_limit) * 100} 
                                color="info"
                                className="mb-2"
                              >
                                {stats.total_users}/{stats.user_limit} Users
                              </Progress>
                            </div>
                            
                            <div className="mb-3">
                              <h6>Storage Usage</h6>
                              <Progress 
                                value={(stats.storage_used_gb / stats.storage_limit_gb) * 100} 
                                color="warning"
                                className="mb-2"
                              >
                                {stats.storage_used_gb}/{stats.storage_limit_gb} GB
                              </Progress>
                            </div>

                            <div className="row text-center">
                              <div className="col-6">
                                <h6 className="text-primary">{stats.total_users}</h6>
                                <small>Total Users</small>
                              </div>
                              <div className="col-6">
                                <h6 className="text-success">{stats.total_roles}</h6>
                                <small>Total Roles</small>
                              </div>
                            </div>

                            <div className="text-center mt-2">
                              <Badge color={getPlanColor(stats.subscription_plan)}>
                                {stats.subscription_plan} Plan
                              </Badge>
                            </div>
                          </CardBody>
                        </Card>
                      </Col>
                    ))}
                  </Row>
                </TabPane>

                <TabPane tabId="3">
                  {/* Company Details Tab */}
                  <h4>Company Details</h4>
                  
                  {selectedCompany ? (
                    <Row>
                      <Col md={8}>
                        <Card>
                          <CardHeader className="bg-info text-white">
                            <h5 className="mb-0">
                              <i className="fas fa-building me-2"></i>
                              {selectedCompany.company_name}
                            </h5>
                          </CardHeader>
                          <CardBody>
                            <Table responsive>
                              <tbody>
                                <tr>
                                  <td><strong>Company Email</strong></td>
                                  <td>{selectedCompany.company_email}</td>
                                </tr>
                                <tr>
                                  <td><strong>Phone</strong></td>
                                  <td>{selectedCompany.company_phone}</td>
                                </tr>
                                <tr>
                                  <td><strong>Website</strong></td>
                                  <td>
                                    <a href={selectedCompany.company_website} target="_blank" rel="noopener noreferrer">
                                      {selectedCompany.company_website}
                                    </a>
                                  </td>
                                </tr>
                                <tr>
                                  <td><strong>Industry</strong></td>
                                  <td>{selectedCompany.industry}</td>
                                </tr>
                                <tr>
                                  <td><strong>Company Size</strong></td>
                                  <td>{selectedCompany.company_size}</td>
                                </tr>
                                <tr>
                                  <td><strong>Founded Year</strong></td>
                                  <td>{selectedCompany.founded_year}</td>
                                </tr>
                                <tr>
                                  <td><strong>Tax ID</strong></td>
                                  <td>{selectedCompany.tax_id}</td>
                                </tr>
                                <tr>
                                  <td><strong>Registration</strong></td>
                                  <td>{selectedCompany.registration_number}</td>
                                </tr>
                              </tbody>
                            </Table>
                          </CardBody>
                        </Card>
                      </Col>
                      <Col md={4}>
                        <Card className="border-success">
                          <CardHeader className="bg-success text-white">
                            <h6 className="mb-0">
                              <i className="fas fa-map-marker-alt me-2"></i>
                              Address
                            </h6>
                          </CardHeader>
                          <CardBody>
                            <p className="mb-1">{selectedCompany.company_address}</p>
                            <p className="mb-1">{selectedCompany.company_city}, {selectedCompany.company_state}</p>
                            <p className="mb-1">{selectedCompany.company_country} {selectedCompany.company_postal_code}</p>
                          </CardBody>
                        </Card>

                        <Card className="border-warning mt-3">
                          <CardHeader className="bg-warning text-white">
                            <h6 className="mb-0">
                              <i className="fas fa-credit-card me-2"></i>
                              Subscription
                            </h6>
                          </CardHeader>
                          <CardBody>
                            <p className="mb-1">
                              <strong>Plan:</strong> 
                              <Badge color={getPlanColor(selectedCompany.subscription_plan)} className="ms-2">
                                {selectedCompany.subscription_plan}
                              </Badge>
                            </p>
                            <p className="mb-1">
                              <strong>Max Users:</strong> {selectedCompany.max_users}
                            </p>
                            <p className="mb-1">
                              <strong>Storage:</strong> {selectedCompany.max_storage_gb} GB
                            </p>
                          </CardBody>
                        </Card>
                      </Col>
                    </Row>
                  ) : (
                    <Alert color="info">
                      <h6>Select a Company</h6>
                      <p>Click on "View Details" from the Companies Overview tab to see detailed information about a specific company.</p>
                    </Alert>
                  )}
                </TabPane>
              </TabContent>
            </CardBody>
          </Card>
        </Col>
      </Row>

      {/* Create/Edit Company Modal */}
      <Modal isOpen={modalOpen} toggle={() => setModalOpen(false)} size="lg">
        <ModalHeader toggle={() => setModalOpen(false)}>
          {editingCompany ? 'Edit Company' : 'Create New Company'}
        </ModalHeader>
        <Form onSubmit={handleSubmit}>
          <ModalBody>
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

            <Row>
              <Col md={6}>
                <FormGroup>
                  <Label for="companyPhone">Phone *</Label>
                  <Input
                    id="companyPhone"
                    type="text"
                    value={formData.company_phone || ''}
                    onChange={(e) => setFormData(prev => ({ ...prev, company_phone: e.target.value }))}
                    required
                  />
                </FormGroup>
              </Col>
              <Col md={6}>
                <FormGroup>
                  <Label for="companyWebsite">Website</Label>
                  <Input
                    id="companyWebsite"
                    type="url"
                    value={formData.company_website || ''}
                    onChange={(e) => setFormData(prev => ({ ...prev, company_website: e.target.value }))}
                  />
                </FormGroup>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <FormGroup>
                  <Label for="industry">Industry *</Label>
                  <Input
                    id="industry"
                    type="text"
                    value={formData.industry || ''}
                    onChange={(e) => setFormData(prev => ({ ...prev, industry: e.target.value }))}
                    required
                  />
                </FormGroup>
              </Col>
              <Col md={6}>
                <FormGroup>
                  <Label for="companySize">Company Size *</Label>
                  <Input
                    id="companySize"
                    type="select"
                    value={formData.company_size || ''}
                    onChange={(e) => setFormData(prev => ({ ...prev, company_size: e.target.value }))}
                    required
                  >
                    <option value="">Select Size</option>
                    <option value="1-10 employees">1-10 employees</option>
                    <option value="11-50 employees">11-50 employees</option>
                    <option value="51-100 employees">51-100 employees</option>
                    <option value="101-500 employees">101-500 employees</option>
                    <option value="500+ employees">500+ employees</option>
                  </Input>
                </FormGroup>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <FormGroup>
                  <Label for="subscriptionPlan">Subscription Plan</Label>
                  <Input
                    id="subscriptionPlan"
                    type="select"
                    value={formData.subscription_plan || 'basic'}
                    onChange={(e) => setFormData(prev => ({ ...prev, subscription_plan: e.target.value }))}
                  >
                    <option value="free">Free</option>
                    <option value="basic">Basic</option>
                    <option value="professional">Professional</option>
                    <option value="enterprise">Enterprise</option>
                  </Input>
                </FormGroup>
              </Col>
              <Col md={6}>
                <FormGroup>
                  <Label for="maxUsers">Max Users</Label>
                  <Input
                    id="maxUsers"
                    type="number"
                    value={formData.max_users || 10}
                    onChange={(e) => setFormData(prev => ({ ...prev, max_users: parseInt(e.target.value) }))}
                  />
                </FormGroup>
              </Col>
            </Row>
          </ModalBody>
          <ModalFooter>
            <Button color="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button color="primary" type="submit">
              {editingCompany ? 'Update Company' : 'Create Company'}
            </Button>
          </ModalFooter>
        </Form>
      </Modal>
    </div>
  );
};

export default CompanyManagement;
