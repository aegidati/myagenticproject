/**
 * Shared React UI components.
 * 
 * Placeholder: components will be implemented here.
 * Examples: Button, Card, Modal, etc.
 */

import React from "react";

export const Button: React.FC<{
  children: React.ReactNode;
  onClick?: () => void;
}> = ({ children, onClick }) => (
  <button onClick={onClick}>{children}</button>
);

// More components to follow
