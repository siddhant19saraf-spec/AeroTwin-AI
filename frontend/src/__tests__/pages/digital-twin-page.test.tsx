import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import DigitalTwinPage from '@/app/(dashboard)/digital-twin/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('DigitalTwinPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<DigitalTwinPage />);
  });

  it('displays digital twin title', () => {
    renderWithProviders(<DigitalTwinPage />);
    expect(screen.getByRole('heading', { name: 'Digital Twin' })).toBeInTheDocument();
  });
});
