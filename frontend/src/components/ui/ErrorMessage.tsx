/**
 * ErrorMessage Component
 */

import React from 'react';
import { ExclamationTriangleIcon } from '@heroicons/react/24/outline';
import { Button } from './Button';

interface ErrorMessageProps {
  message: string;
  onRetry?: () => void;
  className?: string;
}

export const ErrorMessage: React.FC<ErrorMessageProps> = ({
  message,
  onRetry,
  className = '',
}) => {
  return (
    <div
      className={`
        flex flex-col items-center justify-center
        p-6
        bg-red-50
        border border-red-200
        rounded-xl
        ${className}
      `}
    >
      <div className="w-12 h-12 mb-4 text-red-500">
        <ExclamationTriangleIcon />
      </div>
      <h3 className="text-lg font-semibold text-red-900 mb-2">Error</h3>
      <p className="text-sm text-red-700 mb-4 text-center max-w-md">
        {message}
      </p>
      {onRetry && (
        <Button variant="danger" size="sm" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
};
