import { render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

vi.mock('next/navigation', () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    refresh: vi.fn(),
  }),
}));

import Home from '../page';

describe('auth page', () => {
  it('renders the CipherScope branding and login form', () => {
    render(<Home />);
    expect(screen.getByText(/CipherScope/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Email address/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Password/i)).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /Sign in/i }),
    ).toBeInTheDocument();
  });

  it('renders both email and password inputs as required', () => {
    render(<Home />);
    const email = screen.getByPlaceholderText(/Email address/i);
    const password = screen.getByPlaceholderText(/Password/i);
    expect(email).toBeRequired();
    expect(password).toBeRequired();
  });
});