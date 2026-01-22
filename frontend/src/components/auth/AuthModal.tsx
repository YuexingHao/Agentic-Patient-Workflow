/**
 * Auth modal that wraps login/register forms
 */

import { useState } from 'react';
import { Modal } from '../common';
import { LoginForm } from './LoginForm';
import { RegisterForm } from './RegisterForm';
import { useAuth } from '../../contexts';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function AuthModal({ isOpen, onClose }: AuthModalProps) {
  const { login, register, isLoading, error, clearError } = useAuth();
  const [mode, setMode] = useState<'login' | 'register'>('login');

  const handleSwitchToRegister = () => {
    clearError();
    setMode('register');
  };

  const handleSwitchToLogin = () => {
    clearError();
    setMode('login');
  };

  const handleLogin = async (email: string, password: string) => {
    await login(email, password);
    onClose();
  };

  const handleRegister = async (data: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
  }) => {
    await register(data);
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} size="sm">
      {mode === 'login' ? (
        <LoginForm
          onSubmit={handleLogin}
          onSwitchToRegister={handleSwitchToRegister}
          isLoading={isLoading}
          error={error}
        />
      ) : (
        <RegisterForm
          onSubmit={handleRegister}
          onSwitchToLogin={handleSwitchToLogin}
          isLoading={isLoading}
          error={error}
        />
      )}
    </Modal>
  );
}
