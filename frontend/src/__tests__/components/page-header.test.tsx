import { render, screen } from '@testing-library/react';

import { PageHeader } from '@/components/shared/page-header';

describe('PageHeader', () => {
  it('renders title and description', () => {
    render(
      <PageHeader
        title="Dashboard"
        description="Overview of your fleet"
      />
    );
    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Overview of your fleet')).toBeInTheDocument();
  });

  it('renders actions when provided', () => {
    render(
      <PageHeader
        title="Towers"
        actions={<button>Add Tower</button>}
      />
    );
    expect(screen.getByText('Add Tower')).toBeInTheDocument();
  });
});
