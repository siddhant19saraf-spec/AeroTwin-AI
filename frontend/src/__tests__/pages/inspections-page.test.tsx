import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import InspectionsPage from '@/app/(dashboard)/inspections/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('InspectionsPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<InspectionsPage />);
  });

  it('displays page title', () => {
    renderWithProviders(<InspectionsPage />);
    expect(screen.getByRole('heading', { name: 'Inspection Center' })).toBeInTheDocument();
  });
});
