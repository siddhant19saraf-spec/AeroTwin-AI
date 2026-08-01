import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import MissionsPage from '@/app/(dashboard)/missions/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('MissionsPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<MissionsPage />);
  });

  it('displays missions title', () => {
    renderWithProviders(<MissionsPage />);
    expect(screen.getByRole('heading', { name: 'Mission Planner' })).toBeInTheDocument();
  });
});
