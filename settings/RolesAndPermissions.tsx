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

interface Permission {
  id: number;
  name: string;
  description: string;
  resource: string;
  action: string;
  is_active: boolean;
}

interface Role {
  id: number;
  name: string;
  description: string;
  is_system_role: boolean;
  is_active: boolean;
  permissions: Permission[];
  member_count: number;
}

interface ModulePermission {
  module: string;
  add: string;
  view: string;
  update: string;
  delete: string;
  sub_permissions?: Array<{
    name: string;
    add: string;
    view: string;
    update: string;
    delete: string;
  }>;
}

const RolesAndPermissions: React.FC = () => {
  const { checkPermission, user } = useContext(AuthContext);
  const [roles, setRoles] = useState<Role[]>([]);
  const [permissions, setPermissions] = useState<Permission[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingRole, setEditingRole] = useState<Role | null>(null);
  const [activeTab, setActiveTab] = useState('1');
  const [selectedRole, setSelectedRole] = useState<Role | null>(null);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    permission_ids: [] as number[],
  });

  // Check if user can manage roles
  const canManageRoles = checkPermission('role', 'manage');
  const canViewRoles = checkPermission('role', 'read');

  useEffect(() => {
    if (canViewRoles) {
      fetchRoles();
      fetchPermissions();
    }
  }, [canViewRoles]);

  const fetchRoles = async () => {
    try {
      const response = await fetch('http://localhost:8003/role/?tenant_id=1');
      if (response.ok) {
        const data = await response.json();
        // Add mock member count for demonstration
        const rolesWithMembers = data.map((role: Role) => ({
          ...role,
          member_count: Math.floor(Math.random() * 10) + 1
        }));
        setRoles(rolesWithMembers);
      }
    } catch (error) {
      toast.error('Failed to fetch roles');
    } finally {
      setLoading(false);
    }
  };

  const fetchPermissions = async () => {
    try {
      const response = await fetch('http://localhost:8003/permission/?tenant_id=1');
      if (response.ok) {
        const data = await response.json();
        setPermissions(data);
      }
    } catch (error) {
      toast.error('Failed to fetch permissions');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!canManageRoles) {
      toast.error('You do not have permission to manage roles');
      return;
    }
    
    try {
      const url = editingRole 
        ? `http://localhost:8003/role/${editingRole.id}?tenant_id=1`
        : 'http://localhost:8003/role/?tenant_id=1';
      
      const method = editingRole ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      if (response.ok) {
        toast.success(editingRole ? 'Role updated successfully!' : 'Role created successfully!');
        setModalOpen(false);
        resetForm();
        fetchRoles();
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Operation failed');
      }
    } catch (error) {
      toast.error('Failed to save role');
    }
  };

  const handleDelete = async (roleId: number) => {
    if (!canManageRoles) {
      toast.error('You do not have permission to delete roles');
      return;
    }

    if (window.confirm('Are you sure you want to delete this role?')) {
      try {
        const response = await fetch(`http://localhost:8003/role/${roleId}?tenant_id=1`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ is_active: false }),
        });

        if (response.ok) {
          toast.success('Role deactivated successfully!');
          fetchRoles();
        } else {
          toast.error('Failed to deactivate role');
        }
      } catch (error) {
        toast.error('Failed to deactivate role');
      }
    }
  };

  const openModal = (role?: Role) => {
    if (role) {
      setEditingRole(role);
      setFormData({
        name: role.name,
        description: role.description || '',
        permission_ids: role.permissions.map(p => p.id),
      });
    } else {
      setEditingRole(null);
      resetForm();
    }
    setModalOpen(true);
  };

  const resetForm = () => {
    setFormData({
      name: '',
      description: '',
      permission_ids: [],
    });
    setEditingRole(null);
  };

  const handlePermissionChange = (permissionId: number, checked: boolean) => {
    if (checked) {
      setFormData(prev => ({
        ...prev,
        permission_ids: [...prev.permission_ids, permissionId],
      }));
    } else {
      setFormData(prev => ({
        ...prev,
        permission_ids: prev.permission_ids.filter(id => id !== permissionId),
      }));
    }
  };

  const getPermissionDisplayName = (permission: Permission) => {
    return `${permission.resource.charAt(0).toUpperCase() + permission.resource.slice(1)} ${permission.action}`;
  };

  // Mock module permissions for demonstration
  const modulePermissions: ModulePermission[] = [
    {
      module: 'Clients',
      add: 'None',
      view: 'None',
      update: 'None',
      delete: 'None',
      sub_permissions: [
        { name: 'Manage Client Category', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Manage Client Subcategory', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Add Client Contacts', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'View Client Contacts', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Edit Client Contacts', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Delete Client Contacts', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Add Client Note', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'View Client Note', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Edit Client Note', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Delete Client Note', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Add Client Document', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'View Client Document', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Edit Client Document', add: 'None', view: 'None', update: 'None', delete: 'None' },
        { name: 'Delete Client Document', add: 'None', view: 'None', update: 'None', delete: 'None' },
      ]
    },
    {
      module: 'Employees',
      add: 'None',
      view: 'None',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Projects',
      add: 'None',
      view: 'Owned',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Attendance',
      add: 'All',
      view: 'Owned',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Tasks',
      add: 'Added',
      view: 'Added & Own',
      update: 'Added',
      delete: 'Added'
    },
    {
      module: 'Estimates',
      add: 'None',
      view: 'None',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Invoices',
      add: 'None',
      view: 'None',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Payments',
      add: 'None',
      view: 'None',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Time Logs',
      add: 'Added',
      view: 'Added & Own',
      update: 'Added',
      delete: 'None'
    },
    {
      module: 'Tickets',
      add: 'Added',
      view: 'Added & Own',
      update: 'Added & Own',
      delete: 'Added'
    },
    {
      module: 'Events',
      add: 'None',
      view: 'Owned',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Notices',
      add: 'None',
      view: 'Owned',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Leaves',
      add: 'Added',
      view: 'Added & Own',
      update: 'None',
      delete: 'None'
    },
    {
      module: 'Leads',
      add: 'Added',
      view: 'All',
      update: 'Added',
      delete: 'None'
    }
  ];

  if (!canViewRoles) {
    return (
      <Alert color="danger">
        <h4>Access Denied</h4>
        <p>You do not have permission to view roles and permissions.</p>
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
        <h2 className="mb-2">⚙️ Roles & Permissions</h2>
        <p className="text-muted">
          Manage system roles, assign permissions, and control user access levels.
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
                    Role Management
                  </NavLink>
                </NavItem>
                <NavItem>
                  <NavLink
                    className={activeTab === '2' ? 'active' : ''}
                    onClick={() => setActiveTab('2')}
                    style={{ cursor: 'pointer' }}
                  >
                    <i className="fas fa-shield-alt me-2"></i>
                    Permissions Matrix
                  </NavLink>
                </NavItem>
              </Nav>
            </CardHeader>
            <CardBody>
              <TabContent activeTab={activeTab}>
                <TabPane tabId="1">
                  {/* Role Management Tab */}
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h4>System Roles</h4>
                    {canManageRoles && (
                      <Button color="primary" onClick={() => openModal()}>
                        <i className="fas fa-plus me-2"></i>
                        Create New Role
                      </Button>
                    )}
                  </div>

                  <Table responsive striped>
                    <thead>
                      <tr>
                        <th>Role Name</th>
                        <th>Description</th>
                        <th>Members</th>
                        <th>Status</th>
                        <th>Type</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {roles.map((role) => (
                        <tr key={role.id}>
                          <td>
                            <strong>{role.name}</strong>
                          </td>
                          <td>{role.description || 'No description'}</td>
                          <td>
                            <Badge color="info">
                              {role.member_count} Member{role.member_count !== 1 ? 's' : ''}
                            </Badge>
                          </td>
                          <td>
                            <Badge color={role.is_active ? 'success' : 'danger'}>
                              {role.is_active ? 'Active' : 'Inactive'}
                            </Badge>
                          </td>
                          <td>
                            <Badge color={role.is_system_role ? 'warning' : 'primary'}>
                              {role.is_system_role ? 'System' : 'Custom'}
                            </Badge>
                          </td>
                          <td>
                            <UncontrolledDropdown>
                              <DropdownToggle caret color="secondary" size="sm">
                                Actions
                              </DropdownToggle>
                              <DropdownMenu>
                                <DropdownItem onClick={() => setSelectedRole(role)}>
                                  <i className="fas fa-key me-2"></i>Permissions
                                </DropdownItem>
                                {canManageRoles && !role.is_system_role && (
                                  <>
                                    <DropdownItem onClick={() => openModal(role)}>
                                      <i className="fas fa-edit me-2"></i>Edit
                                    </DropdownItem>
                                    <DropdownItem onClick={() => handleDelete(role.id)}>
                                      <i className="fas fa-trash me-2"></i>Delete
                                    </DropdownItem>
                                  </>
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
                  {/* Permissions Matrix Tab */}
                  <div className="mb-3">
                    <h4>Permissions Matrix</h4>
                    <p className="text-muted">
                      Configure detailed permissions for each module and action.
                    </p>
                  </div>

                  <Table responsive striped>
                    <thead>
                      <tr>
                        <th>Module</th>
                        <th>Add</th>
                        <th>View</th>
                        <th>Update</th>
                        <th>Delete</th>
                        <th>More</th>
                      </tr>
                    </thead>
                    <tbody>
                      {modulePermissions.map((module, index) => (
                        <React.Fragment key={index}>
                          <tr>
                            <td>
                              <strong>{module.module}</strong>
                            </td>
                            <td>
                              <UncontrolledDropdown>
                                <DropdownToggle caret color="outline-secondary" size="sm">
                                  {module.add}
                                </DropdownToggle>
                                <DropdownMenu>
                                  <DropdownItem>None</DropdownItem>
                                  <DropdownItem>Owned</DropdownItem>
                                  <DropdownItem>All</DropdownItem>
                                  <DropdownItem>Added</DropdownItem>
                                  <DropdownItem>Added & Own</DropdownItem>
                                </DropdownMenu>
                              </UncontrolledDropdown>
                            </td>
                            <td>
                              <UncontrolledDropdown>
                                <DropdownToggle caret color="outline-secondary" size="sm">
                                  {module.view}
                                </DropdownToggle>
                                <DropdownMenu>
                                  <DropdownItem>None</DropdownItem>
                                  <DropdownItem>Owned</DropdownItem>
                                  <DropdownItem>All</DropdownItem>
                                  <DropdownItem>Added</DropdownItem>
                                  <DropdownItem>Added & Own</DropdownItem>
                                </DropdownMenu>
                              </UncontrolledDropdown>
                            </td>
                            <td>
                              <UncontrolledDropdown>
                                <DropdownToggle caret color="outline-secondary" size="sm">
                                  {module.update}
                                </DropdownToggle>
                                <DropdownMenu>
                                  <DropdownItem>None</DropdownItem>
                                  <DropdownItem>Owned</DropdownItem>
                                  <DropdownItem>All</DropdownItem>
                                  <DropdownItem>Added</DropdownItem>
                                  <DropdownItem>Added & Own</DropdownItem>
                                </DropdownMenu>
                              </UncontrolledDropdown>
                            </td>
                            <td>
                              <UncontrolledDropdown>
                                <DropdownToggle caret color="outline-secondary" size="sm">
                                  {module.delete}
                                </DropdownToggle>
                                <DropdownMenu>
                                  <DropdownItem>None</DropdownItem>
                                  <DropdownItem>Owned</DropdownItem>
                                  <DropdownItem>All</DropdownItem>
                                  <DropdownItem>Added</DropdownItem>
                                  <DropdownItem>Added & Own</DropdownItem>
                                </DropdownMenu>
                              </UncontrolledDropdown>
                            </td>
                            <td>
                              <UncontrolledDropdown>
                                <DropdownToggle caret color="outline-secondary" size="sm">
                                  <i className="fas fa-ellipsis-h"></i>
                                </DropdownToggle>
                                <DropdownMenu>
                                  <DropdownItem>Advanced Settings</DropdownItem>
                                  <DropdownItem>Export Permissions</DropdownItem>
                                </DropdownMenu>
                              </UncontrolledDropdown>
                            </td>
                          </tr>
                          {module.sub_permissions && module.sub_permissions.map((subPerm, subIndex) => (
                            <tr key={`${index}-${subIndex}`} className="table-light">
                              <td style={{ paddingLeft: '2rem' }}>
                                <small className="text-muted">{subPerm.name}</small>
                              </td>
                              <td>
                                <UncontrolledDropdown>
                                  <DropdownToggle caret color="outline-secondary" size="sm">
                                    {subPerm.add}
                                  </DropdownToggle>
                                  <DropdownMenu>
                                    <DropdownItem>None</DropdownItem>
                                    <DropdownItem>Owned</DropdownItem>
                                    <DropdownItem>All</DropdownItem>
                                    <DropdownItem>Added</DropdownItem>
                                    <DropdownItem>Added & Own</DropdownItem>
                                  </DropdownMenu>
                                </UncontrolledDropdown>
                              </td>
                              <td>
                                <UncontrolledDropdown>
                                  <DropdownToggle caret color="outline-secondary" size="sm">
                                    {subPerm.view}
                                  </DropdownToggle>
                                  <DropdownMenu>
                                    <DropdownItem>None</DropdownItem>
                                    <DropdownItem>Owned</DropdownItem>
                                    <DropdownItem>All</DropdownItem>
                                    <DropdownItem>Added</DropdownItem>
                                    <DropdownItem>Added & Own</DropdownItem>
                                  </DropdownMenu>
                                </UncontrolledDropdown>
                              </td>
                              <td>
                                <UncontrolledDropdown>
                                  <DropdownToggle caret color="outline-secondary" size="sm">
                                    {subPerm.update}
                                  </DropdownToggle>
                                  <DropdownMenu>
                                    <DropdownItem>None</DropdownItem>
                                    <DropdownItem>Owned</DropdownItem>
                                    <DropdownItem>All</DropdownItem>
                                    <DropdownItem>Added</DropdownItem>
                                    <DropdownItem>Added & Own</DropdownItem>
                                  </DropdownMenu>
                                </UncontrolledDropdown>
                              </td>
                              <td>
                                <UncontrolledDropdown>
                                  <DropdownToggle caret color="outline-secondary" size="sm">
                                    {subPerm.delete}
                                  </DropdownToggle>
                                  <DropdownMenu>
                                    <DropdownItem>None</DropdownItem>
                                    <DropdownItem>Owned</DropdownItem>
                                    <DropdownItem>All</DropdownItem>
                                    <DropdownItem>Added</DropdownItem>
                                    <DropdownItem>Added & Own</DropdownItem>
                                  </DropdownMenu>
                                </UncontrolledDropdown>
                              </td>
                              <td></td>
                            </tr>
                          ))}
                        </React.Fragment>
                      ))}
                    </tbody>
                  </Table>
                </TabPane>
              </TabContent>
            </CardBody>
          </Card>
        </Col>
      </Row>

      {/* Create/Edit Role Modal */}
      <Modal isOpen={modalOpen} toggle={() => setModalOpen(false)} size="lg">
        <ModalHeader toggle={() => setModalOpen(false)}>
          {editingRole ? 'Edit Role' : 'Create New Role'}
        </ModalHeader>
        <Form onSubmit={handleSubmit}>
          <ModalBody>
            <Row>
              <Col md={6}>
                <FormGroup>
                  <Label for="roleName">Role Name *</Label>
                  <Input
                    id="roleName"
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                    required
                    disabled={editingRole?.is_system_role}
                  />
                </FormGroup>
              </Col>
              <Col md={6}>
                <FormGroup>
                  <Label for="roleDescription">Description</Label>
                  <Input
                    id="roleDescription"
                    type="textarea"
                    value={formData.description}
                    onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                    rows={2}
                  />
                </FormGroup>
              </Col>
            </Row>

            <FormGroup>
              <Label>Permissions *</Label>
              <div className="border rounded p-3" style={{ maxHeight: '300px', overflowY: 'auto' }}>
                <Row>
                  {permissions.map((permission) => (
                    <Col md={6} key={permission.id} className="mb-2">
                      <div className="form-check">
                        <Input
                          type="checkbox"
                          id={`perm_${permission.id}`}
                          checked={formData.permission_ids.includes(permission.id)}
                          onChange={(e) => handlePermissionChange(permission.id, e.target.checked)}
                          disabled={editingRole?.is_system_role}
                        />
                        <Label for={`perm_${permission.id}`} className="form-check-label">
                          <strong>{getPermissionDisplayName(permission)}</strong>
                          <br />
                          <small className="text-muted">{permission.description}</small>
                        </Label>
                      </div>
                    </Col>
                  ))}
                </Row>
              </div>
            </FormGroup>

            {editingRole?.is_system_role && (
              <Alert color="warning">
                <i className="fas fa-exclamation-triangle me-2"></i>
                System roles cannot be modified. You can only view their permissions.
              </Alert>
            )}
          </ModalBody>
          <ModalFooter>
            <Button color="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button 
              color="primary" 
              type="submit"
              disabled={editingRole?.is_system_role || formData.permission_ids.length === 0}
            >
              {editingRole ? 'Update Role' : 'Create Role'}
            </Button>
          </ModalFooter>
        </Form>
      </Modal>
    </div>
  );
};

export default RolesAndPermissions;
