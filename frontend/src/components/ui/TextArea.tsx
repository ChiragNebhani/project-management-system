/**
 * TextArea Component
 */

import React, { forwardRef } from 'react';

interface TextAreaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
  helper?: string;
  fullWidth?: boolean;
}

export const TextArea = forwardRef<HTMLTextAreaElement, TextAreaProps>(
  (
    {
      label,
      error,
      helper,
      fullWidth = false,
      className = '',
      id,
      rows = 4,
      ...props
    },
    ref
  ) => {
    const inputId = id || `textarea-${Math.random().toString(36).substr(2, 9)}`;

    return (
      <div className={`${fullWidth ? 'w-full' : ''}`}>
        {label && (
          <label
            htmlFor={inputId}
            className="block text-sm font-medium text-gray-700 mb-1.5"
          >
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={inputId}
          rows={rows}
          className={`
            w-full
            px-3
            py-2
            text-sm
            text-gray-900
            placeholder-gray-400
            bg-white
            border
            ${error ? 'border-red-300 focus:border-red-500 focus:ring-red-500' : 'border-gray-300 focus:border-blue-500 focus:ring-blue-500'}
            rounded-lg
            transition-all
            duration-150
            focus:outline-none
            focus:ring-2
            focus:ring-offset-0
            disabled:bg-gray-50
            disabled:text-gray-500
            disabled:cursor-not-allowed
            resize-y
            ${className}
          `.trim().replace(/\s+/g, ' ')}
          {...props}
        />
        {error && (
          <p className="mt-1.5 text-xs text-red-600 fade-in">
            {error}
          </p>
        )}
        {helper && !error && (
          <p className="mt-1.5 text-xs text-gray-500">
            {helper}
          </p>
        )}
      </div>
    );
  }
);

TextArea.displayName = 'TextArea';
