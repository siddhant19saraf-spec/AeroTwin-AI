import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import AnalyticsPage from '@/app/(dashboard)/analytics/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('AnalyticsPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<AnalyticsPage />);
  });

  it('displays analytics title', () => {
    renderWithProviders(<AnalyticsPage />);
    expect(screen.getByRole('heading', { name: 'Analytics Center' })).toBeInTheDocument();
  });
});
