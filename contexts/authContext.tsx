import React, { createContext, FC, ReactNode, useEffect, useMemo, useState, useCallback } from 'react';

// Enhanced user interface
export interface IUserProps {
	id: number;
	username: string;
	email: string;
	first_name: string;
	last_name: string;
	is_superuser: boolean;
	mfa_enabled: boolean;
	tenant_id: number;
	permissions: string[];
	roles: Array<{
		id: number;
		name: string;
		description: string;
	}>;
}

// Authentication state interface
export interface IAuthState {
	isAuthenticated: boolean;
	user: IUserProps | null;
	accessToken: string | null;
	refreshToken: string | null;
	sessionId: string | null;
	loading: boolean;
	error: string | null;
}

// Authentication context interface
export interface IAuthContextProps extends IAuthState {
	login: (email: string, password: string, tenant_id?: number) => Promise<void>;
	logout: () => Promise<void>;
	refreshAuth: () => Promise<void>;
	verifyMFA: (token: string, mfaCode: string) => Promise<void>;
	setupMFA: (enable: boolean) => Promise<void>;
	changePassword: (currentPassword: string, newPassword: string) => Promise<void>;
	checkPermission: (resource: string, action: string) => boolean;
	checkAnyPermission: (permissions: Array<[string, string]>) => boolean;
	checkAllPermissions: (permissions: Array<[string, string]>) => boolean;
}

const AuthContext = createContext<IAuthContextProps>({} as IAuthContextProps);

interface IAuthContextProviderProps {
	children: ReactNode;
}

