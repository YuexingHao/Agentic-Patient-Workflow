/**
 * Application header for mobile navigation
 */

import './Header.css';

interface HeaderProps {
  title?: string;
  onMenuClick: () => void;
}

export function Header({ title = 'Novitas', onMenuClick }: HeaderProps) {
  return (
    <header className="header">
      <button className="header-menu-btn" onClick={onMenuClick} aria-label="Open menu">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <line x1="3" y1="12" x2="21" y2="12" />
          <line x1="3" y1="6" x2="21" y2="6" />
          <line x1="3" y1="18" x2="21" y2="18" />
        </svg>
      </button>
      <h1 className="header-title">{title}</h1>
    </header>
  );
}
