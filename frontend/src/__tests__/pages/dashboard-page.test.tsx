import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import DashboardPage from '@/app/(dashboard)/dashboard/page';

vi.mock('@/hooks/use-towers', () => ({
  useTowers: () => ({
    towers: [],
    isLoading: false,
    error: null,
  }),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('DashboardPage', () => {
  it('renders dashboard title', () => {
    renderWithProviders(<DashboardPage />);
    expect(screen.getByRole('heading', { name: 'Executive Dashboard' })).toBeInTheDocument();
  });

  it('renders without crashing', () => {
    renderWithProviders(<DashboardPage />);
  });
});