export const AuthContextProvider: FC<IAuthContextProviderProps> = ({ children }) => {
	const [authState, setAuthState] = useState<IAuthState>({
		isAuthenticated: false,
		user: null,
		accessToken: localStorage.getItem('nebverse_access_token'),
		refreshToken: localStorage.getItem('nebverse_refresh_token'),
		sessionId: localStorage.getItem('nebverse_session_id'),
		loading: false,
		error: null,
	});

	// API base URL
	const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8004';

	// Check if user is authenticated on mount
	useEffect(() => {
		const checkAuth = async () => {
			if (authState.accessToken) {
				try {
					await refreshAuth();
				} catch (error) {
					// Token is invalid, clear auth state
					clearAuthState();
				}
			}
		};

		checkAuth();
	}, []);

	// Clear authentication state
	const clearAuthState = useCallback(() => {
		localStorage.removeItem('nebverse_access_token');
		localStorage.removeItem('nebverse_refresh_token');
		localStorage.removeItem('nebverse_session_id');
		setAuthState(prev => ({
			...prev,
			isAuthenticated: false,
			user: null,
			accessToken: null,
			refreshToken: null,
			sessionId: null,
		}));
	}, []);

	// Login function
	const login = useCallback(async (email: string, password: string, tenant_id: number = 1) => {
		setAuthState(prev => ({ ...prev, loading: true, error: null }));

		try {
			const response = await fetch(`${API_BASE_URL}/auth/login`, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
				},
				body: JSON.stringify({ email, password, tenant_id }),
			});

			const data = await response.json();

			if (!response.ok) {
				throw new Error(data.detail || 'Login failed');
			}

			if (data.mfa_required) {
				// Handle MFA requirement
				setAuthState(prev => ({
					...prev,
					loading: false,
					error: 'MFA required',
				}));
				return;
			}

			// Store tokens and user data
			localStorage.setItem('nebverse_access_token', data.access_token);
			localStorage.setItem('nebverse_refresh_token', data.refresh_token);
			localStorage.setItem('nebverse_session_id', data.session_id);

			setAuthState(prev => ({
				...prev,
				isAuthenticated: true,
				user: data.user,
				accessToken: data.access_token,
				refreshToken: data.refresh_token,
				sessionId: data.session_id,
				loading: false,
				error: null,
			}));

		} catch (error) {
			setAuthState(prev => ({
				...prev,
				loading: false,
				error: error instanceof Error ? error.message : 'Login failed',
			}));
			throw error;
		}
	}, [API_BASE_URL]);

	// MFA verification
	const verifyMFA = useCallback(async (token: string, mfaCode: string) => {
		setAuthState(prev => ({ ...prev, loading: true, error: null }));

		try {
			const response = await fetch(`${API_BASE_URL}/auth/mfa-verify`, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
				},
				body: JSON.stringify({ token, mfa_code: mfaCode }),
			});

			const data = await response.json();

			if (!response.ok) {
				throw new Error(data.detail || 'MFA verification failed');
			}

			// Store tokens and user data
			localStorage.setItem('nebverse_access_token', data.access_token);
			localStorage.setItem('nebverse_refresh_token', data.refresh_token);
			localStorage.setItem('nebverse_session_id', data.session_id);

			setAuthState(prev => ({
				...prev,
				isAuthenticated: true,
				user: data.user,
				accessToken: data.access_token,
				refreshToken: data.refresh_token,
				sessionId: data.session_id,
				loading: false,
				error: null,
			}));

		} catch (error) {
			setAuthState(prev => ({
				...prev,
				loading: false,
				error: error instanceof Error ? error.message : 'MFA verification failed',
			}));
			throw error;
		}
	}, [API_BASE_URL]);

	// Logout function
	const logout = useCallback(async () => {
		if (authState.sessionId) {
			try {
				await fetch(`${API_BASE_URL}/auth/logout`, {
					method: 'POST',
					headers: {
						'Authorization': `Bearer ${authState.accessToken}`,
						'X-Session-ID': authState.sessionId,
					},
				});
			} catch (error) {
				console.error('Logout error:', error);
			}
		}

		clearAuthState();
	}, [authState.accessToken, authState.sessionId, API_BASE_URL, clearAuthState]);

	// Refresh authentication
	const refreshAuth = useCallback(async () => {
		if (!authState.refreshToken) {
			throw new Error('No refresh token available');
		}

		try {
			const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
				},
				body: JSON.stringify({ refresh_token: authState.refreshToken }),
			});

			const data = await response.json();

			if (!response.ok) {
				throw new Error(data.detail || 'Token refresh failed');
			}

			// Update access token
			localStorage.setItem('nebverse_access_token', data.access_token);

			setAuthState(prev => ({
				...prev,
				accessToken: data.access_token,
			}));

		} catch (error) {
			clearAuthState();
			throw error;
		}
	}, [authState.refreshToken, API_BASE_URL, clearAuthState]);

	// Setup MFA
	const setupMFA = useCallback(async (enable: boolean) => {
		if (!authState.accessToken) {
			throw new Error('Not authenticated');
		}

		try {
			const response = await fetch(`${API_BASE_URL}/auth/mfa-setup`, {
				method: 'POST',
				headers: {
					'Authorization': `Bearer ${authState.accessToken}`,
					'Content-Type': 'application/json',
				},
				body: JSON.stringify({ enable }),
			});

			const data = await response.json();

			if (!response.ok) {
				throw new Error(data.detail || 'MFA setup failed');
			}

			// Update user MFA status
			if (authState.user) {
				setAuthState(prev => ({
					...prev,
					user: {
						...prev.user!,
						mfa_enabled: enable,
					},
				}));
			}

			return data;

		} catch (error) {
			throw error;
		}
	}, [authState.accessToken, authState.user, API_BASE_URL]);

	// Change password
	const changePassword = useCallback(async (currentPassword: string, newPassword: string) => {
		if (!authState.accessToken) {
			throw new Error('Not authenticated');
		}

		try {
			const response = await fetch(`${API_BASE_URL}/auth/change-password`, {
				method: 'POST',
				headers: {
					'Authorization': `Bearer ${authState.accessToken}`,
					'Content-Type': 'application/json',
				},
				body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
			});

			const data = await response.json();

			if (!response.ok) {
				throw new Error(data.detail || 'Password change failed');
			}

		} catch (error) {
			throw error;
		}
	}, [authState.accessToken, API_BASE_URL]);

	// Permission checking functions
	const checkPermission = useCallback((resource: string, action: string): boolean => {
		if (!authState.user) return false;
		const permission = `${resource}.${action}`;
		return authState.user.permissions.includes(permission);
	}, [authState.user]);

	const checkAnyPermission = useCallback((permissions: Array<[string, string]>): boolean => {
		if (!authState.user) return false;
		return permissions.some(([resource, action]) => checkPermission(resource, action));
	}, [authState.user, checkPermission]);

	const checkAllPermissions = useCallback((permissions: Array<[string, string]>): boolean => {
		if (!authState.user) return false;
		return permissions.every(([resource, action]) => checkPermission(resource, action));
	}, [authState.user, checkPermission]);

	const value = useMemo(
		() => ({
			...authState,
			login,
			logout,
			refreshAuth,
			verifyMFA,
			setupMFA,
			changePassword,
			checkPermission,
			checkAnyPermission,
			checkAllPermissions,
		}),
		[
			authState,
			login,
			logout,
			refreshAuth,
			verifyMFA,
			setupMFA,
			changePassword,
			checkPermission,
			checkAnyPermission,
			checkAllPermissions,
		],
	);

	return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export default AuthContext;
