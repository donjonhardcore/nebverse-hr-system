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
} from 'reactstrap';
import { toast } from 'react-toastify';
import AuthContext from '../../../contexts/authContext';
import { useContext } from 'react';

interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  is_active: boolean;
  mfa_enabled: boolean;
  roles: Role[];
  tenant_id: number;
  created_at: string;
  last_login?: string;
}

interface Role {
  id: number;
  name: string;
  description: string;
}

const UserManagement: React.FC = () => {
  const { checkPermission, user } = useContext(AuthContext);
  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [activeTab, setActiveTab] = useState('1');
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    first_name: '',
    last_name: '',
    password: '',
    role_ids: [] as number[],
    is_active: true,
  });

  // Check permissions
  const canManageUsers = checkPermission('user', 'manage');
  const canViewUsers = checkPermission('user', 'read');

  useEffect(() => {
    if (canViewUsers) {
      fetchUsers();
      fetchRoles();
    }
  }, [canViewUsers]);

  const fetchUsers = async () => {
    try {
      const response = await fetch('http://localhost:8004/auth/users?tenant_id=1');
      if (response.ok) {
        const data = await response.json();
        setUsers(data);
      }
    } catch (error) {
      toast.error('Failed to fetch users');
    } finally {
      setLoading(false);
    }
  };

  const fetchRoles = async () => {
    try {
      const response = await fetch('http://localhost:8003/role/?tenant_id=1');
      if (response.ok) {
        const data = await response.json();
        setRoles(data);
      }
    } catch (error) {
      toast.error('Failed to fetch roles');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!canManageUsers) {
      toast.error('You do not have permission to manage users');
      return;
    }
    
    try {
      const url = editingUser 
        ? `http://localhost:8004/auth/users/${editingUser.id}?tenant_id=1`
        : 'http://localhost:8004/auth/users?tenant_id=1';
      
      const method = editingUser ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        toast.success(editingUser ? 'User updated successfully!' : 'User created successfully!');
        setModalOpen(false);
        resetForm();
        fetchUsers();
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Operation failed');
      }
    } catch (error) {
      toast.error('Failed to save user');
    }
  };

  const handleDelete = async (userId: number) => {
    if (!canManageUsers) {
      toast.error('You do not have permission to delete users');
      return;
    }

    if (window.confirm('Are you sure you want to deactivate this user?')) {
      try {
        const response = await fetch(`http://localhost:8004/auth/users/${userId}?tenant_id=1`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ is_active: false }),
        });

        if (response.ok) {
          toast.success('User deactivated successfully!');
          fetchUsers();
        } else {
          toast.error('Failed to deactivate user');
        }
      } catch (error) {
        toast.error('Failed to deactivate user');
      }
    }
  };

  const openModal = (user?: User) => {
    if (user) {
      setEditingUser(user);
      setFormData({
        username: user.username,
        email: user.email,
        first_name: user.first_name,
        last_name: user.last_name,
        password: '',
        role_ids: user.roles.map(r => r.id),
        is_active: user.is_active,
      });
    } else {
      setEditingUser(null);
      resetForm();
    }
    setModalOpen(true);
  };

  const resetForm = () => {
    setFormData({
      username: '',
      email: '',
      first_name: '',
      last_name: '',
      password: '',
      role_ids: [],
      is_active: true,
    });
    setEditingUser(null);
  };

  const handleRoleChange = (roleId: number, checked: boolean) => {
    if (checked) {
      setFormData(prev => ({
        ...prev,
        role_ids: [...prev.role_ids, roleId],
      }));
    } else {
      setFormData(prev => ({
        ...prev,
        role_ids: prev.role_ids.filter(id => id !== roleId),
      }));
    }
  };

  const getRoleNames = (userRoles: Role[]) => {
    return userRoles.map(role => role.name).join(', ');
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString();
  };

  if (!canViewUsers) {
    return (
      <Alert color="danger">
        <h4>Access Denied</h4>
        <p>You do not have permission to view users.</p>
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
        <h2 className="mb-2">👥 User Management</h2>
        <p className="text-muted">
          Manage system users, assign roles, and control access permissions.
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
                    <i className="fas fa-users me-2"></i>
                    User List
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '2' ? 'active' : ''}
                    onClick={() => setActiveTab('2')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-user-plus me-2"></i>
                    Create User
                  </NavLink>
                </NavItem>
              </Nav>
            </CardHeader>
            <CardBody>
              <TabContent activeTab={activeTab}>
                <TabPane tabId="1">
                  {/* User List Tab */}
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4>System Users</h4>
                    {canManageUsers && (
                      <Button color="primary" onClick={() => openModal()}>
                        <i className="fas fa-plus me-2"></i>
                        Add New User
                      </Button>
                    )}
                  </div>

                  <Table responsive striped>
                    <thead>
                      <tr>
                        <th>User</th>
                        <th>Email</th>
                        <th>Roles</th>
                        <th>Status</th>
                        <th>MFA</th>
                        <th>Last Login</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {users.map((user) => (
                        <tr key={user.id}>
                          <td>
                            <div>
                              <strong>{user.first_name} {user.last_name}</strong>
                              <br />
                              <small className="text-muted">@{user.username}</small>
                            </div>
                          </td>
                          <td>{user.email}</td>
                          <td>
                            {user.roles.length > 0 ? (
                              user.roles.map((role, index) => (
                                <Badge key={role.id} color="info" className="me-1">
                                  {role.name}
                                </Badge>
                              ))
                            ) : (
                              <span className="text-muted">No roles assigned</span>
                            )}
                          </td>
                          <td>
                            <Badge color={user.is_active ? 'success' : 'danger'}>
                              {user.is_active ? 'Active' : 'Inactive'}
                            </Badge>
                          </td>
                          <td>
                            <Badge color={user.mfa_enabled ? 'warning' : 'secondary'}>
                              {user.mfa_enabled ? 'Enabled' : 'Disabled'}
                            </Badge>
                          </td>
                          <td>
                            {user.last_login ? formatDate(user.last_login) : 'Never'}
                          </td>
                          <td>
                            <UncontrolledDropdown>
                              <DropdownToggle caret color="secondary" size="sm">
                                Actions
                              </DropdownToggle>
                              <DropdownMenu>
                                <DropdownItem onClick={() => openModal(user)}>
                                  <i className="fas fa-edit me-2"></i>Edit
                                </DropdownItem>
                                <DropdownItem>
                                  <i className="fas fa-key me-2"></i>Reset Password
                                </DropdownItem>
                                <DropdownItem>
                                  <i className="fas fa-shield-alt me-2"></i>Manage Roles
                                </DropdownItem>
                                {canManageUsers && (
                                  <DropdownItem onClick={() => handleDelete(user.id)}>
                                    <i className="fas fa-user-times me-2"></i>Deactivate
                                  </DropdownItem>
                                )}
                              </DropdownMenu>
                            </UncontrolledDropdown>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                </TabPane>

                <TabPane tabId="2">
                  {/* Create User Tab */}
                  <div className="mb-3">
                    <h4>Create New User</h4>
                    <p className="text-muted">
                      Add new users to the system and assign appropriate roles.
                    </p>
                  </div>

                  <Form onSubmit={handleSubmit}>
                    <Row>
                      <Col md={6}>
                        <FormGroup>
                          <Label for="username">Username *</Label>
                          <Input
                            id="username"
                            type="text"
                            value={formData.username}
                            onChange={(e) => setFormData(prev => ({ ...prev, username: e.target.value }))}
                            required
                            disabled={!!editingUser}
                          />
                        </FormGroup>
                      </Col>
                      <Col md={6}>
                        <FormGroup>
                          <Label for="email">Email *</Label>
                          <Input
                            id="email"
                            type="email"
                            value={formData.email}
                            onChange={(e) => setFormData(prev => ({ ...prev, email: e.target.value }))}
                            required
                          />
                        </FormGroup>
                      </Col>
                    </Row>

                    <Row>
                      <Col md={6}>
                        <FormGroup>
                          <Label for="firstName">First Name *</Label>
                          <Input
                            id="firstName"
                            type="text"
                            value={formData.first_name}
                            onChange={(e) => setFormData(prev => ({ ...prev, first_name: e.target.value }))}
                            required
                          />
                        </FormGroup>
                      </Col>
                      <Col md={6}>
                        <FormGroup>
                          <Label for="lastName">Last Name *</Label>
                          <Input
                            id="lastName"
                            type="text"
                            value={formData.last_name}
                            onChange={(e) => setFormData(prev => ({ ...prev, last_name: e.target.value }))}
                            required
                          />
                        </FormGroup>
                      </Col>
                    </Row>

                    {!editingUser && (
                      <Row>
                        <Col md={6}>
                          <FormGroup>
                            <Label for="password">Password *</Label>
                            <Input
                              id="password"
                              type="password"
                              value={formData.password}
                              onChange={(e) => setFormData(prev => ({ ...prev, password: e.target.value }))}
                              required={!editingUser}
                              minLength={6}
                            />
                            <small className="text-muted">Minimum 6 characters</small>
                          </FormGroup>
                        </Col>
                        <Col md={6}>
                          <FormGroup>
                            <Label for="confirmPassword">Confirm Password *</Label>
                            <Input
                              id="confirmPassword"
                              type="password"
                              required={!editingUser}
                              minLength={6}
                            />
                          </FormGroup>
                        </Col>
                      </Row>
                    )}

                    <FormGroup>
                      <Label>Assign Roles *</Label>
                      <div className="border rounded p-3" style={{ maxHeight: '300px', overflowY: 'auto' }}>
                        <Row>
                          {roles.map((role) => (
                            <Col md={6} key={role.id} className="mb-2">
                              <div className="form-check">
                                <Input
                                  type="checkbox"
                                  id={`role_${role.id}`}
                                  checked={formData.role_ids.includes(role.id)}
                                  onChange={(e) => handleRoleChange(role.id, e.target.checked)}
                                />
                                <Label for={`role_${role.id}`} className="form-check-label">
                                  <strong>{role.name}</strong>
                                  <br />
                                  <small className="text-muted">{role.description}</small>
                                </Label>
                              </div>
                            </Col>
                          ))}
                        </Row>
                      </div>
                    </FormGroup>

                    <FormGroup check>
                      <Input
                        type="checkbox"
                        id="isActive"
                        checked={formData.is_active}
                        onChange={(e) => setFormData(prev => ({ ...prev, is_active: e.target.checked }))}
                      />
                      <Label for="isActive" check>
                        User is active
                      </Label>
                    </FormGroup>

                    <div className="mt-3">
                      <Button color="primary" type="submit" disabled={formData.role_ids.length === 0}>
                        {editingUser ? 'Update User' : 'Create User'}
                      </Button>
                      <Button color="secondary" className="ms-2" onClick={resetForm}>
                        Reset
                      </Button>
                    </div>
                  </Form>
                </TabPane>
              </TabContent>
            </CardBody>
          </Card>
        </Col>
      </Row>

      {/* Create/Edit User Modal */}
      <Modal isOpen={modalOpen} toggle={() => setModalOpen(false)} size="lg">
        <ModalHeader toggle={() => setModalOpen(false)}>
          {editingUser ? 'Edit User' : 'Create New User'}
        </ModalHeader>
        <Form onSubmit={handleSubmit}>
          <ModalBody>
            <Row>
              <Col md={6}>
                <FormGroup>
                  <Label for="modalUsername">Username *</Label>
                  <Input
                    id="modalUsername"
                    type="text"
                    value={formData.username}
                    onChange={(e) => setFormData(prev => ({ ...prev, username: e.target.value }))}
                    required
                    disabled={!!editingUser}
                  />
                </FormGroup>
              </Col>
              <Col md={6}>
                <FormGroup>
                  <Label for="modalEmail">Email *</Label>
                  <Input
                    id="modalEmail"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData(prev => ({ ...prev, email: e.target.value }))}
                    required
                  />
                </FormGroup>
              </Col>
            </Row>

            <Row>
              <Col md={6}>
                <FormGroup>
                  <Label for="modalFirstName">First Name *</Label>
                  <Input
                    id="modalFirstName"
                    type="text"
                    value={formData.first_name}
                    onChange={(e) => setFormData(prev => ({ ...prev, first_name: e.target.value }))}
                    required
                  />
                </FormGroup>
              </Col>
              <Col md={6}>
                <FormGroup>
                  <Label for="modalLastName">Last Name *</Label>
                  <Input
                    id="modalLastName"
                    type="text"
                    value={formData.last_name}
                    onChange={(e) => setFormData(prev => ({ ...prev, last_name: e.target.value }))}
                    required
                  />
                </FormGroup>
              </Col>
            </Row>

            {!editingUser && (
              <Row>
                <Col md={6}>
                  <FormGroup>
                    <Label for="modalPassword">Password *</Label>
                    <Input
                      id="modalPassword"
                      type="password"
                      value={formData.password}
                      onChange={(e) => setFormData(prev => ({ ...prev, password: e.target.value }))}
                      required={!editingUser}
                      minLength={6}
                    />
                  </FormGroup>
                </Col>
                <Col md={6}>
                  <FormGroup>
                    <Label for="modalConfirmPassword">Confirm Password *</Label>
                    <Input
                      id="modalConfirmPassword"
                      type="password"
                      required={!editingUser}
                      minLength={6}
                    />
                  </FormGroup>
                </Col>
              </Row>
            )}

            <FormGroup>
              <Label>Assign Roles *</Label>
              <div className="border rounded p-3" style={{ maxHeight: '300px', overflowY: 'auto' }}>
                <Row>
                  {roles.map((role) => (
                    <Col md={6} key={role.id} className="mb-2">
                      <div className="form-check">
                        <Input
                          type="checkbox"
                          id={`modalRole_${role.id}`}
                          checked={formData.role_ids.includes(role.id)}
                          onChange={(e) => handleRoleChange(role.id, e.target.checked)}
                        />
                        <Label for={`modalRole_${role.id}`} className="form-check-label">
                          <strong>{role.name}</strong>
                          <br />
                          <small className="text-muted">{role.description}</small>
                        </Label>
                      </div>
                    </Col>
                  ))}
                </Row>
              </div>
            </FormGroup>

            <FormGroup check>
              <Input
                type="checkbox"
                id="modalIsActive"
                checked={formData.is_active}
                onChange={(e) => setFormData(prev => ({ ...prev, is_active: e.target.checked }))}
              />
              <Label for="modalIsActive" check>
                User is active
              </Label>
            </FormGroup>
          </ModalBody>
          <ModalFooter>
            <Button color="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button 
              color="primary" 
              type="submit"
              disabled={formData.role_ids.length === 0}
            >
              {editingUser ? 'Update User' : 'Create User'}
            </Button>
          </ModalFooter>
        </Form>
      </Modal>
    </div>
  );
};

export default UserManagement;
