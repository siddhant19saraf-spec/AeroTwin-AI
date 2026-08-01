import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import ReportsPage from '@/app/(dashboard)/reports/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('ReportsPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<ReportsPage />);
  });

  it('displays reports title', () => {
    renderWithProviders(<ReportsPage />);
    expect(screen.getByRole('heading', { name: 'Reports Center' })).toBeInTheDocument();
  });
});
