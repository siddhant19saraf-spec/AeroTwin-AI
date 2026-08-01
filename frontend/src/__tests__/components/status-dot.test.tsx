import { render, screen } from '@testing-library/react';

import { StatusDot } from '@/components/shared/status-dot';

describe('StatusDot', () => {
  it('renders with green for active status', () => {
    const { container } = render(<StatusDot status="active" />);
    expect(container.firstChild).toHaveClass('bg-success');
  });

  it('renders with red for critical status', () => {
    const { container } = render(<StatusDot status="critical" />);
    expect(container.firstChild).toHaveClass('bg-destructive');
  });

  it('renders with yellow for high status', () => {
    const { container } = render(<StatusDot status="high" />);
    expect(container.firstChild).toHaveClass('bg-warning');
  });

  it('exposes status via accessible label', () => {
    render(<StatusDot status="active" />);
    expect(screen.getByLabelText('Status: active')).toBeInTheDocument();
  });
});
