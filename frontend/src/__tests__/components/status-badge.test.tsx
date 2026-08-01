import { render, screen } from '@testing-library/react';

import { StatusBadge } from '@/components/shared/status-badge';

describe('StatusBadge', () => {
  it('renders with status text', () => {
    render(<StatusBadge status="active" />);
    expect(screen.getByText('active')).toBeInTheDocument();
  });

  it('applies correct variant for status', () => {
    const { container } = render(<StatusBadge status="critical" />);
    expect(container.firstChild).toHaveClass('bg-destructive/10');
  });

  it('renders as pill badge', () => {
    const { container } = render(<StatusBadge status="active" />);
    expect(container.firstChild).toHaveClass('rounded-full');
  });
});
