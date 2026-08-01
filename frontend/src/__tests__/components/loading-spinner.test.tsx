import { render, screen } from '@testing-library/react';

import { LoadingSpinner } from '@/components/shared/loading-spinner';

describe('LoadingSpinner', () => {
  it('renders with status role', () => {
    render(<LoadingSpinner />);
    expect(screen.getByRole('status')).toBeInTheDocument();
  });

  it('renders with small size', () => {
    const { container } = render(<LoadingSpinner size="sm" />);
    expect(container.firstChild).toHaveClass('h-4', 'w-4', 'animate-spin');
  });

  it('renders with overlay mode', () => {
    const { container } = render(<LoadingSpinner overlay />);
    expect(container.firstChild).toHaveClass('fixed', 'inset-0');
  });
});
