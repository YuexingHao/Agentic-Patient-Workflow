/**
 * Skeleton loading placeholder component
 */

import './Skeleton.css';

export interface SkeletonProps {
  width?: string | number;
  height?: string | number;
  variant?: 'text' | 'rectangular' | 'circular';
  className?: string;
}

export function Skeleton({
  width,
  height,
  variant = 'text',
  className = '',
}: SkeletonProps) {
  const style: React.CSSProperties = {};
  if (width) style.width = typeof width === 'number' ? `${width}px` : width;
  if (height) style.height = typeof height === 'number' ? `${height}px` : height;

  return (
    <div
      className={`skeleton skeleton-${variant} ${className}`}
      style={style}
    />
  );
}

export function CardSkeleton() {
  return (
    <div className="card-skeleton">
      <Skeleton variant="rectangular" height={120} />
      <div className="card-skeleton-content">
        <Skeleton width="60%" height={20} />
        <Skeleton width="80%" />
        <Skeleton width="40%" />
      </div>
    </div>
  );
}

export function MessageSkeleton() {
  return (
    <div className="message-skeleton">
      <Skeleton variant="circular" width={36} height={36} />
      <div className="message-skeleton-content">
        <Skeleton width="30%" height={14} />
        <Skeleton width="80%" />
        <Skeleton width="60%" />
      </div>
    </div>
  );
}
