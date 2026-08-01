import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import PredictionsPage from '@/app/(dashboard)/predictions/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('PredictionsPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<PredictionsPage />);
  });

  it('displays prediction title', () => {
    renderWithProviders(<PredictionsPage />);
    expect(screen.getByRole('heading', { name: 'Predictive Maintenance' })).toBeInTheDocument();
  });
});
