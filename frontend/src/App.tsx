/**
 * Main App component with routing and context providers
 */

import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { AuthProvider, ToastProvider, ChatProvider, useAuth } from './contexts';
import { Sidebar, MainContent } from './components/layout';
import { AuthModal } from './components/auth';
import { FeedView } from './components/feed';
import { FloatingChatInput, ChatPanel } from './components/chat';
import { ProvidersView } from './components/providers';
import { ProfileView } from './components/profile';
import { ErrorBoundary } from './components/common';
import './App.css';

/**
 * Main app layout with sidebar and content area
 */
function AppLayout() {
  const { user, isLoading } = useAuth();
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Show auth modal for unauthenticated users (after loading completes)
  useEffect(() => {
    if (!isLoading && !user) {
      setShowAuthModal(true);
    }
  }, [user, isLoading]);

  // Close sidebar when route changes (mobile)
  const handleNavigation = () => {
    setSidebarOpen(false);
  };

  if (isLoading) {
    return (
      <div className="app-loading">
        <div className="loading-spinner" />
        <p>Loading...</p>
      </div>
    );
  }

  return (
    <div className="app">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onNavigate={handleNavigation}
      />

      <MainContent onMenuClick={() => setSidebarOpen(true)}>
        <Routes>
          <Route path="/" element={<FeedView />} />
          <Route path="/providers" element={<ProvidersView />} />
          <Route path="/profile" element={<ProfileView />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </MainContent>

      <AuthModal
        isOpen={showAuthModal && !user}
        onClose={() => setShowAuthModal(false)}
      />

      {/* Floating chat components */}
      <FloatingChatInput />
      <ChatPanel />
    </div>
  );
}

/**
 * Root App component with providers
 */
function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <ChatProvider>
            <ErrorBoundary>
              <AppLayout />
            </ErrorBoundary>
          </ChatProvider>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
