import { render, screen } from '@testing-library/react';

import { EmptyState } from '@/components/shared/empty-state';

describe('EmptyState', () => {
  it('renders title and description', () => {
    render(
      <EmptyState
        title="No towers found"
        description="Add your first tower to get started."
      />
    );
    expect(screen.getByText('No towers found')).toBeInTheDocument();
    expect(screen.getByText('Add your first tower to get started.')).toBeInTheDocument();
  });

  it('renders action button when provided', () => {
    render(
      <EmptyState
        title="No data"
        description="Start by adding data."
        action={{ label: 'Add Data', onClick: vi.fn() }}
      />
    );
    expect(screen.getByText('Add Data')).toBeInTheDocument();
  });

  it('renders without action when not provided', () => {
    render(<EmptyState title="Empty" description="Nothing here." />);
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });
});
