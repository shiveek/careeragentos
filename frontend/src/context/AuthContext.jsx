import React, { createContext, useContext, useState, useEffect } from 'react';
import ApiClient from '../api/client';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initAuth = async () => {
      const token = ApiClient.getAuthToken();
      if (token) {
        try {
          const userData = await ApiClient.getCurrentUser();
          setUser(userData);
        } catch (err) {
          ApiClient.setAuthToken(null);
          setUser(null);
        }
      }
      setLoading(false);
    };

    initAuth();
  }, []);

  const login = async (email, password) => {
    await ApiClient.login(email, password);
    const userData = await ApiClient.getCurrentUser();
    setUser(userData);
    return userData;
  };

  const register = async (email, password, fullName) => {
    await ApiClient.register(email, password, fullName);
    return login(email, password);
  };

  const logout = () => {
    ApiClient.setAuthToken(null);
    setUser(null);
    window.location.href = '/login';
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
