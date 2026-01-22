/**
 * Main content wrapper with optional header
 */

import type { ReactNode } from 'react';
import { Header } from './Header';
import './MainContent.css';

export interface MainContentProps {
  children: ReactNode;
  className?: string;
  onMenuClick?: () => void;
}

export function MainContent({ children, className = '', onMenuClick }: MainContentProps) {
  return (
    <div className={`main-content-wrapper ${className}`}>
      {onMenuClick && <Header onMenuClick={onMenuClick} />}
      <main className="main-content">
        {children}
      </main>
    </div>
  );
}
